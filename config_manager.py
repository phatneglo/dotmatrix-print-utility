"""
Configuration management for print utility.
Handles loading and saving config.json.
"""

import json
import os
from pathlib import Path


class ConfigManager:
    """Manages application configuration."""
    
    def __init__(self, config_file: str = "config.json"):
        """
        Initialize config manager.
        
        Args:
            config_file: Path to config file
        """
        self.config_file = Path(config_file)
        self.config = self._load_defaults()
        self.load()
    
    def _load_defaults(self):
        """Return default configuration."""
        return {
            "dx": 0,
            "dy": 0,
            "cpi": 10,
            "default_printer": "EPSON LX-310",
            "server": {
                "host": "127.0.0.1",
                "port": 9123
            }
        }
    
    def load(self):
        """Load configuration from file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    self.config.update(loaded)
                    # Deep merge for nested dicts
                    if "server" in loaded:
                        self.config["server"].update(loaded["server"])
            except Exception as e:
                # If loading fails, use defaults
                print(f"Warning: Could not load config: {e}")
        else:
            # Create default config file
            self.save()
    
    def save(self):
        """Save configuration to file."""
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    def get(self, key: str, default=None):
        """Get config value."""
        return self.config.get(key, default)
    
    def set(self, key: str, value):
        """Set config value."""
        self.config[key] = value
    
    def update(self, updates: dict):
        """Update multiple config values."""
        self.config.update(updates)
        # Handle nested updates
        if "server" in updates and isinstance(updates["server"], dict):
            self.config["server"].update(updates["server"])
    
    def get_all(self):
        """Get entire config dict."""
        return self.config.copy()

