"""
Port Management Utilities
Handles port checking and process termination on Windows.
"""

import subprocess
import re
from typing import List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class PortManager:
    """Manages port availability and process termination."""
    
    @staticmethod
    def is_port_available(port: int) -> bool:
        """
        Check if a port is available (not in use).
        
        Args:
            port: Port number to check
            
        Returns:
            True if port is available, False otherwise
        """
        try:
            # Use netstat to check if port is in use
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Look for the port in the output
            port_pattern = f":{port} "
            return port_pattern not in result.stdout
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error checking port {port}: {e}")
            return False
    
    @staticmethod
    def get_process_using_port(port: int) -> Optional[int]:
        """
        Get the PID of the process using a specific port.
        
        Args:
            port: Port number to check
            
        Returns:
            PID of the process using the port, or None if not found
        """
        try:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse netstat output to find PID
            lines = result.stdout.split('\n')
            for line in lines:
                if f":{port} " in line:
                    # Extract PID from the end of the line
                    parts = line.split()
                    if len(parts) >= 5:
                        try:
                            pid = int(parts[-1])
                            return pid
                        except ValueError:
                            continue
            
            return None
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error finding process for port {port}: {e}")
            return None
    
    @staticmethod
    def get_all_processes_using_port(port: int) -> List[int]:
        """
        Get ALL PIDs of processes using a specific port.
        
        Args:
            port: Port number to check
            
        Returns:
            List of PIDs using the port
        """
        pids = []
        try:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse netstat output to find all PIDs
            lines = result.stdout.split('\n')
            for line in lines:
                if f":{port} " in line:
                    # Extract PID from the end of the line
                    parts = line.split()
                    if len(parts) >= 5:
                        try:
                            pid = int(parts[-1])
                            if pid not in pids:  # Avoid duplicates
                                pids.append(pid)
                        except ValueError:
                            continue
            
            return pids
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error finding processes for port {port}: {e}")
            return []
    
    @staticmethod
    def kill_process_by_pid(pid: int) -> bool:
        """
        Kill a process by its PID.
        
        Args:
            pid: Process ID to kill
            
        Returns:
            True if process was killed successfully, False otherwise
        """
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True,
                check=True
            )
            logger.info(f"Successfully killed process with PID {pid}")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error killing process {pid}: {e}")
            return False
    
    @staticmethod
    def clear_port(port: int) -> Tuple[bool, str]:
        """
        Clear a port by killing the process using it.
        
        Args:
            port: Port number to clear
            
        Returns:
            Tuple of (success, message)
        """
        if PortManager.is_port_available(port):
            return True, f"Port {port} is already available"
        
        pid = PortManager.get_process_using_port(port)
        if pid is None:
            return False, f"Could not find process using port {port}"
        
        if PortManager.kill_process_by_pid(pid):
            return True, f"Successfully cleared port {port} (killed PID {pid})"
        else:
            return False, f"Failed to kill process {pid} using port {port}"
    
    @staticmethod
    def get_all_listening_ports() -> List[Tuple[int, int]]:
        """
        Get all listening ports and their associated PIDs.
        
        Returns:
            List of tuples (port, pid)
        """
        ports = []
        try:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                check=True
            )
            
            lines = result.stdout.split('\n')
            for line in lines:
                if "LISTENING" in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        # Extract port from address:port format
                        address_port = parts[1]
                        if ':' in address_port:
                            port_str = address_port.split(':')[-1]
                            try:
                                port = int(port_str)
                                pid = int(parts[-1])
                                ports.append((port, pid))
                            except ValueError:
                                continue
            
            return ports
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error getting listening ports: {e}")
            return []
    
    @staticmethod
    def clear_multiple_ports(ports: List[int]) -> List[Tuple[int, bool, str]]:
        """
        Clear multiple ports by killing processes using them.
        
        Args:
            ports: List of port numbers to clear
            
        Returns:
            List of tuples (port, success, message)
        """
        results = []
        
        for port in ports:
            try:
                success, message = PortManager.clear_port(port)
                results.append((port, success, message))
                
                # Small delay to prevent overwhelming the system
                import time
                time.sleep(0.1)
                
            except Exception as e:
                error_msg = f"Exception clearing port {port}: {e}"
                logger.error(error_msg)
                results.append((port, False, error_msg))
        
        return results

    @staticmethod
    def instant_kill_port(port: int) -> Tuple[bool, str]:
        """
        Instantly kill ALL processes using a port with direct Windows commands.
        Uses 'netstat -ano | findstr :[port]' and 'taskkill /PID <PID> /F'.
        
        Args:
            port: Port number to clear
            
        Returns:
            Tuple of (success, message)
        """
        try:
            # Step 1: Find ALL processes using the port
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5
            )
            
            # Step 2: Find ALL lines with our port and collect PIDs
            lines = result.stdout.split('\n')
            pids = set()  # Use set to avoid duplicates
            
            for line in lines:
                if f":{port} " in line:  # Match both LISTENING and ESTABLISHED
                    parts = line.split()
                    if len(parts) >= 5:
                        try:
                            pid = int(parts[-1])
                            pids.add(pid)
                        except ValueError:
                            continue
            
            if not pids:
                return True, f"Port {port} is not in use"
            
            # Step 3: Kill ALL processes using the port
            killed_pids = []
            failed_pids = []
            
            for pid in pids:
                try:
                    result = subprocess.run(
                        ["taskkill", "/PID", str(pid), "/F"],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    
                    if result.returncode == 0:
                        killed_pids.append(pid)
                        logger.info(f"Instantly killed PID {pid} using port {port}")
                    else:
                        failed_pids.append(pid)
                        error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                        logger.error(f"Failed to kill PID {pid}: {error_msg}")
                        
                except Exception as e:
                    failed_pids.append(pid)
                    logger.error(f"Exception killing PID {pid}: {e}")
            
            # Return success if we killed at least one process
            if killed_pids:
                message = f"Successfully killed process(es) {killed_pids}"
                if failed_pids:
                    message += f", failed to kill {failed_pids}"
                return True, message
            else:
                return False, f"Failed to kill any processes using port {port}: {failed_pids}"
                
        except subprocess.TimeoutExpired:
            return False, "Command timed out"
        except subprocess.CalledProcessError as e:
            return False, f"Command failed: {e}"
        except Exception as e:
            return False, f"Error: {e}"
