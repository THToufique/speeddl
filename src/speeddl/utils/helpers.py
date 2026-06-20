"""
Utility helper functions
"""
import os
import re
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, unquote


def get_filename_from_url(url: str, content_disposition: Optional[str] = None) -> str:
    """Extract filename from URL or Content-Disposition header"""
    
    # Try Content-Disposition first
    if content_disposition:
        if 'filename*=' in content_disposition:
            # RFC 5987 format
            match = re.search(r"filename\*=(?:UTF-8'')?([^;]+)", content_disposition)
            if match:
                return unquote(match.group(1))
        elif 'filename=' in content_disposition:
            match = re.search(r'filename="?([^";\n]+)"?', content_disposition)
            if match:
                return match.group(1).strip('"')
    
    # Fall back to URL
    parsed = urlparse(url)
    path = unquote(parsed.path)
    filename = os.path.basename(path)
    
    if not filename or filename == '/':
        filename = 'download'
    
    # Remove query parameters if any
    filename = filename.split('?')[0]
    
    return filename


def sanitize_filename(filename: str) -> str:
    """Remove invalid characters from filename"""
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', filename)
    
    # Replace multiple spaces with single space
    filename = re.sub(r'\s+', ' ', filename)
    
    # Trim whitespace
    filename = filename.strip()
    
    # Ensure filename is not empty
    if not filename:
        filename = 'download'
    
    # Truncate if too long (most filesystems limit to 255 bytes)
    if len(filename.encode('utf-8')) > 255:
        name, ext = os.path.splitext(filename)
        while len(filename.encode('utf-8')) > 255 and len(name) > 1:
            name = name[:-1]
            filename = name + ext
    
    return filename


def format_size(size_bytes: int) -> str:
    """Convert bytes to human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and i < len(units) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.2f} {units[i]}"


def format_time(seconds: int) -> str:
    """Convert seconds to human readable time"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"


def get_unique_filepath(filepath: str) -> str:
    """Get a unique filepath by adding (1), (2), etc. if file exists"""
    if not os.path.exists(filepath):
        return filepath
    
    path = Path(filepath)
    directory = path.parent
    stem = path.stem
    suffix = path.suffix
    
    counter = 1
    while True:
        new_path = directory / f"{stem} ({counter}){suffix}"
        if not new_path.exists():
            return str(new_path)
        counter += 1


def is_valid_url(url: str) -> bool:
    """Check if string is a valid URL"""
    try:
        result = urlparse(url)
        return all([result.scheme in ['http', 'https', 'ftp'], result.netloc])
    except:
        return False


def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    return Path(filename).suffix.lower()


def get_mime_category(mime_type: str) -> str:
    """Get category from MIME type"""
    if not mime_type:
        return "Other"
    
    mime_type = mime_type.lower()
    
    if mime_type.startswith('video/'):
        return "Videos"
    elif mime_type.startswith('audio/'):
        return "Music"
    elif mime_type.startswith('image/'):
        return "Images"
    elif mime_type in ['application/pdf', 'application/msword', 
                       'application/vnd.openxmlformats-officedocument']:
        return "Documents"
    elif mime_type in ['application/zip', 'application/x-rar', 
                       'application/x-7z-compressed', 'application/x-tar']:
        return "Archives"
    else:
        return "Other"
