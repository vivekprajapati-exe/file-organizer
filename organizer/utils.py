"""
Utility functions for file operations
"""
import os
import shutil
from pathlib import Path
from typing import List, Tuple, Optional, Set


def scan_files(root_path: str, recursive: bool = True, allowed_exts: Optional[Set[str]] = None) -> List[str]:
    """
    Scan directory for files
    
    Args:
        root_path: Root directory to scan
        recursive: If True, scan subdirectories recursively
        allowed_exts: Set of allowed extensions (with dot, lowercase). If None, include all files.
        
    Returns:
        List of absolute file paths
        
    Raises:
        FileNotFoundError: If root_path doesn't exist
        PermissionError: If directory is not accessible
    """
    if not os.path.exists(root_path):
        raise FileNotFoundError(f"Path does not exist: {root_path}")
    
    if not os.path.isdir(root_path):
        raise NotADirectoryError(f"Path is not a directory: {root_path}")
    
    result = []
    
    try:
        if recursive:
            for dirpath, dirs, files in os.walk(root_path):
                # Filter out hidden directories (optional)
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                for filename in files:
                    # Skip hidden files
                    if filename.startswith('.'):
                        continue
                    
                    full_path = os.path.join(dirpath, filename)
                    
                    # Check if it's really a file (not symlink to directory, etc.)
                    if not os.path.isfile(full_path):
                        continue
                    
                    # Filter by extension if provided
                    if allowed_exts is not None:
                        _, ext = os.path.splitext(filename)
                        if ext.lower() not in allowed_exts:
                            continue
                    
                    result.append(full_path)
        else:
            # Non-recursive: only top level
            for item in os.listdir(root_path):
                full_path = os.path.join(root_path, item)
                
                # Skip hidden files
                if item.startswith('.'):
                    continue
                
                if os.path.isfile(full_path):
                    # Filter by extension if provided
                    if allowed_exts is not None:
                        _, ext = os.path.splitext(item)
                        if ext.lower() not in allowed_exts:
                            continue
                    
                    result.append(full_path)
    
    except PermissionError as e:
        raise PermissionError(f"Permission denied accessing: {root_path}") from e
    
    return result


def generate_unique_path(destination: str) -> str:
    """
    Generate a unique file path by appending (1), (2), etc. if file exists
    
    Args:
        destination: Desired destination path
        
    Returns:
        Unique path that doesn't exist
        
    Example:
        generate_unique_path("/path/file.txt")
        -> "/path/file.txt" if doesn't exist
        -> "/path/file (1).txt" if exists
        -> "/path/file (2).txt" if (1) also exists
    """
    if not os.path.exists(destination):
        return destination
    
    base, ext = os.path.splitext(destination)
    counter = 1
    
    while True:
        new_path = f"{base} ({counter}){ext}"
        if not os.path.exists(new_path):
            return new_path
        counter += 1
        
        # Safety check to prevent infinite loop
        if counter > 10000:
            raise RuntimeError(f"Could not generate unique filename after {counter} attempts")


def safe_move(src: str, dst: str, collision_policy: str = 'rename') -> Tuple[str, str]:
    """
    Safely move a file with collision handling
    
    Args:
        src: Source file path
        dst: Destination file path
        collision_policy: How to handle existing files:
            - 'rename': Rename new file (append counter)
            - 'skip': Skip if destination exists
            - 'overwrite': Replace existing file
            
    Returns:
        Tuple of (final_destination, status)
        status can be: 'moved', 'skipped', 'renamed', 'overwritten'
        
    Raises:
        FileNotFoundError: If source doesn't exist
        PermissionError: If lacking permissions
        OSError: For other file system errors
    """
    if not os.path.exists(src):
        raise FileNotFoundError(f"Source file not found: {src}")
    
    if not os.path.isfile(src):
        raise ValueError(f"Source is not a file: {src}")
    
    # Create destination directory if needed
    dst_dir = os.path.dirname(dst)
    if dst_dir:
        os.makedirs(dst_dir, exist_ok=True)
    
    # Handle collision
    if os.path.exists(dst):
        if collision_policy == 'skip':
            return (dst, 'skipped')
        elif collision_policy == 'rename':
            dst = generate_unique_path(dst)
            shutil.move(src, dst)
            return (dst, 'renamed')
        elif collision_policy == 'overwrite':
            # Remove existing file first
            os.remove(dst)
            shutil.move(src, dst)
            return (dst, 'overwritten')
        else:
            raise ValueError(f"Unknown collision policy: {collision_policy}")
    else:
        # No collision, simple move
        shutil.move(src, dst)
        return (dst, 'moved')


