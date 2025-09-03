#!/usr/bin/env python3
"""
Data Management Module
Handles loading, saving, and validation of application data
"""

import json
import os
from datetime import datetime


class DataManager:
    """Manages application data persistence and validation"""
    
    def __init__(self, apps_file='apps.json', logs_file='logs.json'):
        self.apps_file = apps_file
        self.logs_file = logs_file
        self.apps = []
        self.load_apps()
    
    def load_apps(self):
        """Load applications from JSON file"""
        try:
            if os.path.exists(self.apps_file):
                with open(self.apps_file, 'r') as f:
                    self.apps = json.load(f)
            else:
                self.apps = []
                self.save_apps()  # Create file with empty list
        except Exception as e:
            print(f"Error loading apps: {e}")
            self.apps = []
    
    def save_apps(self):
        """Save applications to JSON file"""
        try:
            with open(self.apps_file, 'w') as f:
                json.dump(self.apps, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving apps: {e}")
            return False
    
    def add_app(self, name, directory, command, port):
        """Add a new application"""
        # Validate inputs
        if not self.validate_app_data(name, directory, command, port):
            return False, "Invalid application data"
        
        # Check for duplicate names
        if any(app['name'] == name for app in self.apps):
            return False, f"Application '{name}' already exists"
        
        # Check for duplicate ports
        if any(app['port'] == port for app in self.apps):
            return False, f"Port {port} is already used by another application"
        
        # Generate unique ID
        app_id = self.generate_unique_id()
        
        new_app = {
            'id': app_id,
            'name': name,
            'directory': directory,
            'command': command,
            'port': port,
            'created_at': datetime.now().isoformat(),
            'last_run': None
        }
        
        self.apps.append(new_app)
        
        if self.save_apps():
            return True, app_id
        else:
            # Remove from memory if save failed
            self.apps.pop()
            return False, "Failed to save application"
    
    def update_app(self, app_id, name, directory, command, port):
        """Update an existing application"""
        # Validate inputs
        if not self.validate_app_data(name, directory, command, port):
            return False, "Invalid application data"
        
        # Find the app
        app_index = self.find_app_index(app_id)
        if app_index is None:
            return False, "Application not found"
        
        old_app = self.apps[app_index].copy()
        
        # Check for duplicate names (excluding current app)
        if any(app['name'] == name and app['id'] != app_id for app in self.apps):
            return False, f"Application name '{name}' already exists"
        
        # Check for duplicate ports (excluding current app)
        if any(app['port'] == port and app['id'] != app_id for app in self.apps):
            return False, f"Port {port} is already used by another application"
        
        # Update the app
        self.apps[app_index].update({
            'name': name,
            'directory': directory,
            'command': command,
            'port': port,
            'updated_at': datetime.now().isoformat()
        })
        
        if self.save_apps():
            return True, "Application updated successfully"
        else:
            # Restore old data if save failed
            self.apps[app_index] = old_app
            return False, "Failed to save application updates"
    
    def delete_app(self, app_id):
        """Delete an application"""
        app_index = self.find_app_index(app_id)
        if app_index is None:
            return False, "Application not found"
        
        removed_app = self.apps.pop(app_index)
        
        if self.save_apps():
            return True, f"Application '{removed_app['name']}' deleted successfully"
        else:
            # Restore if save failed
            self.apps.insert(app_index, removed_app)
            return False, "Failed to delete application"
    
    def get_app(self, app_id):
        """Get a specific application by ID"""
        for app in self.apps:
            if app['id'] == app_id:
                return app
        return None
    
    def get_all_apps(self):
        """Get all applications"""
        return self.apps.copy()
    
    def find_app_index(self, app_id):
        """Find the index of an app by ID"""
        for i, app in enumerate(self.apps):
            if app['id'] == app_id:
                return i
        return None
    
    def generate_unique_id(self):
        """Generate a unique ID for a new application"""
        existing_ids = [app['id'] for app in self.apps]
        counter = 1
        while counter in existing_ids:
            counter += 1
        return counter
    
    def update_last_run(self, app_id):
        """Update the last run timestamp for an app"""
        app_index = self.find_app_index(app_id)
        if app_index is not None:
            self.apps[app_index]['last_run'] = datetime.now().isoformat()
            self.save_apps()
    
    def validate_app_data(self, name, directory, command, port):
        """Validate application data"""
        # Name validation
        if not name or not name.strip():
            return False
        
        # Directory validation
        if not directory or not os.path.exists(directory):
            return False
        
        # Command validation
        if not command or not command.strip():
            return False
        
        # Port validation
        try:
            port_int = int(port)
            if not (1 <= port_int <= 65535):
                return False
        except (ValueError, TypeError):
            return False
        
        return True
    
    def log_action(self, action, app_name=None, details=None):
        """Log an action - disabled per user request"""
        # Logging disabled - user doesn't want logs.json
        return True
    
    def get_logs(self, limit=50):
        """Get recent log entries"""
        try:
            if os.path.exists(self.logs_file):
                with open(self.logs_file, 'r') as f:
                    logs = json.load(f)
                return logs[-limit:] if limit else logs
            return []
        except Exception as e:
            print(f"Error reading logs: {e}")
            return []
    
    def export_data(self, export_file):
        """Export all data to a file"""
        try:
            export_data = {
                'apps': self.apps,
                'logs': self.get_logs(),
                'exported_at': datetime.now().isoformat(),
                'version': '1.0'
            }
            
            with open(export_file, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            return True, f"Data exported to {export_file}"
        except Exception as e:
            return False, f"Export failed: {str(e)}"
    
    def import_data(self, import_file):
        """Import data from a file"""
        try:
            with open(import_file, 'r') as f:
                import_data = json.load(f)
            
            if 'apps' in import_data:
                # Backup current data
                backup_apps = self.apps.copy()
                
                self.apps = import_data['apps']
                
                if self.save_apps():
                    return True, f"Data imported from {import_file}"
                else:
                    # Restore backup on failure
                    self.apps = backup_apps
                    return False, "Failed to save imported data"
            else:
                return False, "Invalid import file format"
                
        except Exception as e:
            return False, f"Import failed: {str(e)}"
