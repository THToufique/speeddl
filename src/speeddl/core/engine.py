"""
Core download engine with multi-threaded chunk downloading
"""
import os
import time
import asyncio
import aiohttp
import aiofiles
from typing import Optional, Callable, Dict, List
from pathlib import Path
from enum import Enum
import hashlib


class DownloadStatus(Enum):
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DownloadChunk:
    """Represents a chunk of a download"""
    def __init__(self, start: int, end: int, chunk_id: int):
        self.start = start
        self.end = end
        self.chunk_id = chunk_id
        self.downloaded = 0
        self.completed = False
        
    @property
    def size(self) -> int:
        return self.end - self.start + 1
    
    @property
    def progress(self) -> float:
        return (self.downloaded / self.size) * 100 if self.size > 0 else 0


class Download:
    """Represents a download with all its metadata"""
    def __init__(self, url: str, filepath: str, num_connections: int = 8):
        self.url = url
        self.filepath = filepath
        self.num_connections = num_connections
        self.total_size = 0
        self.downloaded_size = 0
        self.status = DownloadStatus.QUEUED
        self.chunks: List[DownloadChunk] = []
        self.start_time = None
        self.end_time = None
        self.speed = 0.0
        self.supports_resume = False
        self.error_message = ""
        self.headers = {}
        
    @property
    def progress(self) -> float:
        if self.total_size == 0:
            return 0.0
        return (self.downloaded_size / self.total_size) * 100
    
    @property
    def filename(self) -> str:
        return os.path.basename(self.filepath)
    
    def get_speed_human(self) -> str:
        """Get download speed in human readable format"""
        if self.speed < 1024:
            return f"{self.speed:.2f} B/s"
        elif self.speed < 1024 * 1024:
            return f"{self.speed/1024:.2f} KB/s"
        else:
            return f"{self.speed/(1024*1024):.2f} MB/s"
    
    def get_eta(self) -> str:
        """Get estimated time remaining"""
        if self.speed == 0 or self.total_size == 0:
            return "Unknown"
        
        remaining = self.total_size - self.downloaded_size
        seconds = remaining / self.speed
        
        if seconds < 60:
            return f"{int(seconds)}s"
        elif seconds < 3600:
            return f"{int(seconds/60)}m {int(seconds%60)}s"
        else:
            hours = int(seconds / 3600)
            minutes = int((seconds % 3600) / 60)
            return f"{hours}h {minutes}m"


