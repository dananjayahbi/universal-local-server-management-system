"""
Status Checker Utility
Handles real-time status checking for web applications.
"""

import logging
from typing import List, Dict, Tuple
from PySide6.QtCore import QObject, QTimer, Signal
from models.webapp import WebApp, AppStatus
from utils.port_manager import PortManager

logger = logging.getLogger(__name__)


class StatusChecker(QObject):
    """
    Utility class for checking and updating web application statuses.
    """
    
    # Signal emitted when statuses are updated
    statuses_updated = Signal(list)  # List of updated WebApps
    pid_adopted = Signal(object, int)  # WebApp, PID - when a PID is adopted
    
    def __init__(self, parent=None):
        """
        Initialize the status checker.
        
        Args:
            parent: Parent QObject
        """
        super().__init__(parent)
        self.port_manager = PortManager()
        
        # Timer for periodic status checking
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.check_all_statuses)
        self.status_timer.setSingleShot(False)
        
        self.webapps: List[WebApp] = []
        self.is_checking = False
    
    def set_webapps(self, webapps: List[WebApp]):
        """
        Set the list of web apps to monitor.
        
        Args:
            webapps: List of WebApp instances
        """
        self.webapps = webapps
    
    def start_monitoring(self, interval_ms: int = 5000):
        """
        Start periodic status monitoring.
        
        Args:
            interval_ms: Check interval in milliseconds (default: 5 seconds)
        """
        if not self.status_timer.isActive():
            self.status_timer.start(interval_ms)
            logger.info(f"Started status monitoring with {interval_ms}ms interval")
    
    def stop_monitoring(self):
        """Stop periodic status monitoring."""
        if self.status_timer.isActive():
            self.status_timer.stop()
            logger.info("Stopped status monitoring")
    
    def check_all_statuses(self) -> List[WebApp]:
        """
        Check the status of all web applications.
        
        Returns:
            List of WebApps that had status changes
        """
        if self.is_checking or not self.webapps:
            return []

        self.is_checking = True
        updated_apps = []

        try:
            for webapp in self.webapps:
                old_status = webapp.status
                old_pid = webapp.process_id
                
                # Use the get_real_status method which handles PID adoption
                new_status = webapp.get_real_status()
                
                # Check if status changed
                if old_status != new_status:
                    webapp.status = new_status
                    updated_apps.append(webapp)
                    logger.info(f"Status changed for {webapp.name}: {old_status.value} -> {new_status.value}")
                
                # Check if PID was adopted
                if old_pid != webapp.process_id and webapp.process_id is not None:
                    logger.info(f"PID adopted for {webapp.name}: {old_pid} -> {webapp.process_id}")
                    # Emit signal so main window can save the data
                    self.pid_adopted.emit(webapp, webapp.process_id)
            
            if updated_apps:
                self.statuses_updated.emit(updated_apps)
            
        except Exception as e:
            logger.error(f"Error checking statuses: {e}")
        
        finally:
            self.is_checking = False
        
        return updated_apps
    
    def _check_webapp_status(self, webapp: WebApp, port_to_pid: Dict[int, int]) -> AppStatus:
        """
        Check the status of a single web application.
        
        Args:
            webapp: WebApp to check
            port_to_pid: Dictionary mapping ports to PIDs
            
        Returns:
            Current AppStatus
        """
        try:
            port = webapp.assigned_port
            
            if port not in port_to_pid:
                # Port is not in use
                return AppStatus.STOPPED
            
            # Port is in use
            current_pid = port_to_pid[port]
            
            if webapp.process_id and current_pid == webapp.process_id:
                # Our process is using the port
                return AppStatus.RUNNING
            else:
                # Different process is using the port
                # This could mean our process died and another took the port
                # or there's a conflict
                return AppStatus.ERROR
            
        except Exception as e:
            logger.error(f"Error checking status for {webapp.name}: {e}")
            return AppStatus.ERROR
    
    def check_single_webapp(self, webapp: WebApp) -> AppStatus:
        """
        Check the status of a single web application immediately.
        
        Args:
            webapp: WebApp to check
            
        Returns:
            Current AppStatus
        """
        try:
            old_status = webapp.status
            new_status = webapp.get_real_status()
            
            # Debug logging
            logger.info(f"Status check for {webapp.name}: Port {webapp.assigned_port}, "
                       f"PID: {webapp.process_id}, Old: {old_status.value}, New: {new_status.value}")
            
            if old_status != new_status:
                webapp.status = new_status
                
                # Clear process_id if not running
                if new_status in [AppStatus.STOPPED, AppStatus.ERROR]:
                    webapp.process_id = None
                
                logger.info(f"Status updated for {webapp.name}: {old_status.value} -> {new_status.value}")
            
            return new_status
            
        except Exception as e:
            logger.error(f"Error checking status for {webapp.name}: {e}")
            return AppStatus.ERROR
    
    def force_status_refresh(self):
        """Force an immediate status refresh for all apps."""
        if not self.is_checking:
            self.check_all_statuses()
    
    def get_summary(self) -> Dict[str, int]:
        """
        Get a summary of current app statuses.
        
        Returns:
            Dictionary with status counts
        """
        summary = {
            "total": len(self.webapps),
            "running": 0,
            "stopped": 0,
            "error": 0,
            "starting": 0
        }
        
        for webapp in self.webapps:
            if webapp.status == AppStatus.RUNNING:
                summary["running"] += 1
            elif webapp.status == AppStatus.STOPPED:
                summary["stopped"] += 1
            elif webapp.status == AppStatus.ERROR:
                summary["error"] += 1
            elif webapp.status == AppStatus.STARTING:
                summary["starting"] += 1
        
        return summary
