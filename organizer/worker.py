"""
Worker thread for background file organization operations
"""
import os
import threading
import queue
from typing import List, Dict, Optional, Set, Any
from datetime import datetime
from pathlib import Path

from .mapping import FileTypeMapping
from .utils import (
    scan_files, safe_move, safe_copy, compute_destination_path,
    validate_paths, get_file_size_human
)


class WorkerThread(threading.Thread):
    """
    Background worker thread for file organization operations.
    Communicates with GUI via thread-safe queue.
    """
    
    def __init__(self, 
                 source_dir: str,
                 dest_dir: str,
                 mapping: FileTypeMapping,
                 message_queue: queue.Queue,
                 recursive: bool = True,
                 dry_run: bool = True,
                 operation_mode: str = 'move',  # 'move' or 'copy'
                 collision_policy: str = 'rename',  # 'rename', 'skip', 'overwrite'
                 allowed_extensions: Optional[Set[str]] = None):
        """
        Initialize worker thread
        
        Args:
            source_dir: Source directory to scan
            dest_dir: Destination directory for organized files
            mapping: FileTypeMapping instance for categorization
            message_queue: Queue for sending messages to GUI
            recursive: Scan subdirectories recursively
            dry_run: If True, simulate operations without actually moving files
            operation_mode: 'move' or 'copy'
            collision_policy: 'rename', 'skip', or 'overwrite'
            allowed_extensions: Optional set of extensions to filter (e.g., {'.jpg', '.png'})
        """
        super().__init__(daemon=True)
        
        self.source_dir = source_dir
        self.dest_dir = dest_dir
        self.mapping = mapping
        self.message_queue = message_queue
        self.recursive = recursive
        self.dry_run = dry_run
        self.operation_mode = operation_mode
        self.collision_policy = collision_policy
        self.allowed_extensions = allowed_extensions
        
        # Control flags
        self._cancel_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Start unpaused
        
        # Statistics
        self.total_files = 0
        self.processed_files = 0
        self.successful_operations = 0
        self.failed_operations = 0
        self.skipped_operations = 0
        
        # Operation history for undo
        self.operation_history: List[Dict[str, str]] = []
        
        # Current state
        self._is_running = False
        self._is_paused = False
    
    def run(self):
        """Main worker thread execution"""
        self._is_running = True
        
        try:
            # Step 1: Validate paths
            self._send_message('status', 'Validating paths...')
            valid, error_msg = validate_paths(self.source_dir, self.dest_dir)
            if not valid:
                self._send_message('error', error_msg, fatal=True)
                return
            
            # Step 2: Scan files
            self._send_message('status', 'Scanning files...')
            files = self._scan_directory()
            
            if self._cancel_event.is_set():
                self._send_message('cancelled', 'Operation cancelled during scan')
                return
            
            if not files:
                self._send_message('warning', 'No files found to organize')
                self._send_message('complete', f'Completed: 0 files processed')
                return
            
            self.total_files = len(files)
            self._send_message('scan_complete', f'Found {self.total_files} files', 
                             data={'total': self.total_files})
            
            # Step 3: Process files
            self._send_message('status', f'{"Simulating" if self.dry_run else "Organizing"} files...')
            self._process_files(files)
            
            # Step 4: Send completion message
            if self._cancel_event.is_set():
                self._send_message('cancelled', 
                    f'Operation cancelled. Processed {self.processed_files}/{self.total_files} files')
            else:
                summary = (f'Completed: {self.successful_operations} successful, '
                          f'{self.failed_operations} failed, '
                          f'{self.skipped_operations} skipped')
                self._send_message('complete', summary, data={
                    'total': self.total_files,
                    'successful': self.successful_operations,
                    'failed': self.failed_operations,
                    'skipped': self.skipped_operations,
                    'history': self.operation_history if not self.dry_run else []
                })
        
        except Exception as e:
            self._send_message('error', f'Unexpected error: {str(e)}', fatal=True)
        
        finally:
            self._is_running = False
    
    def _scan_directory(self) -> List[str]:
        """
        Scan source directory for files
        
        Returns:
            List of file paths to process
        """
        try:
            files = scan_files(
                self.source_dir,
                recursive=self.recursive,
                allowed_exts=self.allowed_extensions
            )
            return files
        except PermissionError as e:
            self._send_message('error', f'Permission denied: {e}', fatal=True)
            return []
        except Exception as e:
            self._send_message('error', f'Error scanning directory: {e}', fatal=True)
            return []
    
    def _process_files(self, files: List[str]):
        """
        Process each file (move/copy or simulate)
        
        Args:
            files: List of file paths to process
        """
        for file_path in files:
            # Check for cancellation
            if self._cancel_event.is_set():
                break
            
            # Check for pause
            self._pause_event.wait()
            
            # Process single file
            self._process_single_file(file_path)
            
            # Update progress
            self.processed_files += 1
            progress_percent = int((self.processed_files / self.total_files) * 100)
            
            self._send_message('progress', 
                f'Processing {self.processed_files}/{self.total_files}',
                data={
                    'processed': self.processed_files,
                    'total': self.total_files,
                    'percent': progress_percent
                })
    
    def _process_single_file(self, file_path: str):
        """
        Process a single file
        
        Args:
            file_path: Path to file to process
        """
        try:
            filename = os.path.basename(file_path)
            
            # Get category for this file
            category = self.mapping.get_category(filename)
            
            # Compute destination path
            dest_path = compute_destination_path(
                file_path,
                self.dest_dir,
                category
            )
            
            # Get file size for logging
            file_size = get_file_size_human(file_path)
            
            if self.dry_run:
                # Dry run: just log what would happen
                self._send_message('dry_run', 
                    f'Would {self.operation_mode}: {filename} -> {category}/',
                    data={
                        'src': file_path,
                        'dst': dest_path,
                        'category': category,
                        'operation': self.operation_mode,
                        'size': file_size
                    })
                self.successful_operations += 1
            else:
                # Actually perform the operation
                self._perform_operation(file_path, dest_path, filename, category, file_size)
        
        except Exception as e:
            self.failed_operations += 1
            self._send_message('error', 
                f'Error processing {os.path.basename(file_path)}: {str(e)}',
                data={'file': file_path, 'error': str(e)})
    
    def _perform_operation(self, src: str, dst: str, filename: str, 
                          category: str, file_size: str):
        """
        Perform actual move or copy operation
        
        Args:
            src: Source file path
            dst: Destination file path
            filename: File name for logging
            category: Category name for logging
            file_size: Human-readable file size
        """
        try:
            if self.operation_mode == 'move':
                final_path, status = safe_move(src, dst, self.collision_policy)
            else:  # copy
                final_path, status = safe_copy(src, dst, self.collision_policy)
            
            # Record operation for undo (only for moves)
            if self.operation_mode == 'move' and status in ('moved', 'renamed', 'overwritten'):
                self.operation_history.append({
                    'src': src,
                    'dst': final_path,
                    'operation': status,
                    'timestamp': datetime.now().isoformat()
                })
            
            # Update statistics
            if status == 'skipped':
                self.skipped_operations += 1
            else:
                self.successful_operations += 1
            
            # Send message
            message = f'{status.capitalize()}: {filename} -> {category}/'
            if status == 'renamed':
                message += f' (as {os.path.basename(final_path)})'
            
            self._send_message('file_processed',
                message,
                data={
                    'src': src,
                    'dst': final_path,
                    'category': category,
                    'operation': self.operation_mode,
                    'status': status,
                    'size': file_size
                })
        
        except PermissionError as e:
            self.failed_operations += 1
            self._send_message('error',
                f'Permission denied: {filename}',
                data={'file': src, 'error': str(e)})
        
        except Exception as e:
            self.failed_operations += 1
            self._send_message('error',
                f'Failed to {self.operation_mode} {filename}: {str(e)}',
                data={'file': src, 'error': str(e)})
    
    def _send_message(self, msg_type: str, message: str, 
                     data: Optional[Dict[str, Any]] = None,
                     fatal: bool = False):
        """
        Send message to GUI via queue
        
        Args:
            msg_type: Type of message (status, progress, error, etc.)
            message: Human-readable message
            data: Additional data dictionary
            fatal: If True, this is a fatal error that should stop execution
        """
        msg = {
            'type': msg_type,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'data': data or {},
            'fatal': fatal
        }
        
        try:
            self.message_queue.put(msg, block=False)
        except queue.Full:
            # Queue is full, skip this message (shouldn't happen with unlimited queue)
            pass
    
    # Control methods (called from main thread)
    
    def cancel(self):
        """Request cancellation of operation"""
        self._cancel_event.set()
        self._is_running = False
    
    def pause(self):
        """Pause operation"""
        self._pause_event.clear()
        self._is_paused = True
    
    def resume(self):
        """Resume paused operation"""
        self._pause_event.set()
        self._is_paused = False
    
    def is_running(self) -> bool:
        """Check if worker is currently running"""
        return self._is_running
    
    def is_paused(self) -> bool:
        """Check if worker is paused"""
        return self._is_paused
    
    def is_alive_and_working(self) -> bool:
        """Check if thread is alive and not finished"""
        return self.is_alive() and self._is_running
    
    def get_progress(self) -> Dict[str, Any]:
        """
        Get current progress statistics
        
        Returns:
            Dictionary with progress information
        """
        if self.total_files > 0:
            percent = int((self.processed_files / self.total_files) * 100)
        else:
            percent = 0
        
        return {
            'total': self.total_files,
            'processed': self.processed_files,
            'successful': self.successful_operations,
            'failed': self.failed_operations,
            'skipped': self.skipped_operations,
            'percent': percent,
            'is_running': self._is_running,
            'is_paused': self._is_paused
        }


