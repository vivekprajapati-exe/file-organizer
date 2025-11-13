# 📁 File Organizer# File Organizer



A powerful Python application to automatically organize files into categories based on their file extensions. Clean, efficient, and easy to use!A desktop application to automatically organize files in a folder by type (images, documents, videos, etc.).



## ✨ Features## Project Status

🚧 **In Development** - Step-by-step implementation in progress

- 🎯 **Automatic Categorization** - Organizes files into 8 predefined categories

- 🖥️ **Multiple Interfaces** - Desktop GUI, CLI, and Web-based interface## Requirements

- 🔒 **Safe Operations** - Dry run mode, smart collision handling- Python 3.8+

- ⚡ **Background Processing** - Non-blocking operations with real-time progress- tkinter (included with Python)

- 🎨 **Customizable** - Save and load custom file type mappings

- 📝 **Operation History** - Track all file operations## Current Features

- 🔄 **Flexible Options** - Move or copy, recursive scanning, organize in-place- [x] Project structure setup

- [x] File type mapping system (8 categories, 50+ extensions)

## 🚀 Quick Start- [x] File operation utilities (move, copy, scan, collision handling)

- [x] Configuration persistence (settings, presets, session logs, undo history)

### Requirements- [x] Worker thread for background operations (pause/resume/cancel)

- Python 3.8 or higher- [x] Progress tracking with queue-based messaging

- No external dependencies (uses only Python standard library)- [x] **GUI interface** (tkinter-based with live progress, logs, controls)

- tkinter (for GUI - usually included with Python)- [x] **CLI interface** (alternative for systems without tkinter)

- [ ] Undo functionality (history tracking ready)

### Installation

```bash## Installation

# No installation needed! Just clone and run

cd file-organizer### Requirements

```- Python 3.8+

- tkinter (included with most Python installations)

## 💻 Usage

### Quick Start

### 1️⃣ Desktop GUI (Recommended)

```bash```bash

python app.py# Navigate to project directory

```cd file-organizer

**Features:**

- Modern, intuitive interface# Run GUI version (requires tkinter)

- Folder selection dialogspython app.py

- Real-time progress bar

- Color-coded log console# OR run CLI version (works without tkinter)

- Pause/Resume/Cancel controlspython app_cli.py



### 2️⃣ Command Line Interface# Run tests

```bashpython tests/test_mapping.py

python app_cli.pypython tests/test_utils.py

```python tests/test_persistence.py

**Features:**python tests/test_worker.py

- Interactive step-by-step prompts

- Perfect for automation and scripts# Run demos

- Clean terminal outputpython demo.py

python demo_worker.py

### 3️⃣ Web Interface```

```bash

python app_web.py### If tkinter is not available

```

Then open your browser to: `http://localhost:8080`**Windows:** Reinstall Python with tkinter enabled (check "tcl/tk and IDLE" in installer)



**Features:****Linux:**

- Beautiful modern design```bash

- Works on any device with a browsersudo apt-get install python3-tk  # Ubuntu/Debian

- No tkinter requiredsudo yum install python3-tkinter  # CentOS/RHEL

```

## 📂 File Categories

**macOS:** tkinter should be included with Python from python.org

| Category | Extensions |

|----------|-----------|**Alternative:** Use the CLI version (`app_cli.py`) which works without tkinter

| **Images** | .jpg, .jpeg, .png, .gif, .bmp, .webp, .svg, .ico |

| **Videos** | .mp4, .mkv, .mov, .avi, .flv, .wmv, .webm |## Project Structure

| **Documents** | .pdf, .doc, .docx, .ppt, .xlsx, .txt, .csv |```

| **Audio** | .mp3, .wav, .aac, .flac, .ogg, .m4a |file-organizer/

| **Archives** | .zip, .rar, .7z, .tar, .gz |├── app.py                  # Main GUI application (coming soon)

| **Code** | .py, .js, .java, .c, .cpp, .html, .css, .json |├── organizer/

| **Installers** | .exe, .msi, .dmg, .deb, .rpm, .apk |│   ├── __init__.py

| **Others** | Any file that doesn't match above |│   ├── mapping.py          # File type mappings

│   ├── persistence.py      # Config save/load

## 🏗️ Project Structure│   ├── worker.py           # Background file operations

│   └── utils.py            # Helper functions

```├── resources/

file-organizer/│   └── presets/

├── organizer/              # Core modules│       └── default.json    # Default file type mappings

│   ├── mapping.py          # File type categorization└── tests/                  # Unit tests

│   ├── utils.py            # File operations```

│   ├── persistence.py      # Configuration management

│   └── worker.py           # Background processing## License

├── resources/MIT

│   └── presets/

│       └── default.json    # Default file mappings## Development Log

├── app.py                  # Desktop GUI- **Step 1**: Project structure and file type mapping system ✓

├── app_cli.py              # Command-line interface- **Step 2**: File operation utilities (scan, move, copy, collision handling) ✓

├── app_web.py              # Web interface- **Step 3**: Configuration persistence (save/load settings, presets, logs, undo) ✓

└── README.md- **Step 4**: Worker thread module (background ops, pause/resume/cancel, progress tracking) ✓

```- **Step 5**: User interfaces (GUI with tkinter + CLI fallback) ✓ (current)


## 🛡️ Safety Features

- ✅ **Dry Run Mode** - Preview before making changes
- ✅ **Collision Handling** - Rename, skip, or overwrite duplicates
- ✅ **Safe Directory Check** - Prevents organizing system folders
- ✅ **Operation History** - Track all file movements
- ✅ **Cancel Anytime** - Stop operations with one click

## 📋 Example Usage

### Organize Your Downloads Folder
1. Run `python app.py`
2. Click "Browse" and select your Downloads folder
3. Check "Dry Run" to preview
4. Click "Start Organizing"
5. Review the preview, then uncheck "Dry Run" and run again

### Organize Custom Directory
```bash
python app_cli.py
```
- Enter: `C:\Users\YourName\Desktop\Messy Folder`
- Choose: Organize in place
- Select: Dry run to preview
- Confirm and organize!

## 🎨 Customization

You can customize file categories:
1. Edit `resources/presets/default.json`
2. Add new extensions to existing categories
3. Create new categories with custom extensions

Example:
```json
{
  "categories": {
    "Images": [".jpg", ".png", ".gif"],
    "MyCustomCategory": [".xyz", ".abc"]
  }
}
```

## ⚙️ Configuration

Settings are stored in `~/.fileorganizer/`:
- `config.json` - User preferences
- `presets/` - Custom file type mappings
- `logs/` - Operation logs
- `history/` - Operation history

## 🐛 Troubleshooting

**GUI won't start?**
```bash
python -m tkinter
```
If this fails, reinstall Python with "tcl/tk and IDLE" option, or use the Web or CLI interface.

**No files being organized?**
- Make sure you're not in Dry Run mode (unless previewing)
- Check that your directory contains supported file types
- Verify you have write permissions

## 📊 Project Statistics

- **4 Core Modules** - Clean, modular architecture
- **8 File Categories** - Covers 50+ file extensions
- **3 User Interfaces** - Choose your preferred way to work
- **0 External Dependencies** - Just Python standard library!

## 👨‍💻 Author

Created as a comprehensive file management solution for organizing messy directories.

## 📄 License

Free to use and modify for personal and educational purposes.

---

**Made with ❤️ and Python**
