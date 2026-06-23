"""
Download scheduler for timed and queued downloads
"""
import asyncio
from datetime import datetime, time as dt_time
from typing import List, Optional, Callable
from enum import Enum
from ..core.engine import Download, DownloadEngine, DownloadStatus


class ScheduleType(Enum):
    IMMEDIATE = "immediate"
    SCHEDULED = "scheduled"
    QUEUED = "queued"


class ScheduledDownload:
    """A download with scheduling information"""
    def __init__(self, download: Download, schedule_type: ScheduleType = ScheduleType.IMMEDIATE,
                 scheduled_time: Optional[datetime] = None, priority: int = 0):
        self.download = download
        self.schedule_type = schedule_type
        self.scheduled_time = scheduled_time
        self.priority = priority  # Higher priority downloads first
        self.added_time = datetime.now()


class DownloadScheduler:
    """Manages download queue and scheduling"""
    
    def __init__(self, engine: DownloadEngine, max_concurrent: int = 3):
        self.engine = engine
        self.max_concurrent = max_concurrent
        self.queue: List[ScheduledDownload] = []
        self.active_downloads: List[ScheduledDownload] = []
        self.paused_downloads: List[ScheduledDownload] = []
        self.completed_downloads: List[ScheduledDownload] = []
        self.running = False
        self.progress_callback: Optional[Callable] = None
    
    def add_download(self, download: Download, schedule_type: ScheduleType = ScheduleType.IMMEDIATE,
                    scheduled_time: Optional[datetime] = None, priority: int = 0):
        """Add a download to the queue"""
        scheduled = ScheduledDownload(download, schedule_type, scheduled_time, priority)
        self.queue.append(scheduled)
        self._sort_queue()
    
    def _sort_queue(self):
        """Sort queue by priority and time"""
        self.queue.sort(key=lambda x: (-x.priority, x.added_time))
    
    def remove_download(self, download: Download):
        """Remove a download from queue, active, or paused tracking"""
        self.queue = [sd for sd in self.queue if sd.download != download]
        self.active_downloads = [sd for sd in self.active_downloads if sd.download != download]
        self.paused_downloads = [sd for sd in self.paused_downloads if sd.download != download]
    
    def get_next_download(self) -> Optional[ScheduledDownload]:
        """Get next download to process"""
        now = datetime.now()
        
        for sd in self.queue:
            # Check if it's time to download
            if sd.schedule_type == ScheduleType.IMMEDIATE:
                return sd
            elif sd.schedule_type == ScheduleType.QUEUED:
                return sd
            elif sd.schedule_type == ScheduleType.SCHEDULED:
                if sd.scheduled_time and sd.scheduled_time <= now:
                    return sd
        
        return None
    
    async def start(self):
        """Start processing downloads"""
        if self.running:
            return
        
        self.running = True
        await self.engine.initialize()
        
        while self.running:
            # Start new downloads if we have capacity
            while len(self.active_downloads) < self.max_concurrent:
                next_download = self.get_next_download()
                
                if next_download is None:
                    break
                
                # Remove from queue and add to active
                self.queue.remove(next_download)
                self.active_downloads.append(next_download)
                
                # Start download
                asyncio.create_task(self._process_download(next_download))
            
            # Wait a bit before checking again
            await asyncio.sleep(1)
    
    async def _process_download(self, scheduled_download: ScheduledDownload):
        """Process a single download"""
        try:
            await self.engine.start_download(
                scheduled_download.download,
                progress_callback=self.progress_callback
            )
        except Exception as e:
            scheduled_download.download.status = DownloadStatus.FAILED
            scheduled_download.download.error_message = str(e)
        finally:
            # Move out of the active slot, but route paused downloads to a
            # dedicated list instead of "completed" so they can be resumed
            if scheduled_download in self.active_downloads:
                self.active_downloads.remove(scheduled_download)

            if scheduled_download.download.status == DownloadStatus.PAUSED:
                self.paused_downloads.append(scheduled_download)
            else:
                self.completed_downloads.append(scheduled_download)

    def resume_download(self, download: Download):
        """Resume a single paused download by re-queuing it"""
        for sd in list(self.paused_downloads):
            if sd.download == download:
                self.paused_downloads.remove(sd)
                sd.download.status = DownloadStatus.QUEUED
                sd.schedule_type = ScheduleType.IMMEDIATE
                self.queue.insert(0, sd)
                return True
        return False

    def resume_all(self):
        """Resume every paused download"""
        for sd in list(self.paused_downloads):
            self.resume_download(sd.download)
    
    def stop(self):
        """Stop processing downloads"""
        self.running = False
    
    def pause_all(self):
        """Pause all active downloads"""
        for sd in self.active_downloads:
            self.engine.pause_download(sd.download)
    
    def cancel_all(self):
        """Cancel all downloads"""
        for sd in self.active_downloads:
            self.engine.cancel_download(sd.download)
        for sd in self.paused_downloads:
            self.engine.cancel_download(sd.download)
        self.active_downloads.clear()
        self.paused_downloads.clear()
        self.queue.clear()
    
    def get_queue_status(self) -> dict:
        """Get current queue status"""
        return {
            'queued': len(self.queue),
            'active': len(self.active_downloads),
            'paused': len(self.paused_downloads),
            'completed': len(self.completed_downloads),
            'max_concurrent': self.max_concurrent
        }
    
    def set_progress_callback(self, callback: Callable):
        """Set callback for download progress updates"""
        self.progress_callback = callback
