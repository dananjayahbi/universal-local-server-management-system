"""
Integrated Console Widget
Provides a console interface for displaying logs and command outputs.
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTextEdit, 
                               QHBoxLayout, QPushButton, QLabel)
from PySide6.QtCore import Qt, Signal, QDateTime
from PySide6.QtGui import QFont, QTextCursor
from typing import Optional
import logging


class ConsoleWidget(QWidget):
    """
    Integrated console widget for displaying application logs and outputs.
    """
    
    # Signal emitted when clear button is clicked
    cleared = Signal()
    
    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize the console widget.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.setup_ui()
        self.setup_logging()
        
    def setup_ui(self):
        """Set up the user interface."""
        layout = QVBoxLayout(self)
        
        # Header with title and controls
        header_layout = QHBoxLayout()
        
        title_label = QLabel("Integrated Console")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # Clear button
        clear_button = QPushButton("Clear")
        clear_button.setMaximumWidth(80)
        clear_button.clicked.connect(self.clear_console)
        header_layout.addWidget(clear_button)
        
        layout.addLayout(header_layout)
        
        # Console text area
        self.console_text = QTextEdit()
        self.console_text.setReadOnly(True)
        
        # Set monospace font for better readability
        font = QFont("Consolas", 9)
        if not font.exactMatch():
            font = QFont("Courier New", 9)
        self.console_text.setFont(font)
        
        # Set dark theme styling
        self.console_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3e3e3e;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        
        layout.addWidget(self.console_text)
        
        # Initial welcome message
        self.append_message("Universal Local Server Manager Console", "INFO")
        self.append_message("Ready to manage your web applications.", "INFO")
        
    def setup_logging(self):
        """Set up logging to capture application logs."""
        # Create a custom log handler
        self.log_handler = ConsoleLogHandler(self)
        self.log_handler.setLevel(logging.INFO)
        
        # Set formatter
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        self.log_handler.setFormatter(formatter)
        
        # Add handler to root logger
        logger = logging.getLogger()
        logger.addHandler(self.log_handler)
        logger.setLevel(logging.INFO)
    
    def append_message(self, message: str, level: str = "INFO"):
        """
        Append a message to the console.
        
        Args:
            message: Message to append
            level: Log level (INFO, WARNING, ERROR, SUCCESS)
        """
        timestamp = QDateTime.currentDateTime().toString("hh:mm:ss")
        
        # Color coding based on level
        color_map = {
            "INFO": "#ffffff",
            "WARNING": "#ffaa00",
            "ERROR": "#ff5555",
            "SUCCESS": "#55ff55",
            "COMMAND": "#55aaff"
        }
        
        color = color_map.get(level.upper(), "#ffffff")
        
        # Format the message
        formatted_message = f'<span style="color: #888888;">[{timestamp}]</span> '
        formatted_message += f'<span style="color: {color}; font-weight: bold;">[{level}]</span> '
        formatted_message += f'<span style="color: {color};">{message}</span>'
        
        # Append to console
        self.console_text.append(formatted_message)
        
        # Auto-scroll to bottom
        cursor = self.console_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.console_text.setTextCursor(cursor)
    
    def append_command(self, command: str):
        """
        Append a command to the console with special formatting.
        
        Args:
            command: Command being executed
        """
        self.append_message(f"$ {command}", "COMMAND")
    
    def append_output(self, output: str):
        """
        Append command output to the console.
        
        Args:
            output: Output text
        """
        if output.strip():
            # Split multi-line output
            lines = output.strip().split('\n')
            for line in lines:
                if line.strip():
                    self.console_text.append(f'<span style="color: #cccccc;">{line}</span>')
    
    def append_error(self, error: str):
        """
        Append an error message to the console.
        
        Args:
            error: Error message
        """
        self.append_message(error, "ERROR")
    
    def append_success(self, message: str):
        """
        Append a success message to the console.
        
        Args:
            message: Success message
        """
        self.append_message(message, "SUCCESS")
    
    def clear_console(self):
        """Clear the console."""
        self.console_text.clear()
        self.append_message("Console cleared.", "INFO")
        self.cleared.emit()


class ConsoleLogHandler(logging.Handler):
    """Custom logging handler that redirects logs to the console widget."""
    
    def __init__(self, console_widget: ConsoleWidget):
        """
        Initialize the log handler.
        
        Args:
            console_widget: Console widget to send logs to
        """
        super().__init__()
        self.console_widget = console_widget
    
    def emit(self, record: logging.LogRecord):
        """
        Emit a log record to the console widget.
        
        Args:
            record: Log record to emit
        """
        try:
            message = self.format(record)
            level = record.levelname
            
            # Remove timestamp from message since console adds its own
            if " - " in message:
                parts = message.split(" - ", 2)
                if len(parts) >= 3:
                    message = parts[2]
            
            self.console_widget.append_message(message, level)
        except Exception:
            # Avoid infinite recursion if logging fails
            pass
