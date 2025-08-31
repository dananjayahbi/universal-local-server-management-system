#!/usr/bin/env python3
"""
Universal Local Server Management System
Main entry point for the application.
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QDir
from ui.main_window import MainWindow


def main():
    """
    Main function to initialize and run the application.
    """
    # Create QApplication instance
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Universal Local Server Manager")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("VibeCoderApps")
    
    # Ensure data directory exists
    data_dir = Path(__file__).parent / "data"
    data_dir.mkdir(exist_ok=True)
    
    # Create and show main window
    main_window = MainWindow()
    main_window.show()
    
    # Start the application event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