class WorkerManager:
    """
    Manages worker threads and provides a simplified interface
    """
    
    def __init__(self, message_queue: queue.Queue):
        """
        Initialize worker manager
        
        Args:
            message_queue: Queue for receiving messages from workers
        """
        self.message_queue = message_queue
        self.current_worker: Optional[WorkerThread] = None
    
    def start_organization(self,
                          source_dir: str,
                          dest_dir: str,
                          mapping: FileTypeMapping,
                          **kwargs) -> bool:
        """
        Start file organization operation
        
        Args:
            source_dir: Source directory
            dest_dir: Destination directory
            mapping: FileTypeMapping instance
            **kwargs: Additional options (recursive, dry_run, etc.)
        
        Returns:
            True if started successfully, False if already running
        """
        if self.current_worker and self.current_worker.is_alive_and_working():
            return False  # Already running
        
        # Create and start new worker
        self.current_worker = WorkerThread(
            source_dir=source_dir,
            dest_dir=dest_dir,
            mapping=mapping,
            message_queue=self.message_queue,
            **kwargs
        )
        
        self.current_worker.start()
        return True
    
    def cancel(self):
        """Cancel current operation"""
        if self.current_worker:
            self.current_worker.cancel()
    
    def pause(self):
        """Pause current operation"""
        if self.current_worker:
            self.current_worker.pause()
    
    def resume(self):
        """Resume paused operation"""
        if self.current_worker:
            self.current_worker.resume()
    
    def is_running(self) -> bool:
        """Check if any worker is running"""
        return (self.current_worker is not None and 
                self.current_worker.is_alive_and_working())
    
    def is_paused(self) -> bool:
        """Check if current worker is paused"""
        if self.current_worker:
            return self.current_worker.is_paused()
        return False
    
    def get_progress(self) -> Optional[Dict[str, Any]]:
        """Get current progress"""
        if self.current_worker:
            return self.current_worker.get_progress()
        return None
    
    def get_operation_history(self) -> List[Dict[str, str]]:
        """Get operation history from last run (for undo)"""
        if self.current_worker:
            return self.current_worker.operation_history
        return []
    
    def cleanup(self):
        """Clean up finished workers"""
        if self.current_worker and not self.current_worker.is_alive():
            self.current_worker = None
