"""
Main Window
Main application window with web app management interface.
"""

from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QHeaderView, QSplitter, QMessageBox, QLabel,
                               QFrame, QApplication, QMenu, QStatusBar)
from PySide6.QtCore import Qt, QTimer, Signal, QUrl
from PySide6.QtGui import QFont, QIcon, QAction, QPixmap, QDesktopServices
from pathlib import Path
from typing import List, Optional
import logging
import webbrowser

from models.webapp import WebApp, AppStatus
from ui.console_widget import ConsoleWidget
from ui.add_webapp_dialog import AddWebAppDialog
from core.app_runner import WebAppRunner
from utils.data_manager import DataManager
from utils.status_checker import StatusChecker

logger = logging.getLogger(__name__)


class WebAppTableWidget(QTableWidget):
    """Custom table widget for displaying web applications."""
    
    # Signal emitted when an app action is requested
    app_action_requested = Signal(str, str)  # (app_id, action)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_table()
        
    def setup_table(self):
        """Set up the table structure and appearance."""
        # Set columns
        headers = ["Name", "Description", "Port", "Status", "Actions"]
        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        
        # Configure table appearance
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectRows)
        self.setSelectionMode(QTableWidget.SingleSelection)
        self.verticalHeader().setVisible(False)
        
        # Set column widths
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Name
        header.setSectionResizeMode(1, QHeaderView.Stretch)          # Description
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents) # Port
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents) # Status
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents) # Actions
        
        # Set minimum row height
        self.verticalHeader().setDefaultSectionSize(40)


