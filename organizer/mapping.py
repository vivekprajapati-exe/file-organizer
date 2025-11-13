"""
File type mapping and categorization logic
"""
import json
import os
from typing import Dict, List, Optional


class FileTypeMapping:
    """Manages file extension to category mappings"""
    
    def __init__(self, preset_path: Optional[str] = None):
        """
        Initialize with default or custom preset
        
        Args:
            preset_path: Path to JSON preset file. If None, uses default mapping.
        """
        self.categories: Dict[str, List[str]] = {}
        self.reverse_map: Dict[str, str] = {}  # extension -> category
        
        if preset_path and os.path.exists(preset_path):
            self.load_from_file(preset_path)
        else:
            self._load_default()
    
    def _load_default(self):
        """Load the default hardcoded mapping"""
        self.categories = {
            "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".svg", ".ico"],
            "Videos": [".mp4", ".mkv", ".mov", ".avi", ".flv", ".wmv", ".webm", ".m4v", ".mpeg"],
            "Documents": [".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".txt", ".odt", ".rtf", ".csv"],
            "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".wma", ".m4a"],
            "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
            "Code": [".py", ".js", ".java", ".c", ".cpp", ".h", ".hpp", ".html", ".css", ".json", ".xml", ".sql", ".sh", ".bat"],
            "Installers": [".exe", ".msi", ".dmg", ".deb", ".rpm", ".apk"],
            "Others": []
        }
        self._rebuild_reverse_map()
    
    def load_from_file(self, filepath: str):
        """
        Load mapping from JSON file
        
        Args:
            filepath: Path to JSON preset file
            
        Raises:
            FileNotFoundError: If file doesn't exist
            json.JSONDecodeError: If file is not valid JSON
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.categories = data.get('categories', {})
            self._rebuild_reverse_map()
    def save_to_file(self, filepath: str, name: str = "custom", description: str = ""):
        """
        Save current mapping to JSON file
        
        Args:
            filepath: Destination file path
            name: Preset name
            description: Preset description
        """
        data = {
            "name": name,
            "description": description,
            "categories": self.categories
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def _rebuild_reverse_map(self):
        """Rebuild the extension -> category lookup dictionary"""
        self.reverse_map = {}
        for category, extensions in self.categories.items():
            for ext in extensions:
                # Always store lowercase
                self.reverse_map[ext.lower()] = category
    
    def get_category(self, filename: str) -> str:
        """
        Get category for a given filename based on extension
        
        Args:
            filename: Name of the file (or full path)
            
        Returns:
            Category name (e.g., "Images") or "Others" if not found
        """
        _, ext = os.path.splitext(filename)
        ext = ext.lower()
        return self.reverse_map.get(ext, "Others")
    
    def add_extension(self, category: str, extension: str):
        """
        Add an extension to a category
        
        Args:
            category: Category name
            extension: File extension (with or without leading dot)
        """
        if not extension.startswith('.'):
            extension = '.' + extension
        
        extension = extension.lower()
        
        if category not in self.categories:
            self.categories[category] = []
        
        if extension not in self.categories[category]:
            self.categories[category].append(extension)
            self.reverse_map[extension] = category
    
    def remove_extension(self, extension: str) -> bool:
        """
        Remove an extension from all categories
        
        Args:
            extension: File extension to remove
            
        Returns:
            True if extension was found and removed, False otherwise
        """
        if not extension.startswith('.'):
            extension = '.' + extension
        
        extension = extension.lower()
        found = False
        
        for category, extensions in self.categories.items():
            if extension in extensions:
                extensions.remove(extension)
                found = True
        
        if extension in self.reverse_map:
            del self.reverse_map[extension]
            found = True
        
        return found
    
    def add_category(self, category: str, extensions: Optional[List[str]] = None):
        """
        Add a new category
        
        Args:
            category: Category name
            extensions: List of extensions for this category
        """
        if category not in self.categories:
            self.categories[category] = []
        
        if extensions:
            for ext in extensions:
                self.add_extension(category, ext)
    
    def remove_category(self, category: str) -> bool:
        """
        Remove a category and all its extensions
        
        Args:
            category: Category name to remove
            
        Returns:
            True if category existed and was removed
        """
        if category in self.categories:
            # Remove all extensions from reverse map
            for ext in self.categories[category]:
                if ext in self.reverse_map:
                    del self.reverse_map[ext]
            
            del self.categories[category]
            return True
        return False
    
    def get_all_extensions(self) -> List[str]:
        """Get a flat list of all registered extensions"""
        return list(self.reverse_map.keys())
    
    def get_categories(self) -> List[str]:
        """Get list of all category names"""
        return list(self.categories.keys())
    
    def get_extensions_for_category(self, category: str) -> List[str]:
        """Get list of extensions for a specific category"""
        return self.categories.get(category, []).copy()


# Convenience function for quick usage
def get_default_mapping() -> FileTypeMapping:
    """Get a FileTypeMapping instance with default preset loaded"""
    return FileTypeMapping()
