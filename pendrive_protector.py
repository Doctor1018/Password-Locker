"""
Pendrive Protector Module
Handles initialization and protection of entire USB pendrives.
"""

import os
import shutil
from pathlib import Path
from virtual_browser import VirtualFileBrowser


class PendriveProtector:
    """Manages full pendrive protection setup and operations."""
    
    def __init__(self, drive_path, file_manager, crypto_manager):
        """
        Initialize pendrive protector.
        
        Args:
            drive_path: Root path of the USB drive
            file_manager: FileManager instance
            crypto_manager: CryptoManager instance
        """
        self.drive_path = Path(drive_path)
        self.file_manager = file_manager
        self.crypto_manager = crypto_manager
        self.vault_root = file_manager.vault_path  # Single source of truth for vault path
        self.virtual_browser = VirtualFileBrowser(
            file_manager.vault_path,
            crypto_manager
        )
    
    def is_protected(self):
        """
        Check if the pendrive is already protected.
        
        Returns:
            bool: True if protected (vault exists)
        """
        return self.file_manager.vault_path.exists()
    
    def scan_existing_files(self, exclude_patterns=None):
        """
        Scan for existing files on the pendrive (before protection).
        
        Args:
            exclude_patterns: List of patterns to exclude (e.g., ['.vault', '*.exe'])
        
        Returns:
            list: List of (path, size) tuples
        """
        if exclude_patterns is None:
            exclude_patterns = [
                '.vault', 
                '*.py',      # Don't encrypt Python source files
                '*.exe',     # Don't encrypt executables
                '*.dll',     # Don't encrypt DLLs  
                'autorun.inf',
                'README.txt',
                '__pycache__',
                'requirements.txt'
            ]
        
        files = []
        for item in self.drive_path.rglob("*"):
            if item.is_file():
                # Check if should be excluded
                skip = False
                for pattern in exclude_patterns:
                    if pattern.startswith('*.'):
                        # Extension match
                        if item.suffix == pattern[1:]:
                            skip = True
                            break
                    elif pattern in str(item):
                        skip = True
                        break
                
                if not skip:
                    try:
                        size = item.stat().st_size
                        files.append((item, size))
                    except:
                        pass
        
        return files
    
    def setup_protection(self, password, encrypt_existing=True, progress_callback=None):
        """
        Set up full pendrive protection.
        
        Args:
            password: Master password
            encrypt_existing: Whether to encrypt existing files
            progress_callback: Optional callback(current, total, message)
        
        Returns:
            dict: Results with success status and statistics
        """
        results = {
            "success": False,
            "files_found": 0,
            "files_encrypted": 0,
            "errors": []
        }
        
        try:
            # 1. Initialize vault structure
            if progress_callback:
                progress_callback(1, 5, "Creating vault structure...")
            
            self.file_manager.init_usb()
            
            # 2. Derive encryption key
            if progress_callback:
                progress_callback(2, 5, "Deriving encryption key...")
            
            key = self.crypto_manager.derive_key(password)
            self.virtual_browser.unlock(key)
            
            # 3. Scan existing files
            if encrypt_existing:
                if progress_callback:
                    progress_callback(3, 5, "Scanning existing files...")
                
                existing_files = self.scan_existing_files()
                results["files_found"] = len(existing_files)
                
                # 4. Encrypt existing files
                if existing_files:
                    if progress_callback:
                        progress_callback(4, 5, f"Encrypting {len(existing_files)} files...")
                    
                    for i, (file_path, size) in enumerate(existing_files):
                        try:
                            # Determine folder structure
                            rel_path = file_path.relative_to(self.drive_path)
                            folder = str(rel_path.parent) if rel_path.parent != Path('.') else "Root"
                            
                            # Progress update
                            if progress_callback:
                                progress_callback(
                                    4, 5,
                                    f"Encrypting {file_path.name} ({i+1}/{len(existing_files)})"
                                )
                            
                            # Add to vault
                            if self.virtual_browser.add_file(file_path, folder, delete_source=True):
                                results["files_encrypted"] += 1
                            else:
                                results["errors"].append(f"Failed to encrypt: {file_path.name}")
                                
                        except Exception as e:
                            results["errors"].append(f"Error with {file_path.name}: {str(e)}")
            
            # 5. Create autorun.inf (optional)
            if progress_callback:
                progress_callback(5, 5, "Finalizing setup...")
            
            self.create_autorun_inf()
            
            # 6. Create README
            self.create_readme()
            
            results["success"] = True
            
        except Exception as e:
            results["errors"].append(f"Setup failed: {str(e)}")
        
        return results
    
    def create_autorun_inf(self):
        """Create autorun.inf file for auto-launch (may not work on modern Windows)."""
        autorun_path = self.drive_path / "autorun.inf"
        try:
            with open(autorun_path, 'w') as f:
                f.write("[autorun]\n")
                f.write("icon=SecureVault.exe\n")
                f.write("label=Secure USB Vault\n")
                f.write("action=Unlock Drive\n")
                f.write("open=SecureVault.exe\n")
            print("Created autorun.inf")
        except Exception as e:
            print(f"Note: Could not create autorun.inf: {e}")
    
    def create_readme(self):
        """Create README file with instructions."""
        readme_path = self.drive_path / "README.txt"
        try:
            with open(readme_path, 'w') as f:
                f.write("=" * 50 + "\n")
                f.write("  SECURE USB VAULT - PROTECTED DRIVE\n")
                f.write("=" * 50 + "\n\n")
                f.write("This USB drive is protected with encryption.\n\n")
                f.write("TO ACCESS FILES:\n")
                f.write("1. Double-click SecureVault.exe\n")
                f.write("2. Enter your password\n")
                f.write("3. Browse and use your files\n\n")
                f.write("SECURITY:\n")
                f.write("- All files are encrypted with AES-256\n")
                f.write("- Password is required for access\n")
                f.write("- AI monitors for suspicious access\n\n")
                f.write("DO NOT:\n")
                f.write("- Delete the .vault folder\n")
                f.write("- Forget your password (no recovery!)\n")
                f.write("- Share your password\n\n")
                f.write("For support: [Your Contact]\n")
            print("Created README.txt")
        except Exception as e:
            print(f"Note: Could not create README.txt: {e}")
    
    def get_drive_stats(self):
        """
        Get statistics about the protected drive.
        
        Returns:
            dict: Drive statistics
        """
        if not self.virtual_browser.current_key:
            return {"error": "Drive not unlocked"}
        
        folder_tree = self.virtual_browser.get_folder_tree()
        
        total_files = sum(f["file_count"] for f in folder_tree.values())
        total_size = sum(f["total_size"] for f in folder_tree.values())
        
        return {
            "total_files": total_files,
            "total_size": total_size,
            "folder_count": len(folder_tree),
            "folders": folder_tree
        }


# Example usage
if __name__ == "__main__":
    from file_manager import FileManager
    from crypto import CryptoManager
    
    # Initialize components
    drive_path = "."  # Current directory (would be USB drive root)
    file_manager = FileManager(drive_path)
    crypto_manager = CryptoManager()
    
    # Create protector
    protector = PendriveProtector(drive_path, file_manager, crypto_manager)
    
    # Check if already protected
    if protector.is_protected():
        print("Drive is already protected!")
    else:
        print("Drive is not protected. Ready for setup.")
        
        # Example: Scan for files
        files = protector.scan_existing_files()
        print(f"Found {len(files)} files to protect")
