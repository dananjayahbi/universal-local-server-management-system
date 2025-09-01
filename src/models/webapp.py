"""
WebApp Model
Represents a web application with all its configuration.
"""

import json
from typing import Optional, Dict, Any
from pathlib import Path
from enum import Enum


class AppStatus(Enum):
    """Enumeration for web app status."""
    STOPPED = "stopped"
    RUNNING = "running"
    ERROR = "error"
    STARTING = "starting"


class WebApp:
    """
    Represents a web application with its configuration and status.
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        root_directory: str,
        run_command: str,
        assigned_port: int,
        app_id: Optional[str] = None
    ):
        """
        Initialize a WebApp instance.
        
        Args:
            name: Display name of the web app
            description: Brief description of the app
            root_directory: Path to the app's root directory
            run_command: Command to run the app
            assigned_port: Port number for the app
            app_id: Unique identifier (auto-generated if None)
        """
        self.app_id = app_id or self._generate_id()
        self.name = name
        self.description = description
        self.root_directory = Path(root_directory)
        self.run_command = run_command
        self.assigned_port = assigned_port
        self.status = AppStatus.STOPPED
        self.process_id: Optional[int] = None
        
    def _generate_id(self) -> str:
        """Generate a unique ID for the app."""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert WebApp to dictionary for serialization.
        
        Returns:
            Dictionary representation of the WebApp
        """
        return {
            "app_id": self.app_id,
            "name": self.name,
            "description": self.description,
            "root_directory": str(self.root_directory),
            "run_command": self.run_command,
            "assigned_port": self.assigned_port,
            "status": self.status.value
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'WebApp':
        """
        Create WebApp instance from dictionary.
        
        Args:
            data: Dictionary containing WebApp data
            
        Returns:
            WebApp instance
        """
        app = cls(
            name=data["name"],
            description=data["description"],
            root_directory=data["root_directory"],
            run_command=data["run_command"],
            assigned_port=data["assigned_port"],
            app_id=data.get("app_id")
        )
        app.status = AppStatus(data.get("status", "stopped"))
        return app
    
    def validate(self) -> tuple[bool, str]:
        """
        Validate the WebApp configuration.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not self.name.strip():
            return False, "App name cannot be empty"
        
        if not self.root_directory.exists():
            return False, f"Root directory does not exist: {self.root_directory}"
        
        if not self.run_command.strip():
            return False, "Run command cannot be empty"
        
        if not (1 <= self.assigned_port <= 65535):
            return False, "Port must be between 1 and 65535"
        
        return True, ""
    
    def get_real_status(self) -> 'AppStatus':
        """
        Get the real status by checking port availability and process status.
        Handles PID adoption more carefully to prevent mismatches.
        
        Returns:
            Actual AppStatus based on port checking
        """
        from utils.port_manager import PortManager
        import logging
        
        logger = logging.getLogger(__name__)
        
        try:
            # Check if port is available
            port_available = PortManager.is_port_available(self.assigned_port)
            
            if port_available:
                # Port is available, app is not running
                # Clear any stored process_id since nothing is running
                if self.process_id is not None:
                    self.process_id = None
                return AppStatus.STOPPED
            else:
                # Port is in use
                pids = PortManager.get_all_processes_using_port(self.assigned_port)
                
                if not pids:
                    # Port claimed to be in use but no PIDs found
                    logger.warning(f"Port {self.assigned_port} in use but no PID found for {self.name}")
                    self.process_id = None
                    return AppStatus.ERROR
                
                # If we have a stored process_id, check if it's still valid
                if self.process_id:
                    if self.process_id in pids:
                        # Our tracked process is still using the port
                        return AppStatus.RUNNING
                    else:
                        # Our tracked process is no longer using the port
                        # This means it died and something else took the port
                        logger.warning(f"PID mismatch for {self.name}: expected {self.process_id}, got {pids}")
                        
                        # Clear our old PID and adopt the first one we find
                        self.process_id = pids[0]
                        logger.info(f"Adopted external PID {self.process_id} for {self.name}")
                        return AppStatus.RUNNING
                else:
                    # We don't have a stored PID, but port is in use
                    # Adopt the first process as ours
                    self.process_id = pids[0]
                    logger.info(f"Adopted external PID {self.process_id} for {self.name}")
                    return AppStatus.RUNNING
                    
        except Exception as e:
            # Error checking status
            logger.error(f"Error checking status for {self.name}: {e}")
            return AppStatus.ERROR
    
    def update_status_from_port(self) -> bool:
        """
        Update the stored status based on actual port checking.
        
        Returns:
            True if status changed, False otherwise
        """
        old_status = self.status
        new_status = self.get_real_status()
        
        if old_status != new_status:
            self.status = new_status
            
            # Clear process_id if not running
            if new_status in [AppStatus.STOPPED, AppStatus.ERROR]:
                self.process_id = None
                
            return True
        
        return False
    
    def __str__(self) -> str:
        """String representation of the WebApp."""
        return f"WebApp(name='{self.name}', port={self.assigned_port}, status={self.status.value})"
    
    def __repr__(self) -> str:
        """Detailed string representation of the WebApp."""
        return (f"WebApp(id='{self.app_id}', name='{self.name}', "
                f"port={self.assigned_port}, status={self.status.value})")
