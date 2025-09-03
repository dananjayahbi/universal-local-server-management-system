#!/usr/bin/env python3
"""
Web Application Manager - Modular Main File
A GUI application for managing and running web applications locally

This modular version splits functionality across multiple files for better maintainability:
- port_manager.py: Port detection and cleanup
- process_manager.py: Process lifecycle management
- data_manager.py: Data persistence and validation
- console_logger.py: Console output handling
- gui_components.py: Reusable GUI widgets
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import webbrowser
import subprocess
import os
import sys
import time
import signal

# Import our modular components
from port_manager import PortManager
from process_manager import ProcessManager
from data_manager import DataManager
from console_logger import ConsoleLogger
from gui_components import StatusBar, AppFormDialog, ContextMenu, ToolTip


class WebAppManager:
    """Main application class for the Web Application Manager"""
    
    def __init__(self):
        # Initialize components
        self.console_logger = ConsoleLogger()
        self.port_manager = PortManager(console_logger=self.console_logger.log)
        self.process_manager = ProcessManager(
            console_logger=self.console_logger.log,
            port_manager=self.port_manager
        )
        self.data_manager = DataManager()
        
        # Initialize GUI
        self.root = tk.Tk()
        self.root.title("Web Application Manager")
        self.root.geometry("1000x700")
        
        # Set window icon (if available)
        try:
            # For PyInstaller compatibility - check if we're running from a bundle
            if hasattr(sys, '_MEIPASS'):
                # Running from PyInstaller bundle
                icon_path = os.path.join(sys._MEIPASS, "icon.ico")
            else:
                # Running from source
                icon_path = "icon.ico"
            
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
            else:
                # Fallback - try using PNG with photoimage
                if hasattr(sys, '_MEIPASS'):
                    icon_png_path = os.path.join(sys._MEIPASS, "icon.png")
                else:
                    icon_png_path = "icon.png"
                
                if os.path.exists(icon_png_path):
                    icon_img = tk.PhotoImage(file=icon_png_path)
                    self.root.iconphoto(True, icon_img)
        except Exception as e:
            print(f"Could not set window icon: {e}")
            pass
        
        self.create_widgets()
        self.setup_bindings()
        self.refresh_app_list()
        
        # Set console widget for logger
        self.console_logger.set_console_widget(self.console_text)
        
        # Welcome message
        self.console_logger.info("🚀 Web Application Manager started")
        self.console_logger.info("📋 Ready to manage your web applications")
        
        # Update status
        self.update_status()
    
    def create_widgets(self):
        """Create and layout GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Create paned window for resizable sections
        paned_window = ttk.PanedWindow(main_frame, orient='horizontal')
        paned_window.pack(fill='both', expand=True)
        
        # Left panel - App list and controls
        left_frame = ttk.Frame(paned_window)
        paned_window.add(left_frame, weight=1)
        
        # Right panel - Console
        right_frame = ttk.Frame(paned_window)
        paned_window.add(right_frame, weight=1)
        
        self.create_left_panel(left_frame)
        self.create_right_panel(right_frame)
        
        # Status bar
        self.status_bar = StatusBar(self.root)
        self.status_bar.pack(fill='x', side='bottom')
    
    def create_left_panel(self, parent):
        """Create the left panel with app list and controls"""
        # Title
        title_label = ttk.Label(parent, text="Web Applications", font=('Arial', 12, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Toolbar
        toolbar_frame = ttk.Frame(parent)
        toolbar_frame.pack(fill='x', pady=(0, 10))
        
        self.add_btn = ttk.Button(toolbar_frame, text="➕ Add App", command=self.add_app)
        self.add_btn.pack(side='left', padx=(0, 5))
        
        self.edit_btn = ttk.Button(toolbar_frame, text="✏️ Edit", command=self.edit_app, state='disabled')
        self.edit_btn.pack(side='left', padx=(0, 5))
        
        self.delete_btn = ttk.Button(toolbar_frame, text="🗑️ Delete", command=self.delete_app, state='disabled')
        self.delete_btn.pack(side='left', padx=(0, 5))
        
        ttk.Separator(toolbar_frame, orient='vertical').pack(side='left', fill='y', padx=10)
        
        self.run_btn = ttk.Button(toolbar_frame, text="▶️ Run", command=self.run_app, state='disabled')
        self.run_btn.pack(side='left', padx=(0, 5))
        
        self.stop_btn = ttk.Button(toolbar_frame, text="⏹️ Stop", command=self.stop_app, state='disabled')
        self.stop_btn.pack(side='left', padx=(0, 5))
        
        self.browser_btn = ttk.Button(toolbar_frame, text="🌐 Browser", command=self.open_browser, state='disabled')
        self.browser_btn.pack(side='left')
        
        # App list
        list_frame = ttk.Frame(parent)
        list_frame.pack(fill='both', expand=True)
        
        # Treeview for app list
        columns = ('Name', 'Port', 'Status', 'Directory')
        self.app_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=12)
        
        # Configure column headings and widths
        self.app_tree.heading('Name', text='Application Name')
        self.app_tree.heading('Port', text='Port')
        self.app_tree.heading('Status', text='Status')
        self.app_tree.heading('Directory', text='Directory')
        
        self.app_tree.column('Name', width=150)
        self.app_tree.column('Port', width=60)
        self.app_tree.column('Status', width=80)
        self.app_tree.column('Directory', width=200)
        
        # Scrollbars for treeview
        tree_scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.app_tree.yview)
        self.app_tree.configure(yscrollcommand=tree_scrollbar.set)
        
        tree_h_scrollbar = ttk.Scrollbar(list_frame, orient='horizontal', command=self.app_tree.xview)
        self.app_tree.configure(xscrollcommand=tree_h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.app_tree.pack(side='left', fill='both', expand=True)
        tree_scrollbar.pack(side='right', fill='y')
        tree_h_scrollbar.pack(side='bottom', fill='x')
        
        # Utility buttons
        util_frame = ttk.Frame(parent)
        util_frame.pack(fill='x', pady=(10, 0))
        
        ttk.Button(util_frame, text="🔄 Refresh", command=self.refresh_app_list).pack(side='left', padx=(0, 5))
        ttk.Button(util_frame, text="� Start All", command=self.start_all_apps).pack(side='left', padx=(0, 5))
        ttk.Button(util_frame, text="�🛑 Stop All", command=self.stop_all_apps).pack(side='left', padx=(0, 5))
        ttk.Button(util_frame, text="📂 Open Dir", command=self.open_directory, state='disabled').pack(side='left')
        
        # Store reference for enabling/disabling
        self.open_dir_btn = util_frame.winfo_children()[-1]
    
    def create_right_panel(self, parent):
        """Create the right panel with console"""
        # Console title
        console_label = ttk.Label(parent, text="Console Output", font=('Arial', 12, 'bold'))
        console_label.pack(pady=(0, 10))
        
        # Console frame
        console_frame = ttk.Frame(parent)
        console_frame.pack(fill='both', expand=True)
        
        # Console text widget
        self.console_text = tk.Text(
            console_frame,
            height=20,
            bg='#1e1e1e',
            fg='#ffffff',
            insertbackground='white',
            font=('Consolas', 10),
            wrap='word'
        )
        
        # Console scrollbar
        console_scrollbar = ttk.Scrollbar(console_frame, orient='vertical', command=self.console_text.yview)
        self.console_text.configure(yscrollcommand=console_scrollbar.set)
        
        # Pack console widgets
        self.console_text.pack(side='left', fill='both', expand=True)
        console_scrollbar.pack(side='right', fill='y')
        
        # Console control buttons
        console_ctrl_frame = ttk.Frame(parent)
        console_ctrl_frame.pack(fill='x', pady=(10, 0))
        
        ttk.Button(console_ctrl_frame, text="🧹 Clear", command=self.clear_console).pack(side='left', padx=(0, 5))
        ttk.Button(console_ctrl_frame, text="💾 Save Log", command=self.save_console_log).pack(side='left')
    
    def setup_bindings(self):
        """Setup event bindings"""
        # App list selection
        self.app_tree.bind('<<TreeviewSelect>>', self.on_app_select)
        
        # Double-click to run app
        self.app_tree.bind('<Double-1>', lambda e: self.run_app())
        
        # Right-click context menu
        self.context_menu = ContextMenu(self.root, {
            'run_app': lambda app_id: self.run_app(app_id),
            'stop_app': lambda app_id: self.stop_app(app_id),
            'edit_app': lambda app_id: self.edit_app(app_id),
            'delete_app': lambda app_id: self.delete_app(app_id),
            'open_directory': self.open_directory_path
        })
        
        self.app_tree.bind('<Button-3>', self.show_context_menu)
        
        # Window close event
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Tooltips
        ToolTip(self.add_btn, "Add a new web application")
        ToolTip(self.run_btn, "Start the selected application")
        ToolTip(self.stop_btn, "Stop the selected application")
        ToolTip(self.browser_btn, "Open application in browser")
    
    def show_context_menu(self, event):
        """Show context menu for app list"""
        item = self.app_tree.identify_row(event.y)
        if item:
            self.app_tree.selection_set(item)
            app_id = int(self.app_tree.item(item)['tags'][0])
            app_data = self.data_manager.get_app(app_id)
            if app_data:
                self.context_menu.show(event, app_data)
    
    def on_app_select(self, event=None):
        """Handle app selection change"""
        selection = self.app_tree.selection()
        has_selection = len(selection) > 0
        
        # Enable/disable buttons based on selection
        self.edit_btn.config(state='normal' if has_selection else 'disabled')
        self.delete_btn.config(state='normal' if has_selection else 'disabled')
        self.run_btn.config(state='normal' if has_selection else 'disabled')
        self.stop_btn.config(state='normal' if has_selection else 'disabled')
        self.browser_btn.config(state='normal' if has_selection else 'disabled')
        self.open_dir_btn.config(state='normal' if has_selection else 'disabled')
    
    def get_selected_app_id(self):
        """Get the ID of the currently selected app"""
        selection = self.app_tree.selection()
        if selection:
            item = selection[0]
            return int(self.app_tree.item(item)['tags'][0])
        return None
    
    def add_app(self):
        """Add a new application"""
        dialog = AppFormDialog(self.root, "Add New Application")
        result = dialog.show()
        
        if result:
            success, message = self.data_manager.add_app(
                result['name'],
                result['directory'],
                result['command'],
                result['port']
            )
            
            if success:
                self.console_logger.success(f"➕ Added application: {result['name']}")
                self.data_manager.log_action('add_app', result['name'])
                self.refresh_app_list()
            else:
                messagebox.showerror("Error", message)
                self.console_logger.error(f"❌ Failed to add application: {message}")
    
    def edit_app(self, app_id=None):
        """Edit an existing application"""
        if app_id is None:
            app_id = self.get_selected_app_id()
        
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if not app_data:
            messagebox.showerror("Error", "Application not found")
            return
        
        dialog = AppFormDialog(self.root, "Edit Application", app_data)
        result = dialog.show()
        
        if result:
            success, message = self.data_manager.update_app(
                app_id,
                result['name'],
                result['directory'],
                result['command'],
                result['port']
            )
            
            if success:
                self.console_logger.success(f"✏️ Updated application: {result['name']}")
                self.data_manager.log_action('edit_app', result['name'])
                self.refresh_app_list()
            else:
                messagebox.showerror("Error", message)
                self.console_logger.error(f"❌ Failed to update application: {message}")
    
    def delete_app(self, app_id=None):
        """Delete an application"""
        if app_id is None:
            app_id = self.get_selected_app_id()
        
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if not app_data:
            return
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Delete", 
                              f"Are you sure you want to delete '{app_data['name']}'?"):
            
            # Stop the app if it's running
            if self.process_manager.get_process_status(app_id) == 'running':
                self.stop_app(app_id)
            
            success, message = self.data_manager.delete_app(app_id)
            
            if success:
                self.console_logger.success(f"🗑️ Deleted application: {app_data['name']}")
                self.data_manager.log_action('delete_app', app_data['name'])
                self.refresh_app_list()
            else:
                messagebox.showerror("Error", message)
                self.console_logger.error(f"❌ Failed to delete application: {message}")
    
    def run_app(self, app_id=None):
        """Run an application"""
        if app_id is None:
            app_id = self.get_selected_app_id()
        
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if not app_data:
            messagebox.showerror("Error", "Application not found")
            return
        
        # Check if already running
        if self.process_manager.get_process_status(app_id) == 'running':
            self.console_logger.warning(f"⚠️ {app_data['name']} is already running")
            return
        
        self.console_logger.separator()
        
        # Start the process in a separate thread
        def start_process():
            success, pid = self.process_manager.start_process(
                app_id,
                app_data['name'],
                app_data['command'],
                app_data['directory'],
                app_data['port']
            )
            
            if success:
                self.data_manager.update_last_run(app_id)
                self.data_manager.log_action('run_app', app_data['name'], f"PID: {pid}")
                # Update GUI in main thread
                self.root.after(0, self.refresh_app_list)
            else:
                self.data_manager.log_action('run_app_failed', app_data['name'])
        
        threading.Thread(target=start_process, daemon=True).start()
    
    def stop_app(self, app_id=None):
        """Stop an application"""
        if app_id is None:
            app_id = self.get_selected_app_id()
        
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if not app_data:
            return
        
        self.console_logger.separator()
        
        # Stop the process in a separate thread
        def stop_process():
            success = self.process_manager.stop_process(app_id)
            
            if success:
                self.data_manager.log_action('stop_app', app_data['name'])
            else:
                self.data_manager.log_action('stop_app_failed', app_data['name'])
            
            # Update GUI in main thread
            self.root.after(0, self.refresh_app_list)
        
        threading.Thread(target=stop_process, daemon=True).start()
    
    def start_all_apps(self):
        """Start all applications sequentially"""
        apps = self.data_manager.get_all_apps()
        
        if not apps:
            self.console_logger.info("ℹ️ No applications configured")
            return
        
        # Filter out already running apps
        stopped_apps = []
        for app in apps:
            if self.process_manager.get_process_status(app['id']) == 'stopped':
                stopped_apps.append(app)
        
        if not stopped_apps:
            self.console_logger.info("ℹ️ All applications are already running")
            return
        
        if messagebox.askyesno("Confirm Start All", 
                              f"Start all {len(stopped_apps)} stopped applications?\n\n" +
                              "Note: Applications will be started sequentially."):
            
            self.console_logger.separator()
            self.console_logger.info(f"🚀 Starting {len(stopped_apps)} applications sequentially...")
            
            def start_all():
                started_count = 0
                failed_count = 0
                
                for app in stopped_apps:
                    self.console_logger.separator()
                    self.console_logger.info(f"🔄 Starting {app['name']} ({started_count + failed_count + 1}/{len(stopped_apps)})...")
                    
                    success, pid = self.process_manager.start_process(
                        app['id'], 
                        app['name'], 
                        app['command'], 
                        app['directory'], 
                        app['port']
                    )
                    
                    if success:
                        started_count += 1
                        self.data_manager.log_action('start_app', app['name'])
                        self.console_logger.success(f"✅ {app['name']} started successfully")
                        # Small delay between starts
                        time.sleep(2)
                    else:
                        failed_count += 1
                        self.data_manager.log_action('start_app_failed', app['name'])
                        self.console_logger.error(f"❌ Failed to start {app['name']}")
                    
                    # Update GUI in main thread after each app
                    self.root.after(0, self.refresh_app_list)
                
                # Final summary
                self.console_logger.separator()
                if failed_count == 0:
                    self.console_logger.success(f"🎉 All {started_count} applications started successfully!")
                else:
                    self.console_logger.warning(f"📊 Results: {started_count} started, {failed_count} failed")
                
                self.data_manager.log_action('start_all_apps', details=f"Started {started_count}/{len(stopped_apps)} apps")
            
            threading.Thread(target=start_all, daemon=True).start()
    
    def stop_all_apps(self):
        """Stop all running applications sequentially"""
        running_count = len(self.process_manager.running_processes)
        
        if running_count == 0:
            self.console_logger.info("ℹ️ No applications are currently running")
            return
        
        if messagebox.askyesno("Confirm Stop All", 
                              f"Stop all {running_count} running applications?\n\n" +
                              "Note: Applications will be stopped sequentially."):
            
            self.console_logger.separator()
            self.console_logger.info(f"🛑 Stopping all {running_count} applications sequentially...")
            
            def stop_all():
                stopped_count = self.process_manager.stop_all_processes(sequential=True)
                
                self.console_logger.separator()
                if stopped_count == running_count:
                    self.console_logger.success(f"🎉 All {stopped_count} applications stopped successfully!")
                else:
                    self.console_logger.warning(f"📊 Results: {stopped_count}/{running_count} applications stopped")
                
                self.data_manager.log_action('stop_all_apps', details=f"Stopped {stopped_count} apps")
                # Update GUI in main thread
                self.root.after(0, self.refresh_app_list)
            
            threading.Thread(target=stop_all, daemon=True).start()
    
    def open_browser(self):
        """Open the selected app in browser"""
        app_id = self.get_selected_app_id()
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if app_data:
            url = f"http://localhost:{app_data['port']}"
            webbrowser.open(url)
            self.console_logger.info(f"🌐 Opened {app_data['name']} in browser: {url}")
    
    def open_directory(self):
        """Open the selected app's directory"""
        app_id = self.get_selected_app_id()
        if app_id is None:
            return
        
        app_data = self.data_manager.get_app(app_id)
        if app_data:
            self.open_directory_path(app_data['directory'])
    
    def open_directory_path(self, directory):
        """Open a directory in file explorer"""
        try:
            if os.path.exists(directory):
                if sys.platform == "win32":
                    os.startfile(directory)
                elif sys.platform == "darwin":
                    subprocess.run(["open", directory])
                else:
                    subprocess.run(["xdg-open", directory])
                self.console_logger.info(f"📂 Opened directory: {directory}")
            else:
                self.console_logger.error(f"❌ Directory not found: {directory}")
        except Exception as e:
            self.console_logger.error(f"❌ Failed to open directory: {str(e)}")
    
    def refresh_app_list(self):
        """Refresh the application list"""
        # Clear existing items
        for item in self.app_tree.get_children():
            self.app_tree.delete(item)
        
        # Add apps to tree
        apps = self.data_manager.get_all_apps()
        for app in apps:
            status = self.process_manager.get_process_status(app['id'])
            status_icon = "🟢" if status == 'running' else "⚫"
            
            self.app_tree.insert('', 'end', values=(
                app['name'],
                app['port'],
                f"{status_icon} {status}",
                app['directory']
            ), tags=(str(app['id']),))
        
        # Update status
        self.update_status()
    
    def update_status(self):
        """Update status bar"""
        total_apps = len(self.data_manager.get_all_apps())
        running_apps = len(self.process_manager.running_processes)
        
        self.status_bar.set_status(f"Total applications: {total_apps}")
        self.status_bar.set_process_count(running_apps)
    
    def clear_console(self):
        """Clear the console output"""
        self.console_logger.clear()
        self.console_logger.info("🧹 Console cleared")
    
    def save_console_log(self):
        """Save console log to file"""
        filename = filedialog.asksaveasfilename(
            title="Save Console Log",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filename:
            success, message = self.console_logger.save_logs_to_file(filename)
            if success:
                self.console_logger.success(f"💾 {message}")
            else:
                self.console_logger.error(f"❌ {message}")
                messagebox.showerror("Error", message)
    
    def on_closing(self):
        """Handle window close event with comprehensive cleanup"""
        running_count = len(self.process_manager.running_processes)
        
        self.console_logger.separator()
        self.console_logger.info("🔄 Web Application Manager shutting down...")
        
        if running_count > 0:
            if messagebox.askyesno("Confirm Exit", 
                                  f"There are {running_count} running applications. "
                                  "Stop them and clean up ports before exiting?"):
                
                self.console_logger.info(f"🛑 Stopping {running_count} applications and cleaning up ports...")
                
                # Stop all processes with port cleanup (sequential for cleaner shutdown)
                stopped_count = self.process_manager.stop_all_processes(sequential=True)
                
                if stopped_count > 0:
                    self.console_logger.success(f"✅ Stopped {stopped_count} applications")
                
                # Additional port cleanup for any lingering processes
                try:
                    all_apps = self.data_manager.get_all_apps()
                    all_ports = []
                    for app in all_apps:
                        app_ports = self.port_manager.get_all_relevant_ports(app['port'], app['command'])
                        all_ports.extend(app_ports)
                    
                    if all_ports:
                        self.console_logger.info(f"🧹 Final port cleanup for ports: {sorted(set(all_ports))}")
                        self.port_manager.clean_ports(list(set(all_ports)))
                        
                except Exception as e:
                    self.console_logger.warning(f"⚠️ Error during final port cleanup: {str(e)}")
            
            else:
                # User chose not to stop apps, but we should still clean up what we can
                self.console_logger.warning("⚠️ Exiting without stopping running applications")
        
        self.console_logger.info("👋 Web Application Manager shutdown complete")
        self.root.destroy()
    
    def run(self):
        """Start the application"""
        self.root.mainloop()


def main():
    """Main entry point"""
    app = None
    
    def signal_handler(signum, frame):
        """Handle SIGINT and SIGTERM for graceful shutdown"""
        print(f"\n🚨 Received signal {signum}. Initiating graceful shutdown...")
        if app:
            try:
                # Force cleanup without user interaction
                running_count = len(app.process_manager.running_processes)
                if running_count > 0:
                    print(f"🛑 Stopping {running_count} running applications...")
                    app.process_manager.stop_all_processes(sequential=False)  # Faster shutdown for signals
                    
                    # Quick port cleanup
                    all_apps = app.data_manager.get_all_apps()
                    all_ports = []
                    for app_data in all_apps:
                        app_ports = app.port_manager.get_all_relevant_ports(app_data['port'], app_data['command'])
                        all_ports.extend(app_ports)
                    
                    if all_ports:
                        print(f"🧹 Cleaning up ports: {sorted(set(all_ports))}")
                        app.port_manager.clean_ports(list(set(all_ports)))
                
                print("👋 Graceful shutdown complete")
            except Exception as e:
                print(f"❌ Error during signal cleanup: {e}")
        
        sys.exit(0)
    
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        app = WebAppManager()
        app.run()
    except Exception as e:
        print(f"Failed to start Web Application Manager: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application:\n{e}")


if __name__ == "__main__":
    main()
