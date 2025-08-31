# Universal Local Server Management System

A comprehensive Python desktop application built with PySide6 for managing and running multiple local web applications from a single interface.

## Features

- **Centralized Management**: Add, edit, and manage all your local web applications in one place
- **Smart Port Management**: Automatically checks and clears ports before starting applications
- **Integrated Console**: View real-time logs and command outputs without external terminal windows
- **Persistent Storage**: Save and load application configurations using JSON storage
- **Status Tracking**: Monitor the running status of all your applications
- **User-Friendly Interface**: Clean, modern GUI with intuitive controls

## Project Structure

```
universal-local-server-management-system/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # Project documentation
├── data/                  # Data storage directory
│   ├── webapps.json      # Web app configurations
│   └── config.json       # Application settings
└── src/                   # Source code
    ├── models/            # Data models
    │   ├── __init__.py
    │   └── webapp.py      # WebApp class and AppStatus enum
    ├── ui/                # User interface components
    │   ├── __init__.py
    │   ├── main_window.py         # Main application window
    │   ├── console_widget.py      # Integrated console widget
    │   └── add_webapp_dialog.py   # Add/Edit web app dialog
    ├── core/              # Core functionality
    │   ├── __init__.py
    │   └── app_runner.py  # Web app execution management
    └── utils/             # Utility modules
        ├── __init__.py
        ├── port_manager.py    # Port checking and management
        └── data_manager.py    # Data persistence
```

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/dananjayahbi/universal-local-server-management-system.git
   cd universal-local-server-management-system
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   python main.py
   ```

## Usage

### Adding a New Web Application

1. Click the **"Add New App"** button in the main window
2. Fill in the required information:
   - **Application Name**: Display name for your app
   - **Description**: Brief description of the application
   - **Root Directory**: Path to your application's root folder
   - **Run Command**: Command to start your application (e.g., `npm start`, `python app.py`)
   - **Assigned Port**: Port number your application will use
3. Click **"Add Application"** to save

### Managing Applications

- **Start**: Click the green "Run" button to start an application
- **Stop**: Click the red "Stop" button to stop a running application
- **Edit**: Click the yellow "Edit" button to modify application settings
- **Delete**: Click the gray "Del" button to remove an application

### Using the Integrated Console

The integrated console at the bottom of the window displays:
- Application startup and shutdown messages
- Real-time output from running applications
- Error messages and system notifications
- Port management operations

## Features in Detail

### Smart Port Management

The application automatically handles port conflicts:
- Checks if the assigned port is available before starting an app
- Uses `netstat -ano | findstr :[port]` to identify processes using ports
- Automatically kills conflicting processes using `taskkill /PID <PID> /F`
- Provides detailed feedback in the integrated console

### Data Persistence

- Application configurations are automatically saved to `data/webapps.json`
- Settings and preferences stored in `data/config.json`
- Auto-save functionality runs every 30 seconds
- Manual save on application exit

### Status Tracking

Applications can have the following statuses:
- **Stopped**: Application is not running
- **Starting**: Application is in the process of starting
- **Running**: Application is active and running
- **Error**: Application encountered an error

## Example Use Cases

1. **React Development Server**
   - Name: "My React App"
   - Root Directory: `C:\Projects\my-react-app`
   - Run Command: `npm start`
   - Port: 3000

2. **Python Flask Application**
   - Name: "Finance Manager API"
   - Root Directory: `C:\Projects\finance-api`
   - Run Command: `python app.py`
   - Port: 5000

3. **Node.js Express Server**
   - Name: "Todo Backend"
   - Root Directory: `C:\Projects\todo-backend`
   - Run Command: `node server.js`
   - Port: 8080

## Requirements

- Python 3.8 or higher
- PySide6 6.6.0 or higher
- Windows OS (tested on Windows 10/11)

## File Size Limitation

Each source file is kept under 300 lines of code to maintain readability and modularity, following the specified requirements.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues, questions, or feature requests, please create an issue in the GitHub repository.

---

**Author**: VibeCoderApps  
**Version**: 1.0.0