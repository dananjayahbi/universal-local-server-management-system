"""
Web App Runner
Handles the execution and management of web applications.
"""

import subprocess
import os
import threading
import logging
from pathlib import Path
from typing import Optional, Callable
from PySide6.QtCore import QObject, Signal, QThread, QTimer
from models.webapp import WebApp, AppStatus
from utils.port_manager import PortManager

logger = logging.getLogger(__name__)


class AppRunnerThread(QThread):
    """
    Thread for running web applications without blocking the UI.
    """
    
    # Signals
    output_received = Signal(str)  # stdout output
    error_received = Signal(str)   # stderr output
    started = Signal(int)          # process started with PID
    finished = Signal(int)         # process finished with exit code
    
    def __init__(self, webapp: WebApp, parent: Optional[QObject] = None):
        """
        Initialize the runner thread.
        
        Args:
            webapp: WebApp instance to run
            parent: Parent QObject
        """
        super().__init__(parent)
        self.webapp = webapp
        self.process: Optional[subprocess.Popen] = None
        self._should_stop = False
    
    def run(self):
        """Run the web application."""
        try:
            # Change to the app's root directory
            original_cwd = os.getcwd()
            os.chdir(self.webapp.root_directory)
            
            logger.info(f"Starting {self.webapp.name} in {self.webapp.root_directory}")
            logger.info(f"Command: {self.webapp.run_command}")
            
            # Start the process
            self.process = subprocess.Popen(
                self.webapp.run_command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Emit started signal with PID
            self.started.emit(self.process.pid)
            
            # Read output in real-time
            while self.process.poll() is None and not self._should_stop:
                try:
                    # Read stdout
                    output = self.process.stdout.readline()
                    if output:
                        self.output_received.emit(output.strip())
                    
                    # Read stderr
                    error = self.process.stderr.readline()
                    if error:
                        self.error_received.emit(error.strip())
                        
                except Exception as e:
                    logger.error(f"Error reading process output: {e}")
                    break
            
            # Get final return code
            if self.process:
                return_code = self.process.poll()
                if return_code is None:
                    # Process is still running, terminate it
                    self.process.terminate()
                    self.process.wait(timeout=5)
                    return_code = self.process.returncode
                
                self.finished.emit(return_code or 0)
            
        except Exception as e:
            logger.error(f"Error running {self.webapp.name}: {e}")
            self.error_received.emit(f"Failed to start application: {e}")
            self.finished.emit(-1)
        
        finally:
            # Restore original working directory
            try:
                os.chdir(original_cwd)
            except Exception:
                pass
    
    def stop(self):
        """Stop the running process."""
        self._should_stop = True
        if self.process and self.process.poll() is None:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            except Exception as e:
                logger.error(f"Error stopping process: {e}")


class WebAppRunner(QObject):
    """
    Manages the execution of web applications.
    """
    
    # Signals
    app_started = Signal(WebApp)
    app_stopped = Signal(WebApp)
    app_error = Signal(WebApp, str)
    output_received = Signal(WebApp, str)
    status_changed = Signal(WebApp, AppStatus)
    
    def __init__(self, parent: Optional[QObject] = None):
        """
        Initialize the web app runner.
        
        Args:
            parent: Parent QObject
        """
        super().__init__(parent)
        self.running_apps = {}  # app_id -> AppRunnerThread
        self.stopping_apps = set()  # app_ids currently being stopped
        self.port_manager = PortManager()
    
    def start_app(self, webapp: WebApp) -> bool:
        """
        Start a web application.
        
        Args:
            webapp: WebApp instance to start
            
        Returns:
            True if started successfully, False otherwise
        """
        if webapp.app_id in self.running_apps:
            logger.warning(f"App {webapp.name} is already running")
            return False
        
        # Validate app configuration
        is_valid, error_msg = webapp.validate()
        if not is_valid:
            self.app_error.emit(webapp, error_msg)
            return False
        
        # Check and clear port if necessary
        logger.info(f"Checking port {webapp.assigned_port} for {webapp.name}")
        
        if not self.port_manager.is_port_available(webapp.assigned_port):
            logger.warning(f"Port {webapp.assigned_port} is in use, attempting to clear...")
            success, message = self.port_manager.clear_port(webapp.assigned_port)
            
            if not success:
                error_msg = f"Cannot clear port {webapp.assigned_port}: {message}"
                self.app_error.emit(webapp, error_msg)
                return False
            
            logger.info(message)
        
        # Update status to starting
        webapp.status = AppStatus.STARTING
        self.status_changed.emit(webapp, webapp.status)
        
        # Create and start runner thread
        runner_thread = AppRunnerThread(webapp)
        
        # Connect signals
        runner_thread.output_received.connect(
            lambda output: self.output_received.emit(webapp, output)
        )
        runner_thread.error_received.connect(
            lambda error: self.output_received.emit(webapp, f"ERROR: {error}")
        )
        runner_thread.started.connect(
            lambda pid: self._on_app_started(webapp, pid)
        )
        runner_thread.finished.connect(
            lambda exit_code: self._on_app_finished(webapp, exit_code)
        )
        
        # Store and start the thread
        self.running_apps[webapp.app_id] = runner_thread
        runner_thread.start()
        
        return True
    
    def stop_app(self, webapp: WebApp) -> bool:
        """
        Stop a running web application.
        
        Args:
            webapp: WebApp instance to stop
            
        Returns:
            True if stopped successfully, False otherwise
        """
        # Check if already stopping
        if webapp.app_id in self.stopping_apps:
            logger.warning(f"App {webapp.name} is already being stopped")
            return False
        
        # Add to stopping set
        self.stopping_apps.add(webapp.app_id)
        
        try:
            # Check if it's a running app we started
            if webapp.app_id in self.running_apps:
                runner_thread = self.running_apps[webapp.app_id]
                
                # Stop the thread first
                runner_thread.stop()
                
                # Wait for thread to finish completely
                if not runner_thread.wait(5000):  # 5 second timeout
                    logger.warning(f"Thread for {webapp.name} did not finish gracefully, forcing termination")
                    runner_thread.terminate()
                    if not runner_thread.wait(2000):  # Give 2 more seconds for forced termination
                        logger.error(f"Could not terminate thread for {webapp.name}")
                        return False
                
                # Only proceed with cleanup if thread is actually finished
                if runner_thread.isFinished():
                    # Safely disconnect all signals to prevent issues during cleanup
                    try:
                        runner_thread.started.disconnect()
                    except:
                        pass
                    try:
                        runner_thread.finished.disconnect()
                    except:
                        pass
                    try:
                        runner_thread.output_received.disconnect()
                    except:
                        pass
                    try:
                        runner_thread.error_received.disconnect()
                    except:
                        pass
                    
                    # Remove from running apps only after thread is completely done
                    del self.running_apps[webapp.app_id]
                    
                    # Update status
                    webapp.status = AppStatus.STOPPED
                    webapp.process_id = None
                    self.status_changed.emit(webapp, webapp.status)
                    self.app_stopped.emit(webapp)
                    
                    logger.info(f"Stopped {webapp.name}")
                    return True
                else:
                    logger.error(f"Thread for {webapp.name} is still running, cannot clean up safely")
                    return False
            
            # Check if it's an adopted process with a PID
            elif webapp.process_id is not None:
                logger.info(f"Stopping adopted process {webapp.name} with PID {webapp.process_id}")
                
                # Use enhanced instant kill method to kill ALL processes on the port
                success, message = self.port_manager.instant_kill_port(webapp.assigned_port)
                
                if success:
                    logger.info(f"Successfully stopped {webapp.name}: {message}")
                    webapp.status = AppStatus.STOPPED
                    webapp.process_id = None
                    self.status_changed.emit(webapp, webapp.status)
                    self.app_stopped.emit(webapp)
                    return True
                else:
                    logger.error(f"Failed to stop {webapp.name}: {message}")
                    return False
            
            else:
                logger.warning(f"App {webapp.name} is not running")
                return False
        
        finally:
            # Always remove from stopping set
            self.stopping_apps.discard(webapp.app_id)
    
    def is_app_running(self, webapp: WebApp) -> bool:
        """
        Check if an app is currently running.
        
        Args:
            webapp: WebApp instance to check
            
        Returns:
            True if running, False otherwise
        """
        # Check if it's in our running apps (started by us)
        if webapp.app_id in self.running_apps:
            return True
        
        # Check if it has an adopted PID and use real status
        if webapp.process_id is not None:
            real_status = webapp.get_real_status()
            return real_status == AppStatus.RUNNING
        
        return False
    
    def _on_app_started(self, webapp: WebApp, pid: int):
        """
        Handle app started event.
        
        Args:
            webapp: WebApp that started
            pid: Process ID
        """
        webapp.status = AppStatus.RUNNING
        webapp.process_id = pid
        self.status_changed.emit(webapp, webapp.status)
        self.app_started.emit(webapp)
        
        logger.info(f"Started {webapp.name} with PID {pid} on port {webapp.assigned_port}")
        
        # Also log detailed port information for debugging
        from utils.port_manager import PortManager
        if not PortManager.is_port_available(webapp.assigned_port):
            actual_pid = PortManager.get_process_using_port(webapp.assigned_port)
            logger.info(f"Port {webapp.assigned_port} is now in use by PID {actual_pid}")
        else:
            logger.warning(f"Port {webapp.assigned_port} appears to still be available after starting {webapp.name}")
    
    def _on_app_finished(self, webapp: WebApp, exit_code: int):
        """
        Handle app finished event.
        
        Args:
            webapp: WebApp that finished
            exit_code: Exit code of the process
        """
        # Remove from running apps
        if webapp.app_id in self.running_apps:
            del self.running_apps[webapp.app_id]
        
        # Update status
        if exit_code == 0:
            webapp.status = AppStatus.STOPPED
        else:
            webapp.status = AppStatus.ERROR
            
        webapp.process_id = None
        self.status_changed.emit(webapp, webapp.status)
        
        if exit_code == 0:
            self.app_stopped.emit(webapp)
            logger.info(f"{webapp.name} stopped normally")
        else:
            error_msg = f"Process exited with code {exit_code}"
            self.app_error.emit(webapp, error_msg)
            logger.error(f"{webapp.name} stopped with error: {error_msg}")
    
    def stop_all_apps(self):
        """Stop all running applications."""
        apps_to_stop = list(self.running_apps.keys())
        
        # Stop all threads first
        for app_id in apps_to_stop:
            if app_id in self.running_apps:
                runner_thread = self.running_apps[app_id]
                runner_thread.stop()
        
        # Wait for all threads to finish and clean them up properly
        for app_id in apps_to_stop:
            if app_id in self.running_apps:
                runner_thread = self.running_apps[app_id]
                
                # Wait for thread to finish
                if not runner_thread.wait(3000):
                    logger.warning(f"Thread for app {app_id} did not finish gracefully, forcing termination")
                    runner_thread.terminate()
                    runner_thread.wait(1000)
                
                # Disconnect signals safely
                try:
                    runner_thread.started.disconnect()
                    runner_thread.finished.disconnect()
                    runner_thread.output_received.disconnect()
                    runner_thread.error_received.disconnect()
                except:
                    pass
        
        self.running_apps.clear()
        logger.info("Stopped all running applications")
