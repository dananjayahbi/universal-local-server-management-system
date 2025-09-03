#!/usr/bin/env python3
"""
Console Logger Module
Handles console output display and formatting
"""

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime
import threading


class ConsoleLogger:
    """Manages console output display with color coding and auto-scroll"""
    
    def __init__(self, console_widget=None):
        self.console_widget = console_widget
        self.log_queue = []
        self.max_lines = 1000
        
        # Define color tags
        self.color_tags = {
            'info': {'foreground': '#2196F3'},      # Blue
            'success': {'foreground': '#4CAF50'},   # Green
            'warning': {'foreground': '#FF9800'},   # Orange
            'error': {'foreground': '#F44336'},     # Red
            'output': {'foreground': '#9C27B0'},    # Purple
            'default': {'foreground': '#212121'}    # Dark gray
        }
        
        if self.console_widget:
            self._setup_console_tags()
    
    def set_console_widget(self, console_widget):
        """Set the console widget for output"""
        self.console_widget = console_widget
        self._setup_console_tags()
        
        # Display any queued messages
        for message, tag in self.log_queue:
            self._display_message(message, tag)
        self.log_queue.clear()
    
    def _setup_console_tags(self):
        """Setup color tags for the console widget"""
        if not self.console_widget:
            return
        
        for tag, config in self.color_tags.items():
            self.console_widget.tag_configure(tag, **config)
    
    def log(self, message, tag='info'):
        """Log a message with timestamp and color coding"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
        
        if self.console_widget:
            self._display_message(formatted_message, tag)
        else:
            # Queue the message if no console widget is set
            self.log_queue.append((formatted_message, tag))
            # Also print to stdout as fallback
            print(formatted_message)
    
    def _display_message(self, message, tag):
        """Display message in the console widget (thread-safe)"""
        if not self.console_widget:
            return
        
        def update_console():
            try:
                # Insert message with color tag
                self.console_widget.insert(tk.END, message + '\n', tag)
                
                # Limit console lines to prevent memory issues
                lines = self.console_widget.get('1.0', tk.END).count('\n')
                if lines > self.max_lines:
                    # Remove oldest lines
                    excess_lines = lines - self.max_lines
                    self.console_widget.delete('1.0', f'{excess_lines + 1}.0')
                
                # Auto-scroll to bottom
                self.console_widget.see(tk.END)
                
            except tk.TclError:
                # Widget might be destroyed
                pass
        
        # Ensure GUI updates happen on main thread
        if threading.current_thread() == threading.main_thread():
            update_console()
        else:
            self.console_widget.after(0, update_console)
    
    def clear(self):
        """Clear the console"""
        if self.console_widget:
            def clear_console():
                try:
                    self.console_widget.delete('1.0', tk.END)
                except tk.TclError:
                    pass
            
            if threading.current_thread() == threading.main_thread():
                clear_console()
            else:
                self.console_widget.after(0, clear_console)
    
    def info(self, message):
        """Log an info message"""
        self.log(message, 'info')
    
    def success(self, message):
        """Log a success message"""
        self.log(message, 'success')
    
    def warning(self, message):
        """Log a warning message"""
        self.log(message, 'warning')
    
    def error(self, message):
        """Log an error message"""
        self.log(message, 'error')
    
    def output(self, message):
        """Log process output"""
        self.log(message, 'output')
    
    def separator(self):
        """Add a visual separator"""
        self.log("─" * 60, 'default')
    
    def get_logs_as_text(self):
        """Get all console content as text"""
        if self.console_widget:
            try:
                return self.console_widget.get('1.0', tk.END)
            except tk.TclError:
                return ""
        return ""
    
    def save_logs_to_file(self, filename):
        """Save console logs to a file"""
        try:
            content = self.get_logs_as_text()
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            return True, f"Logs saved to {filename}"
        except Exception as e:
            return False, f"Failed to save logs: {str(e)}"