class MainWindow(QMainWindow):
    """
    Main application window.
    """
    
    def __init__(self):
        """Initialize the main window."""
        super().__init__()
        
        # Initialize components
        self.webapps: List[WebApp] = []
        self.data_manager = DataManager(Path(__file__).parent.parent.parent / "data")
        self.app_runner = WebAppRunner()
        self.status_checker = StatusChecker()
        
        # Set up UI
        self.setup_ui()
        self.setup_connections()
        self.setup_status_bar()
        
        # Load saved web apps
        self.load_webapps()
        
        # Set up auto-save timer
        self.auto_save_timer = QTimer()
        self.auto_save_timer.timeout.connect(self.auto_save)
        self.auto_save_timer.start(30000)  # Auto-save every 30 seconds
        
        # Start status monitoring
        self.status_checker.set_webapps(self.webapps)
        self.status_checker.start_monitoring(5000)  # Check every 5 seconds (reduced frequency)
        
        logger.info("Main window initialized")
    
    def setup_ui(self):
        """Set up the user interface."""
        # Window properties
        self.setWindowTitle("Universal Local Server Manager")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Header
        header_frame = QFrame()
        header_frame.setFrameStyle(QFrame.StyledPanel)
        header_layout = QHBoxLayout(header_frame)
        
        # Title
        title_label = QLabel("Universal Local Server Manager")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # Add app button
        self.add_app_button = QPushButton("Add New App")
        self.add_app_button.setMinimumHeight(35)
        self.add_app_button.setStyleSheet("""
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QPushButton:pressed {
                background-color: #004578;
            }
        """)
        header_layout.addWidget(self.add_app_button)
        
        main_layout.addWidget(header_frame)
        
        # Splitter for main content
        splitter = QSplitter(Qt.Vertical)
        
        # Web apps table
        table_frame = QFrame()
        table_frame.setFrameStyle(QFrame.StyledPanel)
        table_layout = QVBoxLayout(table_frame)
        
        # Table header
        table_header_layout = QHBoxLayout()
        apps_label = QLabel("Web Applications")
        apps_font = QFont()
        apps_font.setPointSize(12)
        apps_font.setBold(True)
        apps_label.setFont(apps_font)
        table_header_layout.addWidget(apps_label)
        
        table_header_layout.addStretch()
        
        # Refresh button
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setMaximumWidth(80)
        table_header_layout.addWidget(self.refresh_button)
        
        # Status check button
        self.status_check_button = QPushButton("Check Status")
        self.status_check_button.setMaximumWidth(100)
        self.status_check_button.setToolTip("Force immediate status check for all apps")
        table_header_layout.addWidget(self.status_check_button)
        
        table_layout.addLayout(table_header_layout)
        
        # Table widget
        self.apps_table = WebAppTableWidget()
        table_layout.addWidget(self.apps_table)
        
        splitter.addWidget(table_frame)
        
        # Console widget
        self.console = ConsoleWidget()
        splitter.addWidget(self.console)
        
        # Set splitter proportions (70% table, 30% console)
        splitter.setSizes([560, 240])
        
        main_layout.addWidget(splitter)
        
        # Status will be set up separately
    
    def setup_connections(self):
        """Set up signal connections."""
        # Button connections
        self.add_app_button.clicked.connect(self.add_new_app)
        self.refresh_button.clicked.connect(self.refresh_apps)
        self.status_check_button.clicked.connect(self.force_status_check)
        
        # Table connections
        self.apps_table.app_action_requested.connect(self.handle_app_action)
        
        # App runner connections
        self.app_runner.app_started.connect(self.on_app_started)
        self.app_runner.app_stopped.connect(self.on_app_stopped)
        self.app_runner.app_error.connect(self.on_app_error)
        self.app_runner.output_received.connect(self.on_app_output)
        self.app_runner.status_changed.connect(self.on_status_changed)
        
        # Status checker connections
        self.status_checker.statuses_updated.connect(self.on_statuses_updated)
        self.status_checker.pid_adopted.connect(self.on_pid_adopted)
    
    def setup_status_bar(self):
        """Set up the status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # App count label
        self.app_count_label = QLabel("0 applications")
        self.status_bar.addWidget(self.app_count_label)
        
        self.status_bar.addPermanentWidget(QLabel("Ready"))
    
    def load_webapps(self):
        """Load web applications from storage."""
        try:
            self.webapps = self.data_manager.load_webapps()
            
            # Update status checker with loaded apps
            self.status_checker.set_webapps(self.webapps)
            
            # Force immediate status check
            self.status_checker.force_status_refresh()
            
            self.update_table()
            self.update_status()
            
            self.console.append_success(f"Loaded {len(self.webapps)} web applications")
            
        except Exception as e:
            logger.error(f"Error loading web apps: {e}")
            self.console.append_error(f"Error loading web apps: {e}")
    
    def update_table(self):
        """Update the web applications table."""
        self.apps_table.setRowCount(len(self.webapps))
        
        for row, webapp in enumerate(self.webapps):
            # Name
            name_item = QTableWidgetItem(webapp.name)
            name_item.setData(Qt.UserRole, webapp.app_id)
            self.apps_table.setItem(row, 0, name_item)
            
            # Description
            description = webapp.description[:100] + "..." if len(webapp.description) > 100 else webapp.description
            desc_item = QTableWidgetItem(description)
            desc_item.setToolTip(webapp.description)
            self.apps_table.setItem(row, 1, desc_item)
            
            # Port
            port_item = QTableWidgetItem(str(webapp.assigned_port))
            self.apps_table.setItem(row, 2, port_item)
            
            # Status - Check real status from port
            actual_status = self.status_checker.check_single_webapp(webapp)
            status_color = self.get_status_color(actual_status)
            
            # Create a widget for status to control height
            status_widget = QWidget()
            status_layout = QVBoxLayout(status_widget)
            status_layout.setContentsMargins(4, 4, 4, 4)
            status_layout.setSpacing(0)
            
            status_label = QLabel(actual_status.value.title())
            status_label.setAlignment(Qt.AlignCenter)
            status_label.setMinimumHeight(25)  # Match button height
            status_label.setStyleSheet(f"""
                QLabel {{
                    background-color: {status_color.name()};
                    color: {'black' if actual_status in [AppStatus.STARTING] else 'white'};
                    border-radius: 4px;
                    padding: 4px;
                    font-weight: bold;
                }}
            """)
            
            status_layout.addWidget(status_label)
            self.apps_table.setCellWidget(row, 3, status_widget)
            
            # Actions
            self.create_action_buttons(row, webapp)
    
    def create_action_buttons(self, row: int, webapp: WebApp):
        """Create action buttons for a table row."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        
        # Get current actual status for button display
        current_status = webapp.status
        
        # Run/Stop button - use current status
        if current_status == AppStatus.RUNNING:
            run_button = QPushButton("Stop")
            run_button.setStyleSheet("background-color: #dc3545; color: white;")
            run_button.clicked.connect(lambda: self.stop_app(webapp))
        else:
            run_button = QPushButton("Run")
            run_button.setStyleSheet("background-color: #28a745; color: white;")
            run_button.clicked.connect(lambda: self.start_app(webapp))
        
        run_button.setMinimumHeight(25)
        run_button.setMaximumWidth(60)
        layout.addWidget(run_button)
        
        # Open button
        open_button = QPushButton("Open")
        open_button.setStyleSheet("background-color: #17a2b8; color: white;")
        open_button.setMinimumHeight(25)
        open_button.setMaximumWidth(50)
        open_button.clicked.connect(lambda: self.open_app_in_browser(webapp))
        layout.addWidget(open_button)
        
        # Edit button
        edit_button = QPushButton("Edit")
        edit_button.setStyleSheet("background-color: #ffc107; color: black;")
        edit_button.setMinimumHeight(25)
        edit_button.setMaximumWidth(50)
        edit_button.clicked.connect(lambda: self.edit_app(webapp))
        layout.addWidget(edit_button)
        
        # Delete button
        delete_button = QPushButton("Del")
        delete_button.setStyleSheet("background-color: #6c757d; color: white;")
        delete_button.setMinimumHeight(25)
        delete_button.setMaximumWidth(40)
        delete_button.clicked.connect(lambda: self.delete_app(webapp))
        layout.addWidget(delete_button)
        
        layout.addStretch()
        self.apps_table.setCellWidget(row, 4, widget)
    
    def get_status_color(self, status: AppStatus):
        """Get color for status display."""
        from PySide6.QtGui import QColor
        
        color_map = {
            AppStatus.STOPPED: QColor(108, 117, 125),     # Gray
            AppStatus.RUNNING: QColor(40, 167, 69),       # Green
            AppStatus.ERROR: QColor(220, 53, 69),         # Red
            AppStatus.STARTING: QColor(255, 193, 7)       # Yellow
        }
        
        return color_map.get(status, QColor(108, 117, 125))
    
    def add_new_app(self):
        """Open dialog to add a new web app."""
        dialog = AddWebAppDialog(self)
        dialog.webapp_added.connect(self.on_webapp_added)
        dialog.exec()
    
    def edit_app(self, webapp: WebApp):
        """Open dialog to edit a web app."""
        dialog = AddWebAppDialog(self, webapp)
        dialog.webapp_added.connect(self.on_webapp_updated)
        dialog.exec()
    
    def delete_app(self, webapp: WebApp):
        """Delete a web app."""
        reply = QMessageBox.question(
            self,
            "Confirm Deletion",
            f"Are you sure you want to delete '{webapp.name}'?\nThis action cannot be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Stop app if running
            if webapp.status == AppStatus.RUNNING:
                self.stop_app(webapp)
            
            # Remove from list and storage
            self.webapps = [app for app in self.webapps if app.app_id != webapp.app_id]
            self.data_manager.delete_webapp(webapp.app_id)
            
            # Update status checker with new app list
            self.status_checker.set_webapps(self.webapps)
            
            self.update_table()
            self.update_status()
            
            self.console.append_success(f"Deleted web app: {webapp.name}")
            logger.info(f"Deleted web app: {webapp.name}")
    
    def start_app(self, webapp: WebApp):
        """Start a web application."""
        # Disable all action buttons for this app
        self.set_app_buttons_enabled(webapp, False)
        
        try:
            self.console.append_message(f"Starting {webapp.name}...", "INFO")
            success = self.app_runner.start_app(webapp)
            
            if not success:
                self.console.append_error(f"Failed to start {webapp.name}")
                # Re-enable buttons if failed
                self.set_app_buttons_enabled(webapp, True)
            # Note: Buttons will be re-enabled when status changes to RUNNING
            return success
        except Exception as e:
            self.console.append_error(f"Error starting {webapp.name}: {e}")
            # Re-enable buttons if error occurred
            self.set_app_buttons_enabled(webapp, True)
            return False
    
    def stop_app(self, webapp: WebApp):
        """Stop a web application."""
        # Disable all action buttons for this app
        self.set_app_buttons_enabled(webapp, False)
        
        try:
            self.console.append_message(f"Stopping {webapp.name}...", "INFO")
            success = self.app_runner.stop_app(webapp)
            
            if not success:
                self.console.append_error(f"Failed to stop {webapp.name}")
                # Re-enable buttons if failed
                self.set_app_buttons_enabled(webapp, True)
            else:
                self.console.append_message(f"{webapp.name} stopped", "INFO")
            # Note: Buttons will be re-enabled when status changes to STOPPED
            return success
        except Exception as e:
            self.console.append_error(f"Error stopping {webapp.name}: {e}")
            # Re-enable buttons if error occurred
            self.set_app_buttons_enabled(webapp, True)
            return False
    
    def set_app_buttons_enabled(self, webapp: WebApp, enabled: bool):
        """Enable or disable action buttons for a specific app."""
        for row in range(self.apps_table.rowCount()):
            name_item = self.apps_table.item(row, 0)
            if name_item and name_item.text() == webapp.name:
                # Get the widget containing buttons
                widget = self.apps_table.cellWidget(row, 4)
                if widget:
                    # Disable/enable all buttons in the widget
                    for child in widget.findChildren(QPushButton):
                        child.setEnabled(enabled)
                break
    
    def open_app_in_browser(self, webapp: WebApp):
        """Open the web application in the default browser."""
        try:
            url = f"http://localhost:{webapp.assigned_port}"
            
            # Check if app is running
            if webapp.status != AppStatus.RUNNING:
                reply = QMessageBox.question(
                    self,
                    "App Not Running",
                    f"{webapp.name} is not currently running.\n"
                    f"Would you like to start it first?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                
                if reply == QMessageBox.Yes:
                    # Start the app first
                    if self.start_app(webapp):
                        # Wait a moment for the app to start, then open browser
                        QTimer.singleShot(2000, lambda: self._open_browser_url(url, webapp.name))
                return
            
            # App is running, open immediately
            self._open_browser_url(url, webapp.name)
            
        except Exception as e:
            self.console.append_error(f"Error opening {webapp.name} in browser: {e}")
            QMessageBox.warning(
                self,
                "Error",
                f"Failed to open {webapp.name} in browser:\n{str(e)}"
            )
    
    def _open_browser_url(self, url: str, app_name: str):
        """Helper method to open URL in browser."""
        try:
            webbrowser.open(url)
            self.console.append_success(f"Opened {app_name} in browser: {url}")
        except Exception as e:
            self.console.append_error(f"Failed to open browser for {app_name}: {e}")
    
    def refresh_apps(self):
        """Refresh the applications table."""
        # Force status check before refreshing
        self.status_checker.force_status_refresh()
        
        self.load_webapps()
        self.console.append_message("Refreshed applications list", "INFO")
    
    def force_status_check(self):
        """Force immediate status check for all applications."""
        self.console.append_message("Checking status for all applications...", "INFO")
        updated_apps = self.status_checker.check_all_statuses()
        
        if updated_apps:
            self.console.append_success(f"Status updated for {len(updated_apps)} applications")
        else:
            self.console.append_message("All application statuses are up to date", "INFO")
    
    def on_statuses_updated(self, updated_apps: List[WebApp]):
        """Handle status updates from the status checker."""
        if updated_apps:
            # Update the table display
            self.update_table()
            self.update_status()
            
            # Re-enable buttons for apps that have completed status changes
            for webapp in updated_apps:
                # Re-enable buttons when status is stable (RUNNING or STOPPED)
                if webapp.status in [AppStatus.RUNNING, AppStatus.STOPPED, AppStatus.ERROR]:
                    self.set_app_buttons_enabled(webapp, True)
                
                self.console.append_message(
                    f"Status updated for {webapp.name}: {webapp.status.value.title()}", 
                    "INFO"
                )
    
    def on_pid_adopted(self, webapp: WebApp, pid: int):
        """Handle PID adoption - save the data when a PID is adopted."""
        try:
            self.data_manager.save_webapps(self.webapps)
            self.console.append_message(
                f"Adopted PID {pid} for {webapp.name} and saved data", 
                "INFO"
            )
        except Exception as e:
            logger.error(f"Error saving data after PID adoption: {e}")
            self.console.append_message(
                f"Error saving data after PID adoption: {e}", 
                "ERROR"
            )
    
    def on_webapp_added(self, webapp: WebApp):
        """Handle new webapp added."""
        self.webapps.append(webapp)
        self.data_manager.save_webapp(webapp)
        
        # Update status checker with new app list
        self.status_checker.set_webapps(self.webapps)
        
        self.update_table()
        self.update_status()
        
        self.console.append_success(f"Added new web app: {webapp.name}")
    
    def on_webapp_updated(self, webapp: WebApp):
        """Handle webapp updated."""
        # Find and update existing webapp
        for i, existing_webapp in enumerate(self.webapps):
            if existing_webapp.app_id == webapp.app_id:
                self.webapps[i] = webapp
                break
        
        self.data_manager.save_webapp(webapp)
        
        # Update status checker with updated app list
        self.status_checker.set_webapps(self.webapps)
        
        self.update_table()
        
        self.console.append_success(f"Updated web app: {webapp.name}")
    
    def on_app_started(self, webapp: WebApp):
        """Handle app started event."""
        # Schedule a delayed status check to allow app to fully start
        QTimer.singleShot(2000, lambda: self._delayed_status_update(webapp))
        
        # Immediate table update
        self.update_table()
        self.update_status()
        self.console.append_success(f"{webapp.name} started successfully on port {webapp.assigned_port}")
    
    def _delayed_status_update(self, webapp: WebApp):
        """Perform a delayed status update after app starts."""
        # Force status check after a delay to ensure app is fully running
        self.status_checker.check_single_webapp(webapp)
        self.update_table()
        self.console.append_message(f"Status verified for {webapp.name}", "INFO")
    
    def on_app_stopped(self, webapp: WebApp):
        """Handle app stopped event."""
        # Force immediate table update
        self.update_table()
        self.update_status()
        self.console.append_message(f"{webapp.name} stopped", "INFO")
    
    def on_app_error(self, webapp: WebApp, error: str):
        """Handle app error event."""
        # Force immediate table update
        self.update_table()
        self.update_status()
        self.console.append_error(f"{webapp.name} error: {error}")
    
    def on_app_output(self, webapp: WebApp, output: str):
        """Handle app output event."""
        self.console.append_output(f"[{webapp.name}] {output}")
    
    def on_status_changed(self, webapp: WebApp, status: AppStatus):
        """Handle app status change."""
        # Force immediate table update
        self.update_table()
        self.update_status()
    
    def update_status(self):
        """Update status bar information."""
        count = len(self.webapps)
        running_count = sum(1 for app in self.webapps if app.status == AppStatus.RUNNING)
        
        self.app_count_label.setText(f"{count} applications ({running_count} running)")
    
    def auto_save(self):
        """Auto-save web apps."""
        try:
            self.data_manager.save_webapps(self.webapps)
        except Exception as e:
            logger.error(f"Auto-save failed: {e}")
    
    def handle_app_action(self, app_id: str, action: str):
        """Handle app action from table."""
        webapp = next((app for app in self.webapps if app.app_id == app_id), None)
        if not webapp:
            return
        
        if action == "start":
            self.start_app(webapp)
        elif action == "stop":
            self.stop_app(webapp)
        elif action == "edit":
            self.edit_app(webapp)
        elif action == "delete":
            self.delete_app(webapp)
    
    def closeEvent(self, event):
        """Handle window close event."""
        # Show confirmation dialog
        running_apps = [app for app in self.webapps if app.status == AppStatus.RUNNING]
        
        if running_apps:
            app_names = ", ".join([app.name for app in running_apps])
            reply = QMessageBox.question(
                self,
                "Confirm Exit",
                f"The following applications are currently running:\n{app_names}\n\n"
                f"Closing the manager will stop all running applications.\n"
                f"Are you sure you want to exit?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
        else:
            reply = QMessageBox.question(
                self,
                "Confirm Exit",
                "Are you sure you want to exit the Universal Local Server Manager?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
        
        if reply != QMessageBox.Yes:
            event.ignore()
            return
        
        self.console.append_message("Application shutting down...", "INFO")
        
        # Stop status monitoring
        self.status_checker.stop_monitoring()
        
        # Stop all running apps and clear their ports
        self._cleanup_all_apps()
        
        # Save data
        self.data_manager.save_webapps(self.webapps)
        
        self.console.append_message("Cleanup completed. Goodbye!", "SUCCESS")
        
        event.accept()
    
    def _cleanup_all_apps(self):
        """Stop all running applications and clear their ports."""
        running_apps = [app for app in self.webapps if app.status == AppStatus.RUNNING]
        
        if not running_apps:
            return
        
        self.console.append_message(f"Stopping {len(running_apps)} running applications...", "INFO")
        
        # Stop all apps through the runner
        self.app_runner.stop_all_apps()
        
        # Additional port clearing to ensure ports are freed
        for webapp in running_apps:
            try:
                if not self.app_runner.port_manager.is_port_available(webapp.assigned_port):
                    self.console.append_message(f"Clearing port {webapp.assigned_port} for {webapp.name}...", "INFO")
                    success, message = self.app_runner.port_manager.clear_port(webapp.assigned_port)
                    
                    if success:
                        self.console.append_success(f"Port {webapp.assigned_port} cleared successfully")
                    else:
                        self.console.append_error(f"Failed to clear port {webapp.assigned_port}: {message}")
                
                # Update status
                webapp.status = AppStatus.STOPPED
                webapp.process_id = None
                
            except Exception as e:
                self.console.append_error(f"Error during cleanup for {webapp.name}: {e}")
        
        self.console.append_success("All applications stopped and ports cleared")
