"""
Simple Web-Based GUI for File Organizer
No tkinter required - just runs in your browser!
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.parse
from pathlib import Path
from organizer.worker import WorkerThread
from organizer.mapping import FileTypeMapping
from organizer.persistence import PersistenceManager
import queue
import threading

class FileOrganizerWebHandler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        """Handle GET requests"""
        if self.path == '/' or self.path == '/index.html':
            self.send_html()
        elif self.path == '/status':
            self.send_status()
        else:
            self.send_error(404)
    
    def do_POST(self):
        """Handle POST requests"""
        if self.path == '/organize':
            self.handle_organize()
        else:
            self.send_error(404)
    
    def send_html(self):
        """Send the HTML interface"""
        html = """
<!DOCTYPE html>
<html>
<head>
    <title>File Organizer</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            font-size: 32px;
            margin-bottom: 10px;
        }
        .content {
            padding: 30px;
        }
        .form-group {
            margin-bottom: 25px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #333;
        }
        input[type="text"], select {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 14px;
            transition: border-color 0.3s;
        }
        input[type="text"]:focus, select:focus {
            outline: none;
            border-color: #667eea;
        }
        .checkbox-group {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        input[type="checkbox"] {
            width: 20px;
            height: 20px;
            cursor: pointer;
        }
        .btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            width: 100%;
            transition: transform 0.2s;
        }
        .btn:hover {
            transform: translateY(-2px);
        }
        .btn:active {
            transform: translateY(0);
        }
        .btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        .log-box {
            background: #f5f5f5;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            padding: 15px;
            height: 300px;
            overflow-y: auto;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 13px;
            margin-top: 20px;
        }
        .log-entry {
            padding: 5px 0;
            border-bottom: 1px solid #e0e0e0;
        }
        .log-entry:last-child {
            border-bottom: none;
        }
        .log-success { color: #2ecc71; }
        .log-error { color: #e74c3c; }
        .log-info { color: #3498db; }
        .log-warning { color: #f39c12; }
        .progress-bar {
            width: 100%;
            height: 30px;
            background: #e0e0e0;
            border-radius: 15px;
            overflow: hidden;
            margin-top: 20px;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            width: 0%;
            transition: width 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1> File Organizer</h1>
            <p>Organize your files with ease</p>
        </div>
        <div class="content">
            <form id="organizeForm">
                <div class="form-group">
                    <label for="sourceDir">Source Directory:</label>
                    <input type="text" id="sourceDir" name="sourceDir" 
                           placeholder="C:\\Users\\YourName\\Downloads" required>
                </div>
                
                <div class="form-group">
                    <label for="destDir">Destination Directory:</label>
                    <input type="text" id="destDir" name="destDir" 
                           placeholder="Leave empty to organize in place">
                </div>
                
                <div class="form-group">
                    <div class="checkbox-group">
                        <input type="checkbox" id="recursive" name="recursive">
                        <label for="recursive" style="margin: 0;">Include subdirectories</label>
                    </div>
                </div>
                
                <div class="form-group">
                    <div class="checkbox-group">
                        <input type="checkbox" id="dryRun" name="dryRun" checked>
                        <label for="dryRun" style="margin: 0;">Dry run (preview only)</label>
                    </div>
                </div>
                
                <div class="form-group">
                    <label for="operation">Operation:</label>
                    <select id="operation" name="operation">
                        <option value="move">Move files</option>
                        <option value="copy">Copy files</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label for="collision">If file exists:</label>
                    <select id="collision" name="collision">
                        <option value="rename">Rename (add number)</option>
                        <option value="skip">Skip</option>
                        <option value="overwrite">Overwrite</option>
                    </select>
                </div>
                
                <button type="submit" class="btn" id="organizeBtn">
                    Start Organizing
                </button>
            </form>
            
            <div class="progress-bar" style="display: none;" id="progressBar">
                <div class="progress-fill" id="progressFill">0%</div>
            </div>
            
            <div class="log-box" id="logBox" style="display: none;">
                <div id="logContent"></div>
            </div>
        </div>
    </div>
    
    <script>
        const form = document.getElementById('organizeForm');
        const logBox = document.getElementById('logBox');
        const logContent = document.getElementById('logContent');
        const progressBar = document.getElementById('progressBar');
        const progressFill = document.getElementById('progressFill');
        const organizeBtn = document.getElementById('organizeBtn');
        
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const formData = new FormData(form);
            const data = {
                sourceDir: formData.get('sourceDir'),
                destDir: formData.get('destDir') || formData.get('sourceDir'),
                recursive: formData.get('recursive') === 'on',
                dryRun: formData.get('dryRun') === 'on',
                operation: formData.get('operation'),
                collision: formData.get('collision')
            };
            
            // Show log and progress
            logBox.style.display = 'block';
            progressBar.style.display = 'block';
            logContent.innerHTML = '';
            progressFill.style.width = '0%';
            progressFill.textContent = '0%';
            organizeBtn.disabled = true;
            
            addLog('Starting organization...', 'info');
            
            try {
                const response = await fetch('/organize', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (result.success) {
                    addLog(`✅ ${result.message}`, 'success');
                    if (result.files) {
                        result.files.forEach(file => {
                            addLog(`  ✓ ${file.name} → ${file.category}/`, 'info');
                        });
                    }
                    progressFill.style.width = '100%';
                    progressFill.textContent = '100%';
                } else {
                    addLog(`❌ Error: ${result.message}`, 'error');
                }
            } catch (error) {
                addLog(`❌ Error: ${error.message}`, 'error');
            } finally {
                organizeBtn.disabled = false;
            }
        });
        
        function addLog(message, type) {
            const entry = document.createElement('div');
            entry.className = `log-entry log-${type}`;
            entry.textContent = message;
            logContent.appendChild(entry);
            logBox.scrollTop = logBox.scrollHeight;
        }
    </script>
</body>
</html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def handle_organize(self):
        """Handle file organization request"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode())
        
        try:
            # Load mapping
            mapping = FileTypeMapping()
            mapping.load_from_file('resources/presets/default.json')
            
            # Create worker
            msg_queue = queue.Queue()
            worker = WorkerThread(
                source_dir=data['sourceDir'],
                dest_dir=data['destDir'],
                mapping=mapping,
                message_queue=msg_queue,
                dry_run=data['dryRun'],
                recursive=data['recursive'],
                operation_mode=data['operation'],
                collision_policy=data['collision']
            )
            
            # Run worker
            worker.start()
            worker.join()
            
            # Collect results
            files_organized = []
            total_files = 0
            successful = 0
            
            while not msg_queue.empty():
                msg = msg_queue.get()
                msg_type = msg.get('type')
                msg_data = msg.get('data', {})
                
                if msg_type == 'scan_complete':
                    total_files = msg_data.get('total', 0)
                elif msg_type in ('file_processed', 'dry_run'):
                    successful += 1
                    files_organized.append({
                        'name': Path(msg_data.get('src', '')).name,
                        'category': msg_data.get('category', '')
                    })
            
            response = {
                'success': True,
                'message': f'Organized {successful} files',
                'files': files_organized[:20]  # Limit to first 20 for display
            }
            
        except Exception as e:
            response = {
                'success': False,
                'message': str(e)
            }
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    
    def send_status(self):
        """Send status"""
        response = {'status': 'ready'}
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        pass


def main():
    """Start the web server"""
    port = 8080
    server = HTTPServer(('localhost', port), FileOrganizerWebHandler)
    
    print("="*60)
    print("🌐 File Organizer Web Interface")
    print("="*60)
    print(f"\n✅ Server running at: http://localhost:{port}")
    print("\n📋 Instructions:")
    print("   1. Open your web browser")
    print(f"   2. Go to: http://localhost:{port}")
    print("   3. Fill in the form and organize your files!")
    print("\n⚠️  Press Ctrl+C to stop the server")
    print("="*60)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped. Goodbye!")
        server.shutdown()


if __name__ == "__main__":
    main()
