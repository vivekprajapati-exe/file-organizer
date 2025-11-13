"""
File Organizer - Command Line Interface
A CLI version for systems without tkinter
"""
import os
import sys
import queue
import time
from pathlib import Path

from organizer.mapping import FileTypeMapping
from organizer.worker import WorkerManager
from organizer.persistence import PersistenceManager
from organizer.utils import validate_paths, format_file_count


class FileOrganizerCLI:
    """Command-line interface for file organization"""
    
    def __init__(self):
        self.message_queue = queue.Queue()
        self.persistence = PersistenceManager()
        self.mapping = FileTypeMapping()
        self.worker_manager = WorkerManager(self.message_queue)
        self.config = self.persistence.load_config()
    
    def run(self):
        """Main CLI loop"""
        print("\n" + "="*60)
        print("FILE ORGANIZER - Command Line Interface")
        print("="*60 + "\n")
        
        # Get source directory
        source = self._get_source_directory()
        if not source:
            return
        
        # Get destination directory
        dest = self._get_destination_directory(source)
        
        # Get options
        recursive = self._get_yes_no("Include subdirectories (recursive)?", default=True)
        dry_run = self._get_yes_no("Dry run (preview only)?", default=True)
        
        if dry_run:
            print("\n📋 DRY RUN MODE - No files will be moved")
        else:
            operation = self._get_operation_mode()
            collision = self._get_collision_policy()
        
        # Validate paths
        valid, error_msg = validate_paths(source, dest)
        if not valid:
            print(f"\n❌ Error: {error_msg}")
            return
        
        # Confirm
        print(f"\n📁 Source: {source}")
        print(f"📁 Destination: {dest}")
        print(f"🔄 Mode: {'DRY RUN' if dry_run else operation.upper()}")
        
        if not self._get_yes_no("\nProceed with organization?", default=True):
            print("Cancelled.")
            return
        
        # Start organization
        print("\n" + "="*60)
        print("ORGANIZING FILES")
        print("="*60 + "\n")
        
        # Create session log
        session_log = self.persistence.create_session_log()
        
        # Start worker
        success = self.worker_manager.start_organization(
            source_dir=source,
            dest_dir=dest,
            mapping=self.mapping,
            recursive=recursive,
            dry_run=dry_run,
            operation_mode=operation if not dry_run else 'move',
            collision_policy=collision if not dry_run else 'rename'
        )
        
        if not success:
            print("❌ Failed to start worker")
            return
        
        # Monitor progress
        last_percent = -1
        total_files = 0
        
        while self.worker_manager.is_running() or not self.message_queue.empty():
            try:
                msg = self.message_queue.get(timeout=0.1)
                self._handle_message(msg, session_log)
                
                # Update progress bar
                if msg['type'] == 'scan_complete':
                    total_files = msg['data'].get('total', 0)
                elif msg['type'] == 'progress':
                    percent = msg['data'].get('percent', 0)
                    if percent != last_percent and percent % 10 == 0:
                        processed = msg['data'].get('processed', 0)
                        self._print_progress(processed, total_files, percent)
                        last_percent = percent
                
            except queue.Empty:
                time.sleep(0.1)
                continue
        
        print("\n" + "="*60)
        print("✅ COMPLETE")
        print("="*60)
        
        # Save config
        self.config['last_source'] = source
        self.config['last_dest'] = dest
        self.persistence.save_config(self.config)
    
    def _get_source_directory(self) -> str:
        """Get source directory from user"""
        print("📁 Source Directory")
        print("-" * 60)
        
        # Show last used if available
        last_source = self.config.get('last_source', '')
        if last_source and os.path.exists(last_source):
            print(f"Last used: {last_source}")
            if self._get_yes_no("Use this directory?", default=True):
                return last_source
        
        while True:
            source = input("Enter source directory path: ").strip()
            if not source:
                print("❌ Source directory is required")
                continue
            
            # Expand user home directory
            source = os.path.expanduser(source)
            
            if not os.path.exists(source):
                print(f"❌ Directory does not exist: {source}")
                if not self._get_yes_no("Try again?", default=True):
                    return None
                continue
            
            if not os.path.isdir(source):
                print(f"❌ Path is not a directory: {source}")
                continue
            
            return source
    
    def _get_destination_directory(self, source: str) -> str:
        """Get destination directory from user"""
        print("\n📁 Destination Directory")
        print("-" * 60)
        
        if self._get_yes_no("Use source directory as destination (organize in place)?", default=True):
            return source
        
        while True:
            dest = input("Enter destination directory path: ").strip()
            if not dest:
                dest = source
                print(f"Using source as destination: {dest}")
                break
            
            # Expand user home directory
            dest = os.path.expanduser(dest)
            break
        
        return dest
    
    def _get_operation_mode(self) -> str:
        """Get operation mode (move/copy)"""
        print("\n🔄 Operation Mode")
        print("-" * 60)
        print("1. Move files (default)")
        print("2. Copy files")
        
        choice = input("Select (1-2): ").strip()
        return 'copy' if choice == '2' else 'move'
    
    def _get_collision_policy(self) -> str:
        """Get collision policy"""
        print("\n⚠️  File Collision Policy")
        print("-" * 60)
        print("1. Rename with (1), (2), etc. (default)")
        print("2. Skip existing files")
        print("3. Overwrite existing files")
        
        choice = input("Select (1-3): ").strip()
        if choice == '2':
            return 'skip'
        elif choice == '3':
            return 'overwrite'
        else:
            return 'rename'
    
    def _get_yes_no(self, question: str, default: bool = True) -> bool:
        """Get yes/no input from user"""
        default_str = "[Y/n]" if default else "[y/N]"
        response = input(f"{question} {default_str}: ").strip().lower()
        
        if not response:
            return default
        
        return response in ('y', 'yes')
    
    def _handle_message(self, msg: dict, session_log: Path):
        """Handle worker message"""
        msg_type = msg['type']
        message = msg['message']
        data = msg.get('data', {})
        
        if msg_type == 'status':
            print(f"📌 {message}")
        
        elif msg_type == 'scan_complete':
            total = data.get('total', 0)
            print(f"🔍 Found {format_file_count(total)}\n")
        
        elif msg_type == 'file_processed':
            # Print file processing details
            src = data.get('src', '')
            category = data.get('category', '')
            operation = data.get('operation', '')
            filename = os.path.basename(src)
            print(f"   ✓ {filename} → {category}/")
        
        elif msg_type == 'dry_run':
            # Print dry run preview
            src = data.get('src', '')
            category = data.get('category', '')
            filename = os.path.basename(src)
            print(f"   ✓ {filename} → {category}/")
        
        elif msg_type == 'complete':
            stats = data
            print(f"\n📊 Statistics:")
            print(f"   Total: {stats.get('total', 0)}")
            print(f"   Successful: {stats.get('successful', 0)}")
            print(f"   Failed: {stats.get('failed', 0)}")
            print(f"   Skipped: {stats.get('skipped', 0)}")
            
            # Save operation history
            history = data.get('history', [])
            if history:
                self.persistence.save_operation_history(history)
                print(f"\n💾 Operation history saved ({len(history)} operations)")
        
        elif msg_type == 'error':
            print(f"❌ Error: {message}")
        
        elif msg_type == 'warning':
            print(f"⚠️  Warning: {message}")
        
        elif msg_type == 'cancelled':
            print(f"🛑 {message}")
        
        # Log to file
        self.persistence.append_to_log(session_log, message, msg_type.upper())
    
    def _print_progress(self, processed: int, total: int, percent: int):
        """Print progress bar"""
        bar_width = 40
        filled = int(bar_width * percent / 100)
        bar = '█' * filled + '░' * (bar_width - filled)
        print(f"\r   [{bar}] {percent}% ({processed}/{total})", end='', flush=True)


def main():
    """Main entry point"""
    try:
        cli = FileOrganizerCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
