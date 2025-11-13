"""
File Organizer - Main GUI Application
A desktop application to automatically organize files by type
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import queue
import os
from pathlib import Path
from typing import Optional

from organizer.mapping import FileTypeMapping
from organizer.worker import WorkerManager
from organizer.persistence import PersistenceManager
from organizer.utils import validate_paths, format_file_count


class FileOrganizerApp:
    """Main application window"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("File Organizer")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Initialize components
        self.message_queue = queue.Queue()
        self.persistence = PersistenceManager()
        self.mapping = FileTypeMapping()
        self.worker_manager = WorkerManager(self.message_queue)
        
        # Load configuration
        self.config = self.persistence.load_config()
        
        # State variables
        self.is_organizing = False
        self.session_log = None
        
        # Setup UI
        self._setup_ui()
        self._load_config_to_ui()
        
        # Start queue polling
        self._poll_queue()
        
        # Set window close handler
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _setup_ui(self):
        """Setup the user interface"""
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        
        # Create sections
        self._create_path_section(main_frame)
        self._create_options_section(main_frame)
        self._create_action_section(main_frame)
        self._create_progress_section(main_frame)
        self._create_log_section(main_frame)
        self._create_status_bar(main_frame)
    
    def _create_path_section(self, parent):
        """Create source and destination path selection section"""
        path_frame = ttk.LabelFrame(parent, text="Folder Selection", padding="10")
        path_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        path_frame.columnconfigure(1, weight=1)
        
        # Source directory
        ttk.Label(path_frame, text="Source Folder:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.source_var = tk.StringVar()
        source_entry = ttk.Entry(path_frame, textvariable=self.source_var)
        source_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Button(path_frame, text="Browse...", command=self._browse_source).grid(row=0, column=2)
        
        # Destination directory
        ttk.Label(path_frame, text="Destination Folder:").grid(row=1, column=0, sticky=tk.W, pady=5)
        
        self.dest_var = tk.StringVar()
        dest_entry = ttk.Entry(path_frame, textvariable=self.dest_var)
        dest_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5)
        
        ttk.Button(path_frame, text="Browse...", command=self._browse_dest).grid(row=1, column=2)
        
        # Use source as destination checkbox
        self.use_source_as_dest_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            path_frame, 
            text="Use source folder as destination (organize in place)",
            variable=self.use_source_as_dest_var,
            command=self._toggle_dest_folder
        ).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=5)
    
    def _create_options_section(self, parent):
        """Create options section"""
        options_frame = ttk.LabelFrame(parent, text="Options", padding="10")
        options_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        options_frame.columnconfigure(1, weight=1)
        
        # Row 1: Recursive and Dry Run
        row1_frame = ttk.Frame(options_frame)
        row1_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.recursive_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            row1_frame, 
            text="Include subdirectories (recursive)",
            variable=self.recursive_var
        ).pack(side=tk.LEFT, padx=(0, 20))
        
        self.dry_run_var = tk.BooleanVar(value=True)
        dry_run_check = ttk.Checkbutton(
            row1_frame, 
            text="Dry Run (preview only - no changes)",
            variable=self.dry_run_var
        )
        dry_run_check.pack(side=tk.LEFT)
        
        # Row 2: Operation mode
        row2_frame = ttk.Frame(options_frame)
        row2_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(row2_frame, text="Operation:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.operation_var = tk.StringVar(value="move")
        ttk.Radiobutton(
            row2_frame, text="Move files", 
            variable=self.operation_var, value="move"
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(
            row2_frame, text="Copy files", 
            variable=self.operation_var, value="copy"
        ).pack(side=tk.LEFT)
        
        # Row 3: Collision policy
        row3_frame = ttk.Frame(options_frame)
        row3_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(row3_frame, text="If file exists:").pack(side=tk.LEFT, padx=(0, 10))
        
        self.collision_var = tk.StringVar(value="rename")
        ttk.Radiobutton(
            row3_frame, text="Rename (file (1).ext)", 
            variable=self.collision_var, value="rename"
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(
            row3_frame, text="Skip", 
            variable=self.collision_var, value="skip"
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(
            row3_frame, text="Overwrite", 
            variable=self.collision_var, value="overwrite"
        ).pack(side=tk.LEFT)
    
    def _create_action_section(self, parent):
        """Create action buttons section"""
        action_frame = ttk.Frame(parent)
        action_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Left side buttons
        left_frame = ttk.Frame(action_frame)
        left_frame.pack(side=tk.LEFT)
        
        self.start_button = ttk.Button(
            left_frame, text="▶ Start", 
            command=self._start_organization,
            style="Accent.TButton"
        )
        self.start_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.pause_button = ttk.Button(
            left_frame, text="⏸ Pause", 
            command=self._pause_organization,
            state=tk.DISABLED
        )
        self.pause_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.resume_button = ttk.Button(
            left_frame, text="▶ Resume", 
            command=self._resume_organization,
            state=tk.DISABLED
        )
        self.resume_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.cancel_button = ttk.Button(
            left_frame, text="⏹ Cancel", 
            command=self._cancel_organization,
            state=tk.DISABLED
        )
        self.cancel_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Right side buttons
        right_frame = ttk.Frame(action_frame)
        right_frame.pack(side=tk.RIGHT)
        
        ttk.Button(
            right_frame, text="Edit Categories", 
            command=self._edit_categories
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            right_frame, text="Settings", 
            command=self._show_settings
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            right_frame, text="About", 
            command=self._show_about
        ).pack(side=tk.LEFT)
    
    def _create_progress_section(self, parent):
        """Create progress bar section"""
        progress_frame = ttk.LabelFrame(parent, text="Progress", padding="10")
        progress_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        progress_frame.columnconfigure(0, weight=1)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            progress_frame, 
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Progress label
        self.progress_label = ttk.Label(progress_frame, text="Ready to organize files")
        self.progress_label.grid(row=1, column=0, sticky=tk.W)
    
    def _create_log_section(self, parent):
        """Create log console section"""
        log_frame = ttk.LabelFrame(parent, text="Log", padding="10")
        log_frame.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        parent.rowconfigure(4, weight=1)
        
        # Scrolled text widget
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            height=15,
            wrap=tk.WORD,
            state=tk.DISABLED
        )
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure tags for colored output
        self.log_text.tag_configure("info", foreground="black")
        self.log_text.tag_configure("success", foreground="green")
        self.log_text.tag_configure("warning", foreground="orange")
        self.log_text.tag_configure("error", foreground="red")
        self.log_text.tag_configure("dry_run", foreground="blue")
        
        # Clear log button
        ttk.Button(
            log_frame, text="Clear Log", 
            command=self._clear_log
        ).grid(row=1, column=0, sticky=tk.E, pady=(5, 0))
    
    def _create_status_bar(self, parent):
        """Create status bar at bottom"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=5, column=0, sticky=(tk.W, tk.E))
        
        self.status_label = ttk.Label(status_frame, text="Ready")
        self.status_label.pack(side=tk.LEFT)
        
        # Version info
        ttk.Label(status_frame, text="v0.1.0").pack(side=tk.RIGHT)
    
    # Event Handlers
    
    def _browse_source(self):
        """Browse for source directory"""
        directory = filedialog.askdirectory(
            title="Select Source Folder",
            initialdir=self.source_var.get() or os.path.expanduser("~")
        )
        if directory:
            self.source_var.set(directory)
            if self.use_source_as_dest_var.get():
                self.dest_var.set(directory)
    
    def _browse_dest(self):
        """Browse for destination directory"""
        directory = filedialog.askdirectory(
            title="Select Destination Folder",
            initialdir=self.dest_var.get() or os.path.expanduser("~")
        )
        if directory:
            self.dest_var.set(directory)
    
    def _toggle_dest_folder(self):
        """Toggle destination folder based on checkbox"""
        if self.use_source_as_dest_var.get():
            self.dest_var.set(self.source_var.get())
    
    def _start_organization(self):
        """Start file organization"""
        # Validate inputs
        source = self.source_var.get()
        dest = self.dest_var.get() if not self.use_source_as_dest_var.get() else source
        
        if not source:
            messagebox.showerror("Error", "Please select a source folder")
            return
        
        if not os.path.exists(source):
            messagebox.showerror("Error", "Source folder does not exist")
            return
        
        # Validate paths
        valid, error_msg = validate_paths(source, dest)
        if not valid:
            messagebox.showerror("Error", error_msg)
            return
        
        # Confirm if not dry run
        if not self.dry_run_var.get():
            mode = self.operation_var.get()
            response = messagebox.askyesno(
                "Confirm Operation",
                f"This will {mode} files from:\n{source}\n\nto:\n{dest}\n\nContinue?"
            )
            if not response:
                return
        
        # Update UI state
        self.is_organizing = True
        self._update_button_states()
        self._clear_log()
        self.progress_var.set(0)
        
        # Create session log
        self.session_log = self.persistence.create_session_log()
        
        # Log start
        mode_text = "DRY RUN" if self.dry_run_var.get() else self.operation_var.get().upper()
        self._log(f"Starting organization ({mode_text})...", "info")
        self._log(f"Source: {source}", "info")
        self._log(f"Destination: {dest}", "info")
        
        # Save config
        self.config['last_source'] = source
        self.config['last_dest'] = dest
        self.config['recursive'] = self.recursive_var.get()
        self.config['dry_run'] = self.dry_run_var.get()
        self.config['operation_mode'] = self.operation_var.get()
        self.config['collision_policy'] = self.collision_var.get()
        self.persistence.save_config(self.config)
        
        # Start worker
        success = self.worker_manager.start_organization(
            source_dir=source,
            dest_dir=dest,
            mapping=self.mapping,
            recursive=self.recursive_var.get(),
            dry_run=self.dry_run_var.get(),
            operation_mode=self.operation_var.get(),
            collision_policy=self.collision_var.get()
        )
        
        if not success:
            self._log("Failed to start worker (already running?)", "error")
            self.is_organizing = False
            self._update_button_states()
    
    def _pause_organization(self):
        """Pause current organization"""
        self.worker_manager.pause()
        self._log("Operation paused", "warning")
        self._update_button_states()
    
    def _resume_organization(self):
        """Resume paused organization"""
        self.worker_manager.resume()
        self._log("Operation resumed", "info")
        self._update_button_states()
    
    def _cancel_organization(self):
        """Cancel current organization"""
        response = messagebox.askyesno(
            "Confirm Cancellation",
            "Are you sure you want to cancel the current operation?"
        )
        if response:
            self.worker_manager.cancel()
            self._log("Cancellation requested...", "warning")
    
    def _edit_categories(self):
        """Open category editor dialog"""
        CategoryEditorDialog(self.root, self.mapping)
    
    def _show_settings(self):
        """Show settings dialog"""
        SettingsDialog(self.root, self.config, self.persistence)
    
    def _show_about(self):
        """Show about dialog"""
        about_text = """File Organizer v0.1.0

A desktop application to automatically organize files by type.

Features:
• Automatic file categorization
• Move or copy operations
• Dry-run preview mode
• Pause/resume/cancel controls
• Customizable file type mappings

Developed as part of Python Projects series.
"""
        messagebox.showinfo("About File Organizer", about_text)
    
    def _clear_log(self):
        """Clear the log console"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def _log(self, message: str, level: str = "info"):
        """Add message to log console"""
        self.log_text.config(state=tk.NORMAL)
        
        # Add timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Map level to tag
        tag_map = {
            "info": "info",
            "success": "success",
            "warning": "warning",
            "error": "error",
            "dry_run": "dry_run"
        }
        tag = tag_map.get(level, "info")
        
        # Insert message
        self.log_text.insert(tk.END, f"[{timestamp}] ", "info")
        self.log_text.insert(tk.END, f"{message}\n", tag)
        
        # Auto-scroll to bottom
        self.log_text.see(tk.END)
        
        self.log_text.config(state=tk.DISABLED)
        
        # Also log to file if session log exists
        if self.session_log:
            self.persistence.append_to_log(self.session_log, message, level.upper())
    
    def _update_button_states(self):
        """Update button enabled/disabled states"""
        is_running = self.worker_manager.is_running()
        is_paused = self.worker_manager.is_paused()
        
        if is_running:
            self.start_button.config(state=tk.DISABLED)
            self.cancel_button.config(state=tk.NORMAL)
            
            if is_paused:
                self.pause_button.config(state=tk.DISABLED)
                self.resume_button.config(state=tk.NORMAL)
            else:
                self.pause_button.config(state=tk.NORMAL)
                self.resume_button.config(state=tk.DISABLED)
        else:
            self.start_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.resume_button.config(state=tk.DISABLED)
            self.cancel_button.config(state=tk.DISABLED)
    
    def _load_config_to_ui(self):
        """Load saved configuration to UI"""
        self.source_var.set(self.config.get('last_source', ''))
        self.dest_var.set(self.config.get('last_dest', ''))
        self.recursive_var.set(self.config.get('recursive', True))
        self.dry_run_var.set(self.config.get('dry_run', True))
        self.operation_var.set(self.config.get('operation_mode', 'move'))
        self.collision_var.set(self.config.get('collision_policy', 'rename'))
    
    def _poll_queue(self):
        """Poll message queue for updates from worker"""
        try:
            while True:
                msg = self.message_queue.get_nowait()
                self._handle_worker_message(msg)
        except queue.Empty:
            pass
        
        # Schedule next poll
        self.root.after(100, self._poll_queue)
    
    def _handle_worker_message(self, msg: dict):
        """Handle message from worker thread"""
        msg_type = msg['type']
        message = msg['message']
        data = msg.get('data', {})
        
        if msg_type == 'status':
            self.status_label.config(text=message)
            self._log(message, "info")
        
        elif msg_type == 'scan_complete':
            total = data.get('total', 0)
            self._log(f"Found {format_file_count(total)}", "success")
            self.status_label.config(text=f"Processing {total} files...")
        
        elif msg_type == 'progress':
            percent = data.get('percent', 0)
            processed = data.get('processed', 0)
            total = data.get('total', 0)
            
            self.progress_var.set(percent)
            self.progress_label.config(text=f"Processing: {processed} / {total} ({percent}%)")
            self.status_label.config(text=f"Processing {processed}/{total}...")
        
        elif msg_type == 'file_processed':
            category = data.get('category', '')
            status = data.get('status', '')
            src = data.get('src', '')
            filename = os.path.basename(src)
            
            self._log(f"{status.capitalize()}: {filename} → {category}/", "success")
        
        elif msg_type == 'dry_run':
            category = data.get('category', '')
            src = data.get('src', '')
            filename = os.path.basename(src)
            operation = data.get('operation', 'move')
            
            self._log(f"Would {operation}: {filename} → {category}/", "dry_run")
        
        elif msg_type == 'complete':
            stats = data
            self.progress_var.set(100)
            
            summary = (f"✓ Completed: {stats.get('successful', 0)} successful, "
                      f"{stats.get('failed', 0)} failed, "
                      f"{stats.get('skipped', 0)} skipped")
            
            self._log(summary, "success")
            self.progress_label.config(text=summary)
            self.status_label.config(text="Complete")
            
            # Save operation history
            history = data.get('history', [])
            if history:
                self.persistence.save_operation_history(history)
                self._log(f"Operation history saved ({len(history)} operations)", "info")
            
            self.is_organizing = False
            self._update_button_states()
            
            # Show completion message
            if not self.dry_run_var.get():
                messagebox.showinfo("Complete", summary)
        
        elif msg_type == 'error':
            self._log(f"Error: {message}", "error")
            if msg.get('fatal'):
                self.is_organizing = False
                self._update_button_states()
                messagebox.showerror("Error", message)
        
        elif msg_type == 'warning':
            self._log(f"Warning: {message}", "warning")
        
        elif msg_type == 'cancelled':
            self._log(message, "warning")
            self.status_label.config(text="Cancelled")
            self.is_organizing = False
            self._update_button_states()
    
    def _on_closing(self):
        """Handle window close event"""
        if self.is_organizing:
            response = messagebox.askyesno(
                "Confirm Exit",
                "An operation is in progress. Cancel and exit?"
            )
            if response:
                self.worker_manager.cancel()
                self.root.destroy()
        else:
            self.root.destroy()


class CategoryEditorDialog:
    """Dialog for editing file type categories"""
    
    def __init__(self, parent, mapping: FileTypeMapping):
        self.mapping = mapping
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Edit Categories")
        self.dialog.geometry("600x500")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._setup_ui()
        self._load_categories()
    
    def _setup_ui(self):
        """Setup dialog UI"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Info label
        ttk.Label(
            main_frame, 
            text="Customize file type categories and extensions"
        ).pack(pady=(0, 10))
        
        # Listbox with scrollbar
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.category_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        self.category_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.category_listbox.yview)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Close", command=self.dialog.destroy).pack(side=tk.RIGHT)
    
    def _load_categories(self):
        """Load categories into listbox"""
        self.category_listbox.delete(0, tk.END)
        
        for category in sorted(self.mapping.get_categories()):
            extensions = self.mapping.get_extensions_for_category(category)
            ext_text = ", ".join(extensions[:5])
            if len(extensions) > 5:
                ext_text += f" ... (+{len(extensions) - 5} more)"
            
            self.category_listbox.insert(tk.END, f"{category}: {ext_text}")


class SettingsDialog:
    """Settings dialog"""
    
    def __init__(self, parent, config: dict, persistence: PersistenceManager):
        self.config = config
        self.persistence = persistence
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Settings")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup dialog UI"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Info
        ttk.Label(
            main_frame, 
            text="Application Settings",
            font=("", 12, "bold")
        ).pack(pady=(0, 10))
        
        # Config location
        info_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        config_path = str(self.persistence.config_dir)
        ttk.Label(info_frame, text=f"Config location: {config_path}").pack(anchor=tk.W)
        
        ttk.Button(
            info_frame, 
            text="Open Config Folder",
            command=lambda: os.startfile(config_path)
        ).pack(anchor=tk.W, pady=(5, 0))
        
        # Log management
        log_frame = ttk.LabelFrame(main_frame, text="Session Logs", padding="10")
        log_frame.pack(fill=tk.X, pady=(0, 10))
        
        log_count = len(self.persistence.get_log_files(limit=100))
        ttk.Label(log_frame, text=f"Session logs: {log_count} files").pack(anchor=tk.W)
        
        ttk.Button(
            log_frame,
            text="Clean Up Old Logs (>30 days)",
            command=self._cleanup_logs
        ).pack(anchor=tk.W, pady=(5, 0))
        
        # Close button
        ttk.Button(main_frame, text="Close", command=self.dialog.destroy).pack(pady=(10, 0))
    
    def _cleanup_logs(self):
        """Clean up old log files"""
        deleted = self.persistence.cleanup_old_logs(keep_days=30)
        messagebox.showinfo("Cleanup Complete", f"Deleted {deleted} old log files")


def main():
    """Main entry point"""
    root = tk.Tk()
    
    # Try to set a nice theme
    try:
        style = ttk.Style()
        available_themes = style.theme_names()
        
        # Prefer these themes in order
        preferred = ['vista', 'clam', 'alt', 'default']
        for theme in preferred:
            if theme in available_themes:
                style.theme_use(theme)
                break
    except:
        pass
    
    app = FileOrganizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
