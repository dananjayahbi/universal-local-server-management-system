#!/usr/bin/env python3
"""
Process Management Module
Handles starting, stopping, and monitoring of web application processes
"""

import subprocess
import threading
import time
import psutil
import os


class ProcessManager:
    """Manages process lifecycle for web applications"""
    
    def __init__(self, console_logger=None, port_manager=None):
        self.console_log = console_logger or self._default_logger
        self.port_manager = port_manager
        self.running_processes = {}
        
    def _default_logger(self, message, tag='info'):
        """Default logger that prints to console"""
        print(f"[{tag.upper()}] {message}")
    
    def start_process(self, app_id, app_name, command, directory, port):
        """Start a process for the web application"""
        try:
            self.console_log(f"🚀 Starting {app_name}...", 'info')
            self.console_log(f"📂 Directory: {directory}", 'info')
            self.console_log(f"🔧 Command: {command}", 'info')
            
            # Validate and clean ports if port manager is available
            if self.port_manager:
                is_valid, command_ports = self.port_manager.validate_port_configuration(port, command)
                all_ports = self.port_manager.get_all_relevant_ports(port, command)
                
                self.console_log(f"🔌 Managing ports: {all_ports}", 'info')
                
                # Pre-emptive port cleanup with enhanced error handling
                try:
                    killed_processes = self.port_manager.clean_ports(all_ports)
                    
                    if killed_processes:
                        self.console_log(f"🧹 Cleaned up processes: {', '.join(killed_processes)}", 'info')
                    
                    # Always wait after cleanup for system to fully release ports, even if no processes were killed
                    self.console_log(f"⏳ Waiting for system to fully release ports...", 'info')
                    time.sleep(7)  # Increased wait time
                
                except Exception as port_error:
                    self.console_log(f"❌ Port cleanup failed: {str(port_error)}", 'error')
                    return False, None
            
            # Change to app directory
            original_dir = os.getcwd()
            if directory and os.path.exists(directory):
                os.chdir(directory)
                self.console_log(f"📁 Changed to directory: {directory}", 'info')
            else:
                self.console_log(f"⚠️ Directory not found: {directory}. Using current directory.", 'warning')
            
            # Start the process
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Store process info
            self.running_processes[app_id] = {
                'process': process,
                'name': app_name,
                'start_time': time.time(),
                'port': port,
                'directory': directory,
                'command': command
            }
            
            # Start output monitoring thread
            threading.Thread(
                target=self._monitor_output,
                args=(app_id, process),
                daemon=True
            ).start()
            
            # Restore original directory
            os.chdir(original_dir)
            
            self.console_log(f"✅ {app_name} started successfully (PID: {process.pid})", 'success')
            self.console_log(f"🌐 Access at: http://localhost:{port}", 'info')
            
            return True, process.pid
            
        except Exception as e:
            # Restore original directory on error
            try:
                os.chdir(original_dir)
            except:
                pass
            
            self.console_log(f"❌ Failed to start {app_name}: {str(e)}", 'error')
            return False, None
    
    def stop_process(self, app_id):
        """Stop a running process"""
        if app_id not in self.running_processes:
            self.console_log(f"⚠️ No running process found for app ID: {app_id}", 'warning')
            return False
        
        process_info = self.running_processes[app_id]
        process = process_info['process']
        app_name = process_info['name']
        port = process_info['port']
        command = process_info['command']
        
        try:
            self.console_log(f"🛑 Stopping {app_name}...", 'info')
            
            # If port manager is available, clean up all related ports
            if self.port_manager:
                all_ports = self.port_manager.get_all_relevant_ports(port, command)
                self.console_log(f"🔌 Cleaning up ports: {all_ports}", 'info')
                killed_processes = self.port_manager.clean_ports(all_ports)
                
                if killed_processes:
                    self.console_log(f"🧹 Cleaned up processes: {', '.join(killed_processes)}", 'info')
            
            # Try to terminate the main process gracefully
            if process.poll() is None:  # Process is still running
                process.terminate()
                try:
                    process.wait(timeout=5)
                    self.console_log(f"✅ {app_name} terminated gracefully", 'info')
                except subprocess.TimeoutExpired:
                    process.kill()
                    self.console_log(f"🔥 {app_name} force killed", 'warning')
            else:
                self.console_log(f"ℹ️ {app_name} was already stopped", 'info')
            
            # Remove from running processes
            del self.running_processes[app_id]
            return True
            
        except Exception as e:
            self.console_log(f"❌ Error stopping {app_name}: {str(e)}", 'error')
            return False
    
    def _monitor_output(self, app_id, process):
        """Monitor process output and log it"""
        if app_id not in self.running_processes:
            return
        
        app_name = self.running_processes[app_id]['name']
        
        try:
            for line in iter(process.stdout.readline, ''):
                if line:
                    clean_line = line.strip()
                    if clean_line:
                        self.console_log(f"[{app_name}] {clean_line}", 'output')
                
                # Check if process is still running
                if process.poll() is not None:
                    break
            
            # Process has ended
            return_code = process.poll()
            if return_code != 0:
                self.console_log(f"⚠️ {app_name} exited with code {return_code}", 'warning')
            else:
                self.console_log(f"ℹ️ {app_name} exited normally", 'info')
            
            # Clean up from running processes if still there
            if app_id in self.running_processes:
                del self.running_processes[app_id]
                
        except Exception as e:
            self.console_log(f"❌ Error monitoring {app_name}: {str(e)}", 'error')
    
    def get_process_status(self, app_id):
        """Get status of a process"""
        if app_id not in self.running_processes:
            return 'stopped'
        
        process = self.running_processes[app_id]['process']
        if process.poll() is None:
            return 'running'
        else:
            # Process has ended, clean up
            del self.running_processes[app_id]
            return 'stopped'
    
    def stop_all_processes(self, sequential=True):
        """Stop all running processes
        
        Args:
            sequential (bool): If True, stop processes one by one. If False, stop all at once.
        """
        app_ids = list(self.running_processes.keys())
        stopped_count = 0
        
        if sequential:
            # Stop processes one by one
            for i, app_id in enumerate(app_ids, 1):
                if app_id in self.running_processes:  # Check if still exists
                    app_name = self.running_processes[app_id]['name']
                    self.console_log(f"🔄 Stopping {app_name} ({i}/{len(app_ids)})...", 'info')
                    
                    if self.stop_process(app_id):
                        stopped_count += 1
                        self.console_log(f"✅ {app_name} stopped successfully", 'success')
                    else:
                        self.console_log(f"❌ Failed to stop {app_name}", 'error')
                    
                    # Small delay between stops
                    if i < len(app_ids):  # Don't delay after the last one
                        time.sleep(1)
        else:
            # Original behavior - stop all at once
            for app_id in app_ids:
                if self.stop_process(app_id):
                    stopped_count += 1
        
        return stopped_count
    
    def get_running_processes_info(self):
        """Get information about all running processes"""
        info = {}
        for app_id, process_info in self.running_processes.items():
            process = process_info['process']
            if process.poll() is None:  # Still running
                info[app_id] = {
                    'name': process_info['name'],
                    'pid': process.pid,
                    'start_time': process_info['start_time'],
                    'port': process_info['port'],
                    'uptime': time.time() - process_info['start_time']
                }
        return info
