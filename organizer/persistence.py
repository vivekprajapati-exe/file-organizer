"""
Configuration persistence and session management
"""
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime


class PersistenceManager:
    """Manages configuration files, settings, and operation history"""
    
    def __init__(self, config_dir: Optional[str] = None):
        """
        Initialize persistence manager
        
        Args:
            config_dir: Custom config directory. If None, uses default (~/.fileorganizer)
        """
        if config_dir is None:
            # Use home directory
            home = Path.home()
            self.config_dir = home / ".fileorganizer"
        else:
            self.config_dir = Path(config_dir)
        
        # Ensure config directory exists
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # File paths
        self.config_file = self.config_dir / "config.json"
        self.presets_dir = self.config_dir / "presets"
        self.logs_dir = self.config_dir / "logs"
        self.undo_file = self.config_dir / "last_operation.json"
        
        # Ensure subdirectories exist
        self.presets_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        
        # Default configuration
        self.default_config = {
            "version": "0.1.0",
            "last_source": "",
            "last_dest": "",
            "recursive": True,
            "dry_run": True,
            "operation_mode": "move",  # "move" or "copy"
            "collision_policy": "rename",  # "rename", "skip", "overwrite"
            "active_preset": "default",
            "window_geometry": "800x600",
            "theme": "default"
        }
    
    def load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file
        
        Returns:
            Configuration dictionary. Returns default if file doesn't exist.
        """
        if not self.config_file.exists():
            return self.default_config.copy()
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
                # Merge with defaults (in case new keys were added)
                merged = self.default_config.copy()
                merged.update(config)
                return merged
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load config: {e}")
            return self.default_config.copy()
    
    def save_config(self, config: Dict[str, Any]):
        """
        Save configuration to file
        
        Args:
            config: Configuration dictionary to save
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error: Could not save config: {e}")
    
    def update_config(self, **kwargs):
        """
        Update specific configuration values
        
        Args:
            **kwargs: Key-value pairs to update in config
        """
        config = self.load_config()
        config.update(kwargs)
        self.save_config(config)
    
    def save_preset(self, name: str, categories: Dict[str, List[str]], 
                   description: str = "") -> bool:
        """
        Save a file type mapping preset
        
        Args:
            name: Preset name (used as filename)
            categories: Category -> extensions mapping
            description: Preset description
            
        Returns:
            True if saved successfully
        """
        preset_data = {
            "name": name,
            "description": description,
            "created": datetime.now().isoformat(),
            "categories": categories
        }
        
        # Sanitize filename
        safe_name = "".join(c for c in name if c.isalnum() or c in ('-', '_')).lower()
        preset_file = self.presets_dir / f"{safe_name}.json"
        
        try:
            with open(preset_file, 'w', encoding='utf-8') as f:
                json.dump(preset_data, f, indent=2, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"Error saving preset: {e}")
            return False
    
    def load_preset(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Load a preset by name
        
        Args:
            name: Preset name
            
        Returns:
            Preset data dictionary or None if not found
        """
        # Sanitize filename
        safe_name = "".join(c for c in name if c.isalnum() or c in ('-', '_')).lower()
        preset_file = self.presets_dir / f"{safe_name}.json"
        
        if not preset_file.exists():
            return None
        
        try:
            with open(preset_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading preset: {e}")
            return None
    
    def list_presets(self) -> List[Dict[str, str]]:
        """
        List all available presets
        
        Returns:
            List of dicts with 'name' and 'description' keys
        """
        presets = []
        
        for preset_file in self.presets_dir.glob("*.json"):
            try:
                with open(preset_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    presets.append({
                        "name": data.get("name", preset_file.stem),
                        "description": data.get("description", ""),
                        "file": preset_file.stem
                    })
            except (json.JSONDecodeError, IOError):
                continue
        
        return presets
    
    def delete_preset(self, name: str) -> bool:
        """
        Delete a preset
        
        Args:
            name: Preset name
            
        Returns:
            True if deleted successfully
        """
        safe_name = "".join(c for c in name if c.isalnum() or c in ('-', '_')).lower()
        preset_file = self.presets_dir / f"{safe_name}.json"
        
        try:
            if preset_file.exists():
                preset_file.unlink()
                return True
            return False
        except IOError as e:
            print(f"Error deleting preset: {e}")
            return False
    
    def save_operation_history(self, operations: List[Dict[str, str]]):
        """
        Save operation history for undo functionality
        
        Args:
            operations: List of operations, each with 'src', 'dst', 'operation', 'timestamp'
        """
        history_data = {
            "timestamp": datetime.now().isoformat(),
            "operations": operations
        }
        
        try:
            with open(self.undo_file, 'w', encoding='utf-8') as f:
                json.dump(history_data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving operation history: {e}")
    
    def load_operation_history(self) -> Optional[Dict[str, Any]]:
        """
        Load last operation history for undo
        
        Returns:
            History data dictionary or None if not available
        """
        if not self.undo_file.exists():
            return None
        
        try:
            with open(self.undo_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading operation history: {e}")
            return None
    
    def clear_operation_history(self):
        """Clear the undo history"""
        if self.undo_file.exists():
            try:
                self.undo_file.unlink()
            except IOError as e:
                print(f"Error clearing operation history: {e}")
    
    def create_session_log(self, session_id: Optional[str] = None) -> Path:
        """
        Create a new session log file
        
        Args:
            session_id: Optional session identifier. If None, uses timestamp.
            
        Returns:
            Path to the log file
        """
        if session_id is None:
            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        log_file = self.logs_dir / f"session_{session_id}.log"
        
        # Create initial log entry
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(f"File Organizer Session Log\n")
                f.write(f"Started: {datetime.now().isoformat()}\n")
                f.write("=" * 60 + "\n\n")
        except IOError as e:
            print(f"Error creating session log: {e}")
        
        return log_file
    
    def append_to_log(self, log_file: Path, message: str, level: str = "INFO"):
        """
        Append a message to a log file
        
        Args:
            log_file: Path to log file
            message: Log message
            level: Log level (INFO, WARNING, ERROR)
        """
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{timestamp}] {level}: {message}\n")
        except IOError as e:
            print(f"Error writing to log: {e}")
    
    def get_log_files(self, limit: int = 10) -> List[Path]:
        """
        Get list of recent log files
        
        Args:
            limit: Maximum number of log files to return
            
        Returns:
            List of log file paths, sorted by modification time (newest first)
        """
        log_files = list(self.logs_dir.glob("session_*.log"))
        log_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        return log_files[:limit]
    
    def cleanup_old_logs(self, keep_days: int = 30):
        """
        Delete log files older than specified days
        
        Args:
            keep_days: Number of days to keep logs
        """
        import time
        current_time = time.time()
        cutoff_time = current_time - (keep_days * 24 * 60 * 60)
        
        deleted_count = 0
        for log_file in self.logs_dir.glob("session_*.log"):
            try:
                if log_file.stat().st_mtime < cutoff_time:
                    log_file.unlink()
                    deleted_count += 1
            except IOError:
                continue
        
        return deleted_count
    
    def export_config(self, export_path: str) -> bool:
        """
        Export entire configuration (config + presets) to a directory
        
        Args:
            export_path: Directory to export to
            
        Returns:
            True if successful
        """
        import shutil
        
        try:
            export_dir = Path(export_path)
            export_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy config file
            if self.config_file.exists():
                shutil.copy2(self.config_file, export_dir / "config.json")
            
            # Copy presets
            presets_export = export_dir / "presets"
            if self.presets_dir.exists():
                shutil.copytree(self.presets_dir, presets_export, dirs_exist_ok=True)
            
            return True
        except Exception as e:
            print(f"Error exporting config: {e}")
            return False
    
    def import_config(self, import_path: str) -> bool:
        """
        Import configuration from an exported directory
        
        Args:
            import_path: Directory to import from
            
        Returns:
            True if successful
        """
        import shutil
        
        try:
            import_dir = Path(import_path)
            
            # Import config file
            config_import = import_dir / "config.json"
            if config_import.exists():
                shutil.copy2(config_import, self.config_file)
            
            # Import presets
            presets_import = import_dir / "presets"
            if presets_import.exists() and presets_import.is_dir():
                for preset_file in presets_import.glob("*.json"):
                    shutil.copy2(preset_file, self.presets_dir / preset_file.name)
            
            return True
        except Exception as e:
            print(f"Error importing config: {e}")
            return False


# Convenience functions
_default_manager = None


def get_default_manager() -> PersistenceManager:
    """Get the default persistence manager instance (singleton)"""
    global _default_manager
    if _default_manager is None:
        _default_manager = PersistenceManager()
    return _default_manager


def quick_save_config(**kwargs):
    """Quickly update config values using default manager"""
    manager = get_default_manager()
    manager.update_config(**kwargs)


def quick_load_config() -> Dict[str, Any]:
    """Quickly load config using default manager"""
    manager = get_default_manager()
    return manager.load_config()
