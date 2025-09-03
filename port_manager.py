#!/usr/bin/env python3
"""
Port Utilities Module
Handles port detection, validation, and cleanup operations
"""

import re
import psutil
import time
import subprocess
import socket


class PortManager:
    """Manages port-related operations for web applications"""
    
    def __init__(self, console_logger=None):
        self.console_log = console_logger or self._default_logger
    
    def _default_logger(self, message, tag='info'):
        """Default logger that prints to console"""
        print(f"[{tag.upper()}] {message}")
    
    def extract_ports_from_command(self, command):
        """Extract port numbers from command string"""
        ports = []
        
        # Common port patterns in commands
        patterns = [
            r'-p\s+(\d+)',           # -p 3000
            r'--port\s+(\d+)',       # --port 3000
            r'-p(\d+)',              # -p3000
            r'--port=(\d+)',         # --port=3000
            r':(\d+)',               # :3000
            r'PORT\s*=\s*(\d+)',     # PORT=3000
            r'port\s*=\s*(\d+)',     # port=3000
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, command, re.IGNORECASE)
            ports.extend([int(match) for match in matches])
        
        # Remove duplicates and filter valid port range
        ports = list(set([p for p in ports if 1 <= p <= 65535]))
        return sorted(ports)
    
    def is_port_in_use(self, port):
        """Check if a port is currently in use using multiple methods"""
        try:
            # Method 1: psutil - check process connections
            for proc in psutil.process_iter():
                try:
                    connections = proc.connections()
                    for conn in connections:
                        if hasattr(conn, 'laddr') and conn.laddr.port == port:
                            return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Method 2: Try to bind to the port temporarily
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(('localhost', port))
                    return False  # Port is free
                except OSError:
                    return True  # Port is in use
                    
        except Exception:
            return False
    
    def kill_process_on_port(self, port):
        """Kill any process running on the specified port using multiple methods"""
        killed_processes = []
        try:
            self.console_log(f"🔍 Aggressively checking for processes on port {port}...", 'info')
            
            # Method 1: psutil-based killing
            for proc in psutil.process_iter():
                try:
                    connections = proc.connections()
                    for conn in connections:
                        if hasattr(conn, 'laddr') and conn.laddr.port == port:
                            proc_name = proc.name()
                            proc_pid = proc.pid
                            
                            self.console_log(f"🎯 Found process {proc_name} (PID: {proc_pid}) on port {port}", 'warning')
                            
                            # Try to terminate gracefully first
                            try:
                                proc.terminate()
                                proc.wait(timeout=5)  # Increased timeout
                                self.console_log(f"✅ Gracefully terminated {proc_name} (PID: {proc_pid})", 'info')
                            except psutil.TimeoutExpired:
                                # Force kill if graceful termination fails
                                try:
                                    proc.kill()
                                    proc.wait(timeout=3)  # Wait for kill to complete
                                    self.console_log(f"🔥 Force killed {proc_name} (PID: {proc_pid})", 'warning')
                                except psutil.TimeoutExpired:
                                    self.console_log(f"⚠️ Failed to kill {proc_name} (PID: {proc_pid}) - may require manual intervention", 'error')
                                    continue
                            except psutil.NoSuchProcess:
                                # Process already gone
                                self.console_log(f"✅ Process {proc_name} (PID: {proc_pid}) already terminated", 'info')
                            
                            killed_processes.append(f"{proc_name} (PID: {proc_pid})")
                            break
                            
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                except Exception as e:
                    self.console_log(f"⚠️ Error checking process: {str(e)}", 'warning')
                    continue
            
            # Method 2: System command backup (Windows-specific)
            if not killed_processes:
                try:
                    self.console_log(f"🔧 Using system commands to find processes on port {port}...", 'info')
                    
                    # Use netstat to find processes on the port
                    result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        lines = result.stdout.split('\n')
                        for line in lines:
                            if f':{port}' in line and 'LISTENING' in line:
                                parts = line.split()
                                if len(parts) >= 5:
                                    pid = parts[-1]
                                    if pid.isdigit():
                                        self.console_log(f"🎯 Found process PID {pid} on port {port} via netstat", 'warning')
                                        
                                        # Kill using taskkill
                                        kill_result = subprocess.run(['taskkill', '/PID', pid, '/F'], 
                                                                   capture_output=True, text=True, timeout=10)
                                        if kill_result.returncode == 0:
                                            self.console_log(f"🔥 Force killed process PID {pid} via taskkill", 'warning')
                                            killed_processes.append(f"Process (PID: {pid})")
                                        else:
                                            self.console_log(f"⚠️ Failed to kill PID {pid}: {kill_result.stderr}", 'error')
                
                except Exception as e:
                    self.console_log(f"⚠️ System command backup failed: {str(e)}", 'warning')
            
            if killed_processes:
                self.console_log(f"🧹 Cleaned up {len(killed_processes)} process(es) on port {port}", 'info')
                
                # Wait longer for the port to be fully released
                self.console_log(f"⏳ Waiting for port {port} to be fully released...", 'info')
                time.sleep(5)
                
                # Verify port is now free
                if self.is_port_in_use(port):
                    self.console_log(f"⚠️ Port {port} still appears to be in use after cleanup", 'warning')
                else:
                    self.console_log(f"✅ Port {port} is now free", 'info')
                
                return killed_processes
            else:
                self.console_log(f"✅ Port {port} is free", 'info')
                return []
                
        except Exception as e:
            self.console_log(f"❌ Error during port cleanup: {str(e)}", 'error')
            return []
    
    def clean_ports(self, ports):
        """Clean multiple ports and return summary - ALWAYS force clean even if port appears free"""
        all_killed = []
        
        for port in ports:
            self.console_log(f"🔧 Force cleaning port {port} (regardless of detection)...", 'info')
            
            # ALWAYS attempt to kill processes on the port, even if is_port_in_use says it's free
            # This is because port detection can be unreliable, especially with Node.js processes
            killed = self.kill_process_on_port(port)
            all_killed.extend(killed)
            
            if killed:
                # Wait longer for processes to fully terminate
                self.console_log(f"⏳ Waiting for port {port} cleanup to complete...", 'info')
                time.sleep(5)
                
                # Verify port is free with multiple retries
                max_retries = 5
                for retry in range(max_retries):
                    if not self.is_port_in_use(port):
                        self.console_log(f"✅ Port {port} is now free", 'info')
                        break
                    elif retry < max_retries - 1:
                        self.console_log(f"🔄 Port {port} still in use, waiting... (retry {retry + 1}/{max_retries})", 'warning')
                        time.sleep(3)
                    else:
                        self.console_log(f"❌ Port {port} still in use after {max_retries} attempts", 'error')
                        # Don't raise exception, just log and continue
                        self.console_log(f"⚠️ Continuing anyway - the new process might override the port", 'warning')
            else:
                # Even if no processes were found, do a final verification
                if self.is_port_in_use(port):
                    self.console_log(f"⚠️ Port {port} appears in use but no processes found. System-level issue possible.", 'warning')
                else:
                    self.console_log(f"✅ Port {port} confirmed free", 'info')
        
        return all_killed
    
    def validate_port_configuration(self, configured_port, command):
        """Validate that configured port matches command ports"""
        command_ports = self.extract_ports_from_command(command)
        
        if command_ports:
            self.console_log(f"🔍 Detected ports in command: {command_ports}", 'info')
            if configured_port not in command_ports:
                self.console_log(f"⚠️ Warning: Configured port {configured_port} differs from command ports {command_ports}", 'warning')
                return False, command_ports
        
        return True, command_ports
    
    def get_all_relevant_ports(self, configured_port, command):
        """Get all ports that should be managed for an app"""
        command_ports = self.extract_ports_from_command(command)
        all_ports = [configured_port] + command_ports
        return list(set(all_ports))  # Remove duplicates
