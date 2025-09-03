#!/usr/bin/env python3
"""
GUI Components Module
Contains reusable GUI components and widgets
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser


class StatusBar(ttk.Frame):
    """Status bar widget for showing app status"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.status_label = ttk.Label(self, text="Ready", relief='sunken', anchor='w')
        self.status_label.pack(side='left', fill='x', expand=True, padx=(5, 0), pady=2)
        
        self.process_count_label = ttk.Label(self, text="Processes: 0", relief='sunken')
        self.process_count_label.pack(side='right', padx=(5, 5), pady=2)
    
    def set_status(self, message):
        """Update status message"""
        self.status_label.config(text=message)
    
    def set_process_count(self, count):
        """Update process count"""
        self.process_count_label.config(text=f"Processes: {count}")


class ToolTip:
    """Simple tooltip widget"""
    
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        
        widget.bind('<Enter>', self.on_enter)
        widget.bind('<Leave>', self.on_leave)
    
    def on_enter(self, event=None):
        """Show tooltip on mouse enter"""
        if self.tooltip:
            return
        
        x, y, _, _ = self.widget.bbox("insert") if hasattr(self.widget, 'bbox') else (0, 0, 0, 0)
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        label = ttk.Label(self.tooltip, text=self.text, background='#ffffe0', 
                         relief='solid', borderwidth=1, font=('Arial', 9))
        label.pack()
    
    def on_leave(self, event=None):
        """Hide tooltip on mouse leave"""
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None


class AppFormDialog:
    """Dialog for adding/editing applications"""
    
    def __init__(self, parent, title="Add Application", app_data=None):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() - self.dialog.winfo_width()) // 2
        y = (self.dialog.winfo_screenheight() - self.dialog.winfo_height()) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        self._create_widgets(app_data)
        
        # Focus on name field
        self.name_entry.focus()
    
    def _create_widgets(self, app_data):
        """Create form widgets"""
        # Main frame
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill='both', expand=True)
        
        # Form fields
        ttk.Label(main_frame, text="Application Name:").grid(row=0, column=0, sticky='w', pady=5)
        self.name_entry = ttk.Entry(main_frame, width=50)
        self.name_entry.grid(row=0, column=1, columnspan=2, sticky='ew', pady=5)
        
        ttk.Label(main_frame, text="Directory:").grid(row=1, column=0, sticky='w', pady=5)
        self.directory_entry = ttk.Entry(main_frame, width=40)
        self.directory_entry.grid(row=1, column=1, sticky='ew', pady=5)
        
        browse_btn = ttk.Button(main_frame, text="Browse", command=self._browse_directory)
        browse_btn.grid(row=1, column=2, padx=(5, 0), pady=5)
        
        ttk.Label(main_frame, text="Command:").grid(row=2, column=0, sticky='w', pady=5)
        self.command_text = tk.Text(main_frame, height=6, width=50, wrap='word')
        self.command_text.grid(row=2, column=1, columnspan=2, sticky='ew', pady=5)
        
        # Add scrollbar to command text
        cmd_scrollbar = ttk.Scrollbar(main_frame, orient='vertical', command=self.command_text.yview)
        self.command_text.configure(yscrollcommand=cmd_scrollbar.set)
        cmd_scrollbar.grid(row=2, column=3, sticky='ns', pady=5)
        
        ttk.Label(main_frame, text="Port:").grid(row=3, column=0, sticky='w', pady=5)
        self.port_entry = ttk.Entry(main_frame, width=20)
        self.port_entry.grid(row=3, column=1, sticky='w', pady=5)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=20)
        
        ttk.Button(button_frame, text="Save", command=self._save).pack(side='left', padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", command=self._cancel).pack(side='left')
        
        # Configure grid weights
        main_frame.columnconfigure(1, weight=1)
        
        # Add tooltips
        ToolTip(self.name_entry, "Enter a unique name for your application")
        ToolTip(self.directory_entry, "Path to the directory containing your application")
        ToolTip(self.command_text, "Command to start your application (e.g., npm start, python app.py)")
        ToolTip(self.port_entry, "Port number where your application will run")
        
        # Populate fields if editing
        if app_data:
            self.name_entry.insert(0, app_data.get('name', ''))
            self.directory_entry.insert(0, app_data.get('directory', ''))
            self.command_text.insert('1.0', app_data.get('command', ''))
            self.port_entry.insert(0, str(app_data.get('port', '')))
    
    def _browse_directory(self):
        """Browse for application directory"""
        directory = filedialog.askdirectory(title="Select Application Directory")
        if directory:
            self.directory_entry.delete(0, tk.END)
            self.directory_entry.insert(0, directory)
    
    def _save(self):
        """Save the form data"""
        name = self.name_entry.get().strip()
        directory = self.directory_entry.get().strip()
        command = self.command_text.get('1.0', tk.END).strip()
        port = self.port_entry.get().strip()
        
        # Validate inputs
        if not name:
            messagebox.showerror("Error", "Please enter an application name.")
            self.name_entry.focus()
            return
        
        if not directory:
            messagebox.showerror("Error", "Please select a directory.")
            self.directory_entry.focus()
            return
        
        if not command:
            messagebox.showerror("Error", "Please enter a command.")
            self.command_text.focus()
            return
        
        try:
            port_int = int(port)
            if not (1 <= port_int <= 65535):
                raise ValueError()
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid port number (1-65535).")
            self.port_entry.focus()
            return
        
        self.result = {
            'name': name,
            'directory': directory,
            'command': command,
            'port': port_int
        }
        
        self.dialog.destroy()
    
    def _cancel(self):
        """Cancel the dialog"""
        self.dialog.destroy()
    
    def show(self):
        """Show the dialog and return result"""
        self.dialog.wait_window()
        return self.result


class ContextMenu:
    """Context menu for app list"""
    
    def __init__(self, parent, callbacks):
        self.menu = tk.Menu(parent, tearoff=0)
        self.callbacks = callbacks
        
        self.menu.add_command(label="Run", command=self._run_app)
        self.menu.add_command(label="Stop", command=self._stop_app)
        self.menu.add_separator()
        self.menu.add_command(label="Edit", command=self._edit_app)
        self.menu.add_command(label="Delete", command=self._delete_app)
        self.menu.add_separator()
        self.menu.add_command(label="Open in Browser", command=self._open_browser)
        self.menu.add_command(label="Open Directory", command=self._open_directory)
        
        self.selected_app = None
    
    def show(self, event, app_data):
        """Show context menu at event position"""
        self.selected_app = app_data
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()
    
    def _run_app(self):
        if self.selected_app and 'run_app' in self.callbacks:
            self.callbacks['run_app'](self.selected_app['id'])
    
    def _stop_app(self):
        if self.selected_app and 'stop_app' in self.callbacks:
            self.callbacks['stop_app'](self.selected_app['id'])
    
    def _edit_app(self):
        if self.selected_app and 'edit_app' in self.callbacks:
            self.callbacks['edit_app'](self.selected_app['id'])
    
    def _delete_app(self):
        if self.selected_app and 'delete_app' in self.callbacks:
            self.callbacks['delete_app'](self.selected_app['id'])
    
    def _open_browser(self):
        if self.selected_app:
            url = f"http://localhost:{self.selected_app['port']}"
            webbrowser.open(url)
    
    def _open_directory(self):
        if self.selected_app and 'open_directory' in self.callbacks:
            self.callbacks['open_directory'](self.selected_app['directory'])