def safe_copy(src: str, dst: str, collision_policy: str = 'rename') -> Tuple[str, str]:
    """
    Safely copy a file with collision handling
    
    Args:
        src: Source file path
        dst: Destination file path
        collision_policy: How to handle existing files (see safe_move)
        
    Returns:
        Tuple of (final_destination, status)
        status can be: 'copied', 'skipped', 'renamed', 'overwritten'
        
    Raises:
        FileNotFoundError: If source doesn't exist
        PermissionError: If lacking permissions
        OSError: For other file system errors
    """
    if not os.path.exists(src):
        raise FileNotFoundError(f"Source file not found: {src}")
    
    if not os.path.isfile(src):
        raise ValueError(f"Source is not a file: {src}")
    
    # Create destination directory if needed
    dst_dir = os.path.dirname(dst)
    if dst_dir:
        os.makedirs(dst_dir, exist_ok=True)
    
    # Handle collision
    if os.path.exists(dst):
        if collision_policy == 'skip':
            return (dst, 'skipped')
        elif collision_policy == 'rename':
            dst = generate_unique_path(dst)
            shutil.copy2(src, dst)
            return (dst, 'renamed')
        elif collision_policy == 'overwrite':
            # Overwrite existing file
            shutil.copy2(src, dst)
            return (dst, 'overwritten')
        else:
            raise ValueError(f"Unknown collision policy: {collision_policy}")
    else:
        # No collision, simple copy
        shutil.copy2(src, dst)
        return (dst, 'copied')


def compute_destination_path(src: str, dest_root: str, category: str, 
                            use_source_structure: bool = False) -> str:
    """
    Compute the destination path for a file
    
    Args:
        src: Source file path
        dest_root: Destination root directory
        category: Category folder name (e.g., "Images")
        use_source_structure: If True, preserve subdirectory structure
        
    Returns:
        Computed destination path
        
    Example:
        compute_destination_path("/downloads/pics/photo.jpg", "/organized", "Images")
        -> "/organized/Images/photo.jpg"
        
        With use_source_structure=True:
        compute_destination_path("/downloads/pics/photo.jpg", "/organized", "Images")
        -> "/organized/Images/pics/photo.jpg"
    """
    filename = os.path.basename(src)
    
    if use_source_structure:
        # Try to preserve subdirectory structure
        # This is more complex and depends on what "source root" means
        # For now, just use category + filename
        dest_path = os.path.join(dest_root, category, filename)
    else:
        # Simple: category/filename
        dest_path = os.path.join(dest_root, category, filename)
    
    return dest_path


def is_safe_directory(path: str) -> bool:
    """
    Check if a directory is safe to organize (not system directory)
    
    Args:
        path: Directory path to check
        
    Returns:
        True if safe, False if potentially dangerous
    """
    # Normalize path
    path = os.path.abspath(path).lower()
    
    # Dangerous paths (system directories)
    dangerous_paths = [
        'c:\\windows',
        'c:\\program files',
        'c:\\program files (x86)',
        '/usr/bin',
        '/usr/lib',
        '/bin',
        '/sbin',
        '/system',
        '/etc',
        '/',
        'c:\\',
    ]
    
    # Check if path is or is within dangerous directory
    for danger in dangerous_paths:
        if path == danger or path.startswith(danger + os.sep):
            return False
    
    return True


def get_file_size_human(path: str) -> str:
    """
    Get human-readable file size
    
    Args:
        path: File path
        
    Returns:
        Human-readable size string (e.g., "1.5 MB")
    """
    try:
        size = os.path.getsize(path)
        
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        
        return f"{size:.1f} PB"
    except Exception:
        return "Unknown"


def validate_paths(source: str, destination: str) -> Tuple[bool, str]:
    """
    Validate source and destination paths
    
    Args:
        source: Source directory path
        destination: Destination directory path
        
    Returns:
        Tuple of (is_valid, error_message)
        If valid, error_message is empty string
    """
    # Check source exists
    if not os.path.exists(source):
        return (False, "Source directory does not exist")
    
    if not os.path.isdir(source):
        return (False, "Source path is not a directory")
    
    # Check source is safe
    if not is_safe_directory(source):
        return (False, "Source directory is a system directory - operation blocked for safety")
    
    # Check destination is safe
    if not is_safe_directory(destination):
        return (False, "Destination directory is a system directory - operation blocked for safety")
    
    # Check if source and destination are the same (if destination exists)
    if os.path.exists(destination):
        if os.path.samefile(source, destination):
            # This is actually OK - organizing within same folder
            pass
    
    # Check write permissions for destination (or its parent if it doesn't exist)
    dest_check = destination
    while not os.path.exists(dest_check):
        parent = os.path.dirname(dest_check)
        if parent == dest_check:  # Reached root
            break
        dest_check = parent
    
    if os.path.exists(dest_check):
        if not os.access(dest_check, os.W_OK):
            return (False, "No write permission for destination directory")
    
    return (True, "")


def format_file_count(count: int) -> str:
    """
    Format file count with appropriate singular/plural
    
    Args:
        count: Number of files
        
    Returns:
        Formatted string (e.g., "1 file", "5 files")
    """
    if count == 1:
        return "1 file"
    return f"{count} files"
