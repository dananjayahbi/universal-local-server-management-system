"""
Data Storage Manager
Handles saving and loading web app configurations.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from models.webapp import WebApp

logger = logging.getLogger(__name__)


class DataManager:
    """
    Manages persistence of web app configurations using JSON files.
    """
    
    def __init__(self, data_directory: Path):
        """
        Initialize the data manager.
        
        Args:
            data_directory: Directory to store data files
        """
        self.data_directory = Path(data_directory)
        self.apps_file = self.data_directory / "webapps.json"
        self.config_file = self.data_directory / "config.json"
        
        # Ensure data directory exists
        self.data_directory.mkdir(exist_ok=True)
        
        # Initialize files if they don't exist
        self._initialize_files()
    
    def _initialize_files(self):
        """Initialize data files with default content if they don't exist."""
        if not self.apps_file.exists():
            self._save_json(self.apps_file, {"apps": []})
            logger.info("Created new webapps.json file")
        
        if not self.config_file.exists():
            default_config = {
                "version": "1.0.0",
                "last_updated": None,
                "preferences": {
                    "auto_save": True,
                    "confirm_port_kill": True,
                    "max_log_lines": 1000
                }
            }
            self._save_json(self.config_file, default_config)
            logger.info("Created new config.json file")
    
    def _save_json(self, file_path: Path, data: Dict[str, Any]) -> bool:
        """
        Save data to a JSON file.
        
        Args:
            file_path: Path to save the file
            data: Data to save
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            logger.error(f"Error saving {file_path}: {e}")
            return False
    
    def _load_json(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """
        Load data from a JSON file.
        
        Args:
            file_path: Path to load the file from
            
        Returns:
            Loaded data or None if failed
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            return None
    
    def save_webapps(self, webapps: List[WebApp]) -> bool:
        """
        Save a list of web apps to the data file.
        
        Args:
            webapps: List of WebApp instances to save
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            apps_data = {
                "apps": [app.to_dict() for app in webapps],
                "count": len(webapps),
                "last_saved": self._get_current_timestamp()
            }
            
            success = self._save_json(self.apps_file, apps_data)
            if success:
                logger.info(f"Saved {len(webapps)} web apps to {self.apps_file}")
            return success
            
        except Exception as e:
            logger.error(f"Error saving web apps: {e}")
            return False
    
    def load_webapps(self) -> List[WebApp]:
        """
        Load web apps from the data file.
        
        Returns:
            List of WebApp instances
        """
        webapps = []
        
        try:
            data = self._load_json(self.apps_file)
            if not data or "apps" not in data:
                logger.warning("No web apps data found")
                return webapps
            
            for app_data in data["apps"]:
                try:
                    webapp = WebApp.from_dict(app_data)
                    webapps.append(webapp)
                except Exception as e:
                    logger.error(f"Error loading web app {app_data.get('name', 'unknown')}: {e}")
                    continue
            
            logger.info(f"Loaded {len(webapps)} web apps from {self.apps_file}")
            return webapps
            
        except Exception as e:
            logger.error(f"Error loading web apps: {e}")
            return webapps
    
    def save_webapp(self, webapp: WebApp) -> bool:
        """
        Save a single web app (add or update).
        
        Args:
            webapp: WebApp instance to save
            
        Returns:
            True if saved successfully, False otherwise
        """
        webapps = self.load_webapps()
        
        # Find existing app with same ID
        existing_index = -1
        for i, existing_app in enumerate(webapps):
            if existing_app.app_id == webapp.app_id:
                existing_index = i
                break
        
        # Update existing or add new
        if existing_index >= 0:
            webapps[existing_index] = webapp
            logger.info(f"Updated web app: {webapp.name}")
        else:
            webapps.append(webapp)
            logger.info(f"Added new web app: {webapp.name}")
        
        return self.save_webapps(webapps)
    
    def delete_webapp(self, app_id: str) -> bool:
        """
        Delete a web app by its ID.
        
        Args:
            app_id: ID of the app to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        webapps = self.load_webapps()
        
        # Find and remove the app
        original_count = len(webapps)
        webapps = [app for app in webapps if app.app_id != app_id]
        
        if len(webapps) < original_count:
            success = self.save_webapps(webapps)
            if success:
                logger.info(f"Deleted web app with ID: {app_id}")
            return success
        else:
            logger.warning(f"Web app with ID {app_id} not found for deletion")
            return False
    
    def get_webapp_by_id(self, app_id: str) -> Optional[WebApp]:
        """
        Get a web app by its ID.
        
        Args:
            app_id: ID of the app to find
            
        Returns:
            WebApp instance or None if not found
        """
        webapps = self.load_webapps()
        for webapp in webapps:
            if webapp.app_id == app_id:
                return webapp
        return None
    
    def save_config(self, config: Dict[str, Any]) -> bool:
        """
        Save application configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            True if saved successfully, False otherwise
        """
        config["last_updated"] = self._get_current_timestamp()
        return self._save_json(self.config_file, config)
    
    def load_config(self) -> Dict[str, Any]:
        """
        Load application configuration.
        
        Returns:
            Configuration dictionary
        """
        config = self._load_json(self.config_file)
        if not config:
            return {
                "version": "1.0.0",
                "preferences": {
                    "auto_save": True,
                    "confirm_port_kill": True,
                    "max_log_lines": 1000
                }
            }
        return config
    
    def backup_data(self, backup_path: Optional[Path] = None) -> bool:
        """
        Create a backup of all data files.
        
        Args:
            backup_path: Path for backup (optional)
            
        Returns:
            True if backup created successfully, False otherwise
        """
        try:
            if backup_path is None:
                timestamp = self._get_current_timestamp().replace(":", "-")
                backup_path = self.data_directory / f"backup_{timestamp}"
            
            backup_path = Path(backup_path)
            backup_path.mkdir(exist_ok=True)
            
            # Copy data files
            import shutil
            shutil.copy2(self.apps_file, backup_path / "webapps.json")
            shutil.copy2(self.config_file, backup_path / "config.json")
            
            logger.info(f"Created backup at {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating backup: {e}")
            return False
    
    @staticmethod
    def _get_current_timestamp() -> str:
        """Get current timestamp as ISO format string."""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_data_directory(self) -> Path:
        """Get the data directory path."""
        return self.data_directory
    
    def get_apps_count(self) -> int:
        """Get the total number of saved apps."""
        webapps = self.load_webapps()
        return len(webapps)
