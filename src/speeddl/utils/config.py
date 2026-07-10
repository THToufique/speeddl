"""
Configuration management
"""
import json
from pathlib import Path
from typing import Any, Dict, Optional
import appdirs


class Config:
    """Application configuration manager"""
    
    DEFAULT_CONFIG = {
        "download_path": "~/Downloads",
        "num_connections": 8,
        "max_speed": None,  # None for unlimited, otherwise bytes/sec
        "auto_start_downloads": True,
        "show_notifications": True,
        "minimize_to_tray": True,
        "start_on_boot": False,
        "theme": "dark",  # dark, light
        "accent_color": "#7C5CFF",  # Monet seed color, see gui/theme.py
        "browser_integration": True,
        "auto_categorize": True,
        "max_concurrent_downloads": 3,
        "max_retries": 3,
        "chunk_size": 1048576,  # 1MB
        "timeout": 30,
        "user_agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "proxy": None,
        "language": "en",
    }
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            config_dir = Path(appdirs.user_config_dir("speeddl", "speeddl"))
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = str(config_dir / "config.json")
        
        self.config_path = Path(config_path)
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    user_config = json.load(f)
                    # Merge with defaults
                    config = self.DEFAULT_CONFIG.copy()
                    config.update(user_config)
                    return config
            except Exception as e:
                print(f"Error loading config: {e}")
                return self.DEFAULT_CONFIG.copy()
        else:
            return self.DEFAULT_CONFIG.copy()
    
    def save_config(self):
        """Save configuration to file"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value"""
        self.config[key] = value
        self.save_config()
    
    def reset(self):
        """Reset configuration to defaults"""
        self.config = self.DEFAULT_CONFIG.copy()
        self.save_config()
    
    def get_download_path(self) -> Path:
        """Get download path as Path object"""
        return Path(self.config["download_path"]).expanduser()
