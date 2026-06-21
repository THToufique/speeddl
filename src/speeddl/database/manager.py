"""
Database manager for download history and metadata
"""
import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict
from pathlib import Path
import appdirs


class DatabaseManager:
    """Manages SQLite database for download history"""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            config_dir = Path(appdirs.user_data_dir("speeddl", "speeddl"))
            config_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(config_dir / "downloads.db")
        
        self.db_path = db_path
        self.conn = None
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()
        
        # Downloads table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS downloads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                filepath TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_size INTEGER,
                downloaded_size INTEGER DEFAULT 0,
                status TEXT NOT NULL,
                num_connections INTEGER DEFAULT 8,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                error_message TEXT,
                headers TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Download categories
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                extensions TEXT NOT NULL,
                download_path TEXT
            )
        """)
        
        # Initialize default categories
        default_categories = [
            ("Documents", ".pdf,.doc,.docx,.txt,.rtf,.odt,.xls,.xlsx,.ppt,.pptx", "~/Downloads/Documents"),
            ("Videos", ".mp4,.avi,.mkv,.mov,.wmv,.flv,.webm,.m4v", "~/Downloads/Videos"),
            ("Music", ".mp3,.wav,.flac,.aac,.ogg,.wma,.m4a", "~/Downloads/Music"),
            ("Images", ".jpg,.jpeg,.png,.gif,.bmp,.svg,.webp,.ico", "~/Downloads/Images"),
            ("Archives", ".zip,.rar,.7z,.tar,.gz,.bz2,.xz", "~/Downloads/Archives"),
            ("Programs", ".exe,.deb,.rpm,.appimage,.dmg,.apk", "~/Downloads/Programs"),
        ]
        
        for name, extensions, path in default_categories:
            cursor.execute("""
                INSERT OR IGNORE INTO categories (name, extensions, download_path)
                VALUES (?, ?, ?)
            """, (name, extensions, path))
        
        self.conn.commit()
    
    def add_download(self, url: str, filepath: str, filename: str, 
                    file_size: int = 0, num_connections: int = 8,
                    headers: Optional[Dict] = None) -> int:
        """Add a new download to database"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO downloads (url, filepath, filename, file_size, status, 
                                 num_connections, headers, start_time)
            VALUES (?, ?, ?, ?, 'queued', ?, ?, ?)
        """, (url, filepath, filename, file_size, num_connections, 
              json.dumps(headers) if headers else None, datetime.now()))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def update_download_status(self, download_id: int, status: str, 
                              downloaded_size: int = 0, error_message: str = ""):
        """Update download status"""
        cursor = self.conn.cursor()
        
        if status == 'completed':
            cursor.execute("""
                UPDATE downloads 
                SET status = ?, downloaded_size = ?, end_time = ?
                WHERE id = ?
            """, (status, downloaded_size, datetime.now(), download_id))
        elif status == 'failed':
            cursor.execute("""
                UPDATE downloads 
                SET status = ?, downloaded_size = ?, error_message = ?, end_time = ?
                WHERE id = ?
            """, (status, downloaded_size, error_message, datetime.now(), download_id))
        else:
            cursor.execute("""
                UPDATE downloads 
                SET status = ?, downloaded_size = ?
                WHERE id = ?
            """, (status, downloaded_size, download_id))
        
        self.conn.commit()
    
    def get_download(self, download_id: int) -> Optional[Dict]:
        """Get download by ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM downloads WHERE id = ?", (download_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_downloads(self, status: Optional[str] = None, 
                         limit: int = 100) -> List[Dict]:
        """Get all downloads, optionally filtered by status"""
        cursor = self.conn.cursor()
        
        if status:
            cursor.execute("""
                SELECT * FROM downloads 
                WHERE status = ? 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (status, limit))
        else:
            cursor.execute("""
                SELECT * FROM downloads 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def search_downloads(self, query: str) -> List[Dict]:
        """Search downloads by filename or URL"""
        cursor = self.conn.cursor()
        search_pattern = f"%{query}%"
        cursor.execute("""
            SELECT * FROM downloads 
            WHERE filename LIKE ? OR url LIKE ?
            ORDER BY created_at DESC
            LIMIT 100
        """, (search_pattern, search_pattern))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_download(self, download_id: int):
        """Delete a download record"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM downloads WHERE id = ?", (download_id,))
        self.conn.commit()
    
    def get_statistics(self) -> Dict:
        """Get download statistics"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_downloads,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                SUM(file_size) as total_size,
                SUM(CASE WHEN status = 'completed' THEN file_size ELSE 0 END) as downloaded_size
            FROM downloads
        """)
        
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def get_category_for_file(self, filename: str) -> Optional[str]:
        """Get download category based on file extension"""
        cursor = self.conn.cursor()
        extension = Path(filename).suffix.lower()
        
        cursor.execute("SELECT name, download_path FROM categories")
        for row in cursor.fetchall():
            extensions = row['extensions'].split(',')
            if extension in extensions:
                return row['download_path']
        
        return None
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
