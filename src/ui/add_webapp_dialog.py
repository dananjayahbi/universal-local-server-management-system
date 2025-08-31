"""
Add Web App Dialog
Dialog for adding or editing web applications.
"""

from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
                               QLineEdit, QTextEdit, QPushButton, QLabel,
                               QFileDialog, QSpinBox, QMessageBox, QGroupBox)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from pathlib import Path
from typing import Optional
from models.webapp import WebApp
import logging

logger = logging.getLogger(__name__)


class AddWebAppDialog(QDialog):
    """
    Dialog for adding or editing web applications.
    """
    
    # Signal emitted when a web app is added/edited
    webapp_added = Signal(WebApp)
    
    def __init__(self, parent=None, webapp: Optional[WebApp] = None):
        """
        Initialize the dialog.
        
        Args:
            parent: Parent widget
            webapp: WebApp to edit (None for new app)
        """
        super().__init__(parent)
        self.webapp = webapp
        self.is_editing = webapp is not None
        
        self.setup_ui()
        self.setup_connections()
        
        if self.is_editing:
            self.populate_fields()
        
        # Set focus to name field
        self.name_edit.setFocus()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Window properties
        title = "Edit Web App" if self.is_editing else "Add New Web App"
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(500, 400)
        
        # Main layout
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Form group
        form_group = QGroupBox("Application Details")
        form_layout = QFormLayout(form_group)
        
        # Name field
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("e.g., Todo App, Finance Manager")
        form_layout.addRow("Application Name *:", self.name_edit)
        
        # Description field
        self.description_edit = QTextEdit()
        self.description_edit.setPlaceholderText("Brief description of the application...")
        self.description_edit.setMaximumHeight(80)
        form_layout.addRow("Description:", self.description_edit)
        
        # Root directory field
        directory_layout = QHBoxLayout()
        self.directory_edit = QLineEdit()
        self.directory_edit.setPlaceholderText("Path to application root directory")
        
        self.browse_button = QPushButton("Browse")
        self.browse_button.setMaximumWidth(80)
        
        directory_layout.addWidget(self.directory_edit)
        directory_layout.addWidget(self.browse_button)
        
        form_layout.addRow("Root Directory *:", directory_layout)
        
        # Run command field
        self.command_edit = QLineEdit()
        self.command_edit.setPlaceholderText("e.g., npm start, python app.py, dotnet run")
        form_layout.addRow("Run Command *:", self.command_edit)
        
        # Port field
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(3000)
        self.port_spin.setSuffix("  (1-65535)")
        form_layout.addRow("Assigned Port *:", self.port_spin)
        
        layout.addWidget(form_group)
        
        # Instructions
        instructions = QLabel(
            "* Required fields\n"
            "Make sure the root directory exists and contains your application files.\n"
            "The run command will be executed from the root directory."
        )
        instructions.setStyleSheet("color: #666; font-size: 11px; margin: 10px;")
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # Cancel button
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setMinimumWidth(100)
        button_layout.addWidget(self.cancel_button)
        
        # Save button
        save_text = "Update" if self.is_editing else "Add Application"
        self.save_button = QPushButton(save_text)
        self.save_button.setMinimumWidth(120)
        self.save_button.setDefault(True)
        button_layout.addWidget(self.save_button)
        
        layout.addLayout(button_layout)
        
        # Add some spacing
        layout.setSpacing(15)
    
    def setup_connections(self):
        """Set up signal connections."""
        self.browse_button.clicked.connect(self.browse_directory)
        self.save_button.clicked.connect(self.save_webapp)
        self.cancel_button.clicked.connect(self.reject)
        
        # Enable/disable save button based on required fields
        self.name_edit.textChanged.connect(self.validate_form)
        self.directory_edit.textChanged.connect(self.validate_form)
        self.command_edit.textChanged.connect(self.validate_form)
        
        # Initial validation
        self.validate_form()
    
    def populate_fields(self):
        """Populate fields with existing webapp data."""
        if not self.webapp:
            return
        
        self.name_edit.setText(self.webapp.name)
        self.description_edit.setPlainText(self.webapp.description)
        self.directory_edit.setText(str(self.webapp.root_directory))
        self.command_edit.setText(self.webapp.run_command)
        self.port_spin.setValue(self.webapp.assigned_port)
    
    def browse_directory(self):
        """Open directory browser dialog."""
        current_path = self.directory_edit.text()
        if not current_path or not Path(current_path).exists():
            current_path = str(Path.home())
        
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Application Root Directory",
            current_path,
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if directory:
            self.directory_edit.setText(directory)
    
    def validate_form(self):
        """Validate form fields and enable/disable save button."""
        name_valid = bool(self.name_edit.text().strip())
        directory_valid = bool(self.directory_edit.text().strip())
        command_valid = bool(self.command_edit.text().strip())
        
        is_valid = name_valid and directory_valid and command_valid
        self.save_button.setEnabled(is_valid)
        
        # Visual feedback for required fields
        for field, valid in [
            (self.name_edit, name_valid),
            (self.directory_edit, directory_valid),
            (self.command_edit, command_valid)
        ]:
            if valid or not field.text():
                field.setStyleSheet("")
            else:
                field.setStyleSheet("border: 1px solid red;")
    
    def save_webapp(self):
        """Save the web application."""
        # Get form data
        name = self.name_edit.text().strip()
        description = self.description_edit.toPlainText().strip()
        root_directory = self.directory_edit.text().strip()
        run_command = self.command_edit.text().strip()
        assigned_port = self.port_spin.value()
        
        # Validate required fields
        if not all([name, root_directory, run_command]):
            QMessageBox.warning(
                self,
                "Invalid Input",
                "Please fill in all required fields (marked with *)."
            )
            return
        
        # Validate directory exists
        directory_path = Path(root_directory)
        if not directory_path.exists():
            QMessageBox.warning(
                self,
                "Directory Not Found",
                f"The specified directory does not exist:\n{root_directory}"
            )
            return
        
        if not directory_path.is_dir():
            QMessageBox.warning(
                self,
                "Invalid Directory",
                f"The specified path is not a directory:\n{root_directory}"
            )
            return
        
        try:
            # Create or update WebApp
            if self.is_editing:
                # Update existing app
                self.webapp.name = name
                self.webapp.description = description
                self.webapp.root_directory = directory_path
                self.webapp.run_command = run_command
                self.webapp.assigned_port = assigned_port
                webapp = self.webapp
            else:
                # Create new app
                webapp = WebApp(
                    name=name,
                    description=description,
                    root_directory=str(directory_path),
                    run_command=run_command,
                    assigned_port=assigned_port
                )
            
            # Validate the webapp
            is_valid, error_message = webapp.validate()
            if not is_valid:
                QMessageBox.warning(
                    self,
                    "Validation Error",
                    f"Invalid application configuration:\n{error_message}"
                )
                return
            
            # Emit signal and close dialog
            self.webapp_added.emit(webapp)
            self.accept()
            
            logger.info(f"{'Updated' if self.is_editing else 'Added'} web app: {name}")
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"An error occurred while saving the application:\n{str(e)}"
            )
            logger.error(f"Error saving webapp: {e}")
    
    def keyPressEvent(self, event):
        """Handle key press events."""
        # Allow Enter to save if form is valid
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if self.save_button.isEnabled():
                self.save_webapp()
            return
        
        super().keyPressEvent(event)