class DownloadEngine:
    """Multi-threaded download engine"""
    
    def __init__(self, max_speed: Optional[int] = None):
        self.max_speed = max_speed  # bytes per second, None for unlimited
        self.active_downloads: Dict[str, Download] = {}
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def initialize(self):
        """Initialize aiohttp session"""
        timeout = aiohttp.ClientTimeout(total=None, connect=30, sock_read=30)
        # auto_decompress must stay off: a byte-range slice of a gzip-encoded
        # response is not a complete gzip stream on its own, so letting
        # aiohttp try to inflate each chunk independently corrupts (and can
        # outright crash) multi-connection downloads. We also explicitly
        # ask servers for identity encoding so they skip compression on
        # ranged requests in the first place.
        self.session = aiohttp.ClientSession(timeout=timeout, auto_decompress=False)
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()
    
    async def get_file_info(self, url: str, headers: Optional[Dict] = None) -> Dict:
        """Get file size and check if resume is supported"""
        if not self.session:
            await self.initialize()
        
        request_headers = {'Accept-Encoding': 'identity'}
        request_headers.update(headers or {})
        
        try:
            async with self.session.head(url, headers=request_headers, allow_redirects=True) as response:
                content_length = response.headers.get('Content-Length')
                accept_ranges = response.headers.get('Accept-Ranges', '').lower()
                
                file_size = int(content_length) if content_length else 0
                supports_resume = accept_ranges == 'bytes'
                
                # Get filename from Content-Disposition or URL
                content_disp = response.headers.get('Content-Disposition', '')
                filename = None
                if 'filename=' in content_disp:
                    filename = content_disp.split('filename=')[1].strip('"\'')
                
                return {
                    'size': file_size,
                    'supports_resume': supports_resume,
                    'filename': filename,
                    'headers': dict(response.headers)
                }
        except Exception as e:
            # Fallback to GET request
            try:
                async with self.session.get(url, headers=request_headers) as response:
                    content_length = response.headers.get('Content-Length')
                    file_size = int(content_length) if content_length else 0
                    
                    return {
                        'size': file_size,
                        'supports_resume': False,
                        'filename': None,
                        'headers': dict(response.headers)
                    }
            except Exception as e:
                raise Exception(f"Failed to get file info: {str(e)}")
    
    def create_chunks(self, download: Download) -> List[DownloadChunk]:
        """Split download into chunks"""
        if not download.supports_resume or download.total_size == 0:
            return [DownloadChunk(0, download.total_size - 1, 0)]
        
        chunk_size = download.total_size // download.num_connections
        chunks = []
        
        for i in range(download.num_connections):
            start = i * chunk_size
            end = start + chunk_size - 1 if i < download.num_connections - 1 else download.total_size - 1
            chunks.append(DownloadChunk(start, end, i))
        
        return chunks
    
    async def download_chunk(self, download: Download, chunk: DownloadChunk, 
                            progress_callback: Optional[Callable] = None):
        """Download a single chunk"""
        temp_file = f"{download.filepath}.part{chunk.chunk_id}"
        
        headers = download.headers.copy()
        headers['Range'] = f'bytes={chunk.start + chunk.downloaded}-{chunk.end}'
        # A byte-range slice of a compressed response can't be decompressed
        # on its own, so always ask the server to send this range raw.
        headers['Accept-Encoding'] = 'identity'
        
        try:
            async with self.session.get(download.url, headers=headers) as response:
                if response.status not in [200, 206]:
                    raise Exception(f"HTTP {response.status}")
                
                mode = 'ab' if chunk.downloaded > 0 else 'wb'
                async with aiofiles.open(temp_file, mode) as f:
                    async for data in response.content.iter_chunked(8192):
                        if download.status == DownloadStatus.PAUSED:
                            return
                        if download.status == DownloadStatus.CANCELLED:
                            return
                        
                        await f.write(data)
                        chunk.downloaded += len(data)
                        download.downloaded_size += len(data)
                        
                        if progress_callback:
                            progress_callback(download)
                        
                        # Apply speed limiting
                        if self.max_speed:
                            await asyncio.sleep(len(data) / self.max_speed)
                
                chunk.completed = True
                
        except Exception as e:
            raise Exception(f"Chunk {chunk.chunk_id} failed: {str(e)}")
    
    async def merge_chunks(self, download: Download):
        """Merge all chunks into final file"""
        try:
            async with aiofiles.open(download.filepath, 'wb') as outfile:
                for chunk in sorted(download.chunks, key=lambda c: c.chunk_id):
                    temp_file = f"{download.filepath}.part{chunk.chunk_id}"
                    if os.path.exists(temp_file):
                        async with aiofiles.open(temp_file, 'rb') as infile:
                            data = await infile.read()
                            await outfile.write(data)
                        os.remove(temp_file)
            
            return True
        except Exception as e:
            raise Exception(f"Failed to merge chunks: {str(e)}")
    
    async def start_download(self, download: Download, 
                            progress_callback: Optional[Callable] = None):
        """Start downloading a file"""
        try:
            download.status = DownloadStatus.DOWNLOADING
            download.start_time = time.time()
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(download.filepath), exist_ok=True)
            
            # Get file info
            info = await self.get_file_info(download.url, download.headers)
            download.total_size = info['size']
            download.supports_resume = info['supports_resume']
            
            # Create chunks on first run; reuse existing chunks (with their
            # partial progress) when resuming a previously paused download
            if not download.chunks:
                download.chunks = self.create_chunks(download)

            # Download all chunks concurrently, skipping any chunk that
            # already finished before a pause/resume cycle
            tasks = []
            for chunk in download.chunks:
                if chunk.completed:
                    continue
                task = asyncio.create_task(
                    self.download_chunk(download, chunk, progress_callback)
                )
                tasks.append(task)
            
            # Calculate speed periodically
            speed_task = asyncio.create_task(self.calculate_speed(download))
            
            # Wait for all chunks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            speed_task.cancel()
            
            # Check if download was cancelled or paused
            if download.status == DownloadStatus.CANCELLED:
                self.cleanup_temp_files(download)
                return
            
            if download.status == DownloadStatus.PAUSED:
                return

            # A chunk task can fail (bad range, connection drop, etc.)
            # without asyncio.gather raising, since return_exceptions=True
            # captures it as a value instead. Surface that as a real
            # failure rather than silently merging a truncated file.
            errors = [r for r in results if isinstance(r, Exception)]
            if errors or not all(chunk.completed for chunk in download.chunks):
                self.cleanup_temp_files(download)
                download.status = DownloadStatus.FAILED
                download.error_message = str(errors[0]) if errors else "Download incomplete"
                download.end_time = time.time()
                if progress_callback:
                    progress_callback(download)
                return
            
            # Merge chunks
            await self.merge_chunks(download)
            
            download.status = DownloadStatus.COMPLETED
            download.end_time = time.time()
            
            if progress_callback:
                progress_callback(download)
                
        except Exception as e:
            download.status = DownloadStatus.FAILED
            download.error_message = str(e)
            if progress_callback:
                progress_callback(download)
    
    async def calculate_speed(self, download: Download):
        """Calculate download speed"""
        last_downloaded = download.downloaded_size
        last_time = time.time()
        
        try:
            while download.status == DownloadStatus.DOWNLOADING:
                await asyncio.sleep(1)
                current_time = time.time()
                current_downloaded = download.downloaded_size
                
                time_diff = current_time - last_time
                size_diff = current_downloaded - last_downloaded
                
                if time_diff > 0:
                    download.speed = size_diff / time_diff
                
                last_downloaded = current_downloaded
                last_time = current_time
        except asyncio.CancelledError:
            pass
    
    def cleanup_temp_files(self, download: Download):
        """Remove temporary chunk files"""
        for chunk in download.chunks:
            temp_file = f"{download.filepath}.part{chunk.chunk_id}"
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except:
                    pass
    
    def pause_download(self, download: Download):
        """Pause a download"""
        if download.status == DownloadStatus.DOWNLOADING:
            download.status = DownloadStatus.PAUSED
    
    def cancel_download(self, download: Download):
        """Cancel a download"""
        download.status = DownloadStatus.CANCELLED
        self.cleanup_temp_files(download)
