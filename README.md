# Web Application Manager - Modular Version

A GUI application for managing and running multiple web applications locally with enhanced port detection and process management capabilities.

## File Structure

The application has been modularized into separate files for better maintainability:

### Core Files

- **`main.py`** (~440 lines) - Main application and GUI layout
- **`port_manager.py`** (~140 lines) - Port detection, validation, and cleanup
- **`process_manager.py`** (~180 lines) - Process lifecycle management
- **`data_manager.py`** (~250 lines) - Data persistence and validation
- **`console_logger.py`** (~130 lines) - Console output handling
- **`gui_components.py`** (~220 lines) - Reusable GUI widgets

### Features

#### Enhanced Port Management
- Automatic port detection from commands using regex patterns
- Comprehensive port cleanup before starting applications
- Multi-port management for complex applications
- Port conflict detection and resolution

#### Process Management
- Robust process starting and stopping
- Real-time output monitoring
- Graceful termination with fallback to force kill
- Background process management

#### Data Management
- JSON-based persistence for applications and logs
- Input validation and duplicate checking
- Automatic data backup and recovery
- Export/import capabilities

#### User Interface
- Professional GUI with resizable panels
- Real-time console output with color coding
- Context menus and keyboard shortcuts
- Status bar with process counts
- Tooltips for better usability

## Usage

### Running the Application

```bash
cd web-app-manager
python main.py
```

### Adding Applications

1. Click "➕ Add App" or use the context menu
2. Fill in the form:
   - **Name**: Unique identifier for your app
   - **Directory**: Path to your application folder
   - **Command**: Command to start your app (e.g., `npm start`, `python app.py`)
   - **Port**: Port number where your app will run

### Managing Applications

- **Run**: Start the selected application
- **Stop**: Stop the running application
- **Edit**: Modify application settings
- **Delete**: Remove application from manager
- **Browser**: Open application in web browser
- **Open Dir**: Open application directory in file explorer

### Console Features

- Real-time output from running applications
- Color-coded messages (info, success, warning, error)
- Clear console and save logs functionality
- Automatic scrolling and line limiting

## Technical Details

### Port Detection Patterns

The port manager recognizes these command patterns:
- `-p 3000` or `--port 3000`
- `-p3000` or `--port=3000`
- `:3000` (common in URLs)
- `PORT=3000` or `port=3000`

### Process Management

- Uses `subprocess.Popen` for cross-platform compatibility
- Implements graceful shutdown with timeout fallback
- Monitors process output in separate threads
- Tracks process status and uptime

### Data Storage

- `apps.json`: Application configurations
- `logs.json`: Action history (limited to 100 entries)
- Automatic backup creation on startup

## Dependencies

- Python 3.7+
- tkinter (usually included with Python)
- psutil (for process management)

Install dependencies:
```bash
pip install psutil
```

## Debugging

The modular structure makes debugging easier:

1. **Port issues**: Check `port_manager.py` methods
2. **Process problems**: Examine `process_manager.py` output monitoring
3. **Data corruption**: Validate in `data_manager.py`
4. **GUI issues**: Isolate to specific components in `gui_components.py`
5. **Console problems**: Debug `console_logger.py` threading

## Previous Version

The original single-file version is backed up as `main_backup.py` for reference.

## Key Improvements in Modular Version

1. **Better separation of concerns**: Each module has a specific responsibility
2. **Easier testing**: Individual modules can be tested independently
3. **Enhanced debugging**: Issues can be isolated to specific modules
4. **Code reusability**: Components can be reused in other projects
5. **Maintainability**: Smaller files are easier to understand and modify
6. **Enhanced port detection**: More robust port parsing and management
7. **Improved error handling**: Better error isolation and reporting
