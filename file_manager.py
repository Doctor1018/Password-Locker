"""
File Manager Module
Handles USB folder structure initialization, hiding folders, and cleanup operations.
"""

import os
import shutil
import ctypes
from pathlib import Path


class FileManager:
    """Manages the USB drive folder structure and file operations."""
    
    def __init__(self, usb_root=None):
        """
        Initialize the file manager.
        
        Args:
            usb_root: Root directory of the USB drive. If None, uses current directory.
        """
        if usb_root is None:
            self.usb_root = Path.cwd()
        else:
            self.usb_root = Path(usb_root)
        
        self.vault_path = self.usb_root / ".vault"
        self.data_path = self.vault_path / "data"
        self.config_path = self.vault_path / "config"
        self.logs_path = self.vault_path / "logs"
        self.temp_path = self.usb_root / "temp"
    
    def init_usb(self):
        """
        Initialize the USB drive structure.
        Creates .vault folder and all subdirectories if they don't exist.
        
        Returns:
            bool: True if initialization successful, False otherwise.
        """
        try:
            # Create main vault directory
            if not self.vault_path.exists():
                self.vault_path.mkdir(parents=True, exist_ok=True)
                print(f"Created vault directory: {self.vault_path}")
            
            # Create subdirectories
            self.data_path.mkdir(parents=True, exist_ok=True)
            self.config_path.mkdir(parents=True, exist_ok=True)
            self.logs_path.mkdir(parents=True, exist_ok=True)
            
            # Create temp directory (will be cleaned on exit)
            self.temp_path.mkdir(parents=True, exist_ok=True)
            
            # Hide the vault folder on Windows
            if os.name == 'nt':  # Windows
                self.hide_folder(str(self.vault_path))
            
            print("USB drive structure initialized successfully.")
            return True
            
        except Exception as e:
            print(f"Error initializing USB structure: {e}")
            return False
    
    def hide_folder(self, path):
        """
        Hide a folder using Windows API (sets Hidden + System attributes).
        This makes the folder less visible and harder to delete accidentally.
        
        Args:
            path: Path to the folder to hide (string or Path object).
        
        Returns:
            bool: True if successful, False otherwise.
        """
        if os.name != 'nt':
            # Not Windows, can't use this method
            print("hide_folder() only works on Windows")
            return False
        
        try:
            path_str = str(path)
            
            # Windows file attributes
            FILE_ATTRIBUTE_HIDDEN = 0x02
            FILE_ATTRIBUTE_SYSTEM = 0x04
            
            # Get current attributes
            attrs = ctypes.windll.kernel32.GetFileAttributesW(path_str)
            
            if attrs == -1:
                print(f"Could not get attributes for {path_str}")
                return False
            
            # Set Hidden + System attributes
            new_attrs = attrs | FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM
            
            # Apply new attributes
            result = ctypes.windll.kernel32.SetFileAttributesW(path_str, new_attrs)
            
            if result:
                print(f"Successfully hid folder: {path_str}")
                return True
            else:
                print(f"Failed to set attributes for {path_str}")
                return False
                
        except Exception as e:
            print(f"Error hiding folder: {e}")
            return False
    
    def clean_temp(self):
        """
        Aggressively delete the temp folder to ensure no unencrypted data remains.
        This should be called when the application exits or user logs out.
        
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            if self.temp_path.exists():
                # Remove all files and subdirectories
                shutil.rmtree(self.temp_path, ignore_errors=False)
                print(f"Cleaned temp folder: {self.temp_path}")
                
                # Recreate empty temp folder
                self.temp_path.mkdir(parents=True, exist_ok=True)
                
                return True
            else:
                print("Temp folder does not exist, nothing to clean.")
                return True
                
        except Exception as e:
            print(f"Error cleaning temp folder: {e}")
            return False
    
    def get_vault_data_path(self, filename):
        """
        Get the full path for a file in the encrypted vault data folder.
        
        Args:
            filename: Name of the file.
        
        Returns:
            Path: Full path to the file in vault/data.
        """
        return self.data_path / filename
    
    def get_temp_path(self, filename):
        """
        Get the full path for a file in the temp folder.
        
        Args:
            filename: Name of the file.
        
        Returns:
            Path: Full path to the file in temp folder.
        """
        return self.temp_path / filename


# Example usage
if __name__ == "__main__":
    # Initialize file manager
    fm = FileManager()
    
    # Initialize USB structure
    fm.init_usb()
    
    # Clean temp folder
    fm.clean_temp()
