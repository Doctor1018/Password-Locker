"""
Virtual File Browser Module
Manages the virtual file system for pendrive protection mode.
Provides organized folder structure and seamless file access.
"""

import json
import os
from pathlib import Path
from datetime import datetime
import uuid


class FileManifest:
    """Manages the encrypted file manifest (folder structure and file metadata)."""
    
    def __init__(self, manifest_path):
        """
        Initialize file manifest.
        
        Args:
            manifest_path: Path to manifest.enc file
        """
        self.manifest_path = Path(manifest_path)
        self.data = {
            "version": "1.0",
            "created": datetime.now().isoformat(),
            "folders": {},
            "files": {}
        }
    
    def load(self, crypto_manager, key):
        """
        Load and decrypt manifest.
        
        Args:
            crypto_manager: CryptoManager instance
            key: Decryption key
        
        Returns:
            bool: True if successful
        """
        try:
            if self.manifest_path.exists():
                # Read encrypted manifest
                with open(self.manifest_path, 'rb') as f:
                    encrypted_data = f.read()
                
                # Decrypt
                decrypted = crypto_manager.decrypt_data(encrypted_data, key)
                if decrypted:
                    self.data = json.loads(decrypted.decode('utf-8'))
                    return True
            return False
        except Exception as e:
            print(f"Error loading manifest: {e}")
            return False
    
    def save(self, crypto_manager, key):
        """
        Encrypt and save manifest.
        
        Args:
            crypto_manager: CryptoManager instance
            key: Encryption key
        
        Returns:
            bool: True if successful
        """
        try:
            # Convert to JSON
            json_data = json.dumps(self.data, indent=2)
            
            # Encrypt
            encrypted = crypto_manager.encrypt_data(json_data, key)
            if encrypted:
                # Save to file
                self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.manifest_path, 'wb') as f:
                    f.write(encrypted)
                return True
            return False
        except Exception as e:
            print(f"Error saving manifest: {e}")
            return False
    
    def add_file(self, file_id, file_name, folder_path, file_size):
        """
        Add a file to the manifest.
        
        Args:
            file_id: Unique file ID (UUID)
            file_name: Original filename
            folder_path: Folder path (e.g., "Documents/Work")
            file_size: File size in bytes
        """
        # Ensure folder structure exists
        if folder_path not in self.data["folders"]:
            self.data["folders"][folder_path] = []
        
        # Add file metadata
        self.data["files"][file_id] = {
            "name": file_name,
            "folder": folder_path,
            "size": file_size,
            "added": datetime.now().isoformat(),
            "modified": datetime.now().isoformat()
        }
        
        # Add to folder
        self.data["folders"][folder_path].append(file_id)
    
    def remove_file(self, file_id):
        """Remove a file from the manifest."""
        if file_id in self.data["files"]:
            folder = self.data["files"][file_id]["folder"]
            if folder in self.data["folders"]:
                self.data["folders"][folder].remove(file_id)
            del self.data["files"][file_id]
    
    def get_folders(self):
        """Get list of all folders."""
        return list(self.data["folders"].keys())
    
    def get_files_in_folder(self, folder_path):
        """Get all files in a specific folder."""
        if folder_path in self.data["folders"]:
            file_ids = self.data["folders"][folder_path]
            return [(fid, self.data["files"][fid]) for fid in file_ids]
        return []
    
    def get_file_info(self, file_id):
        """Get file metadata."""
        return self.data["files"].get(file_id)


class VirtualFileBrowser:
    """Virtual file browser for pendrive protection mode."""
    
    def __init__(self, vault_path, crypto_manager):
        """
        Initialize virtual file browser.
        
        Args:
            vault_path: Path to .vault directory
            crypto_manager: CryptoManager instance
        """
        self.vault_path = Path(vault_path)
        self.data_path = self.vault_path / "files" / "data"
        self.manifest_path = self.vault_path / "files" / "manifest.enc"
        self.crypto_manager = crypto_manager
        self.manifest = FileManifest(self.manifest_path)
        self.current_key = None
        
        # Ensure directories exist
        self.data_path.mkdir(parents=True, exist_ok=True)
    
    def unlock(self, key):
        """
        Unlock the virtual file system.
        
        Args:
            key: Decryption key
        
        Returns:
            bool: True if successful
        """
        self.current_key = key
        return self.manifest.load(self.crypto_manager, key)
    
    def lock(self):
        """Lock the virtual file system."""
        self.current_key = None
    
    def add_file(self, source_path, folder_path="Root", delete_source=True):
        """
        Add a file to the virtual file system.
        
        Args:
            source_path: Path to source file
            folder_path: Virtual folder (e.g., "Documents/Work")
            delete_source: Delete source after encryption
        
        Returns:
            bool: True if successful
        """
        try:
            source_path = Path(source_path)
            
            # Get file size BEFORE encryption (file will be deleted!)
            file_size = source_path.stat().st_size
            
            # Generate unique ID for the file
            file_id = str(uuid.uuid4())
            
            # Encrypted file path
            encrypted_path = self.data_path / f"{file_id}.enc"
            
            # Encrypt file
            if self.crypto_manager.encrypt_file(source_path, encrypted_path, self.current_key, delete_source):
                # Add to manifest
                self.manifest.add_file(
                    file_id=file_id,
                    file_name=source_path.name,
                    folder_path=folder_path,
                    file_size=file_size  # Use size from BEFORE deletion
                )
                
                # Save manifest
                self.manifest.save(self.crypto_manager, self.current_key)
                print(f"✅ Successfully added: {source_path.name}")
                return True
            else:
                print(f"❌ Failed to encrypt: {source_path.name}")
                return False
            
        except Exception as e:
            print(f"Error adding file: {e}")
            return False
    
    def add_folder(self, folder_path, delete_source=True, progress_callback=None):
        """
        Add an entire folder to the vault as a single encrypted package.
        The folder is first compressed into a ZIP file, then encrypted.
        
        Args:
            folder_path: Path to folder
            delete_source: Delete original folder after encryption
            progress_callback: Optional callback(stage, message)
        
        Returns:
            bool: True if successful
        """
        import zipfile
        import shutil
        import tempfile
        
        try:
            folder_path = Path(folder_path)
            folder_name = folder_path.name
            
            if progress_callback:
                progress_callback("zip", f"Compressing {folder_name}...")
            
            # Create a temporary ZIP file
            temp_dir = tempfile.mkdtemp()
            zip_path = Path(temp_dir) / f"{folder_name}.zip"
            
            # Count files for progress
            all_files = list(folder_path.rglob("*"))
            files = [f for f in all_files if f.is_file()]
            
            # Create ZIP file
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for i, file_path in enumerate(files):
                    # Add to ZIP with relative path
                    arcname = file_path.relative_to(folder_path.parent)
                    zipf.write(file_path, arcname)
                    
                    if progress_callback:
                        progress_callback("zip", f"Compressing: {file_path.name} ({i+1}/{len(files)})")
            
            if progress_callback:
                progress_callback("encrypt", f"Encrypting {folder_name}.zip...")
            
            # Get ZIP file size
            zip_size = zip_path.stat().st_size
            
            # Generate unique ID
            file_id = str(uuid.uuid4())
            
            # Encrypt the ZIP file
            encrypted_path = self.data_path / f"{file_id}.enc"
            
            if self.crypto_manager.encrypt_file(zip_path, encrypted_path, self.current_key, delete_source=True):
                # Add to manifest (mark as folder package - no emoji to avoid Windows issues)
                self.manifest.add_file(
                    file_id=file_id,
                    file_name=f"[FOLDER] {folder_name}.zip",  # Use text marker instead of emoji
                    folder_path="Folders",  # Special folder for folder packages
                    file_size=zip_size
                )
                
                # Save manifest
                self.manifest.save(self.crypto_manager, self.current_key)
                
                # Delete original folder if requested
                if delete_source:
                    if progress_callback:
                        progress_callback("cleanup", f"Removing original folder...")
                    shutil.rmtree(folder_path)
                
                # Cleanup temp directory
                shutil.rmtree(temp_dir, ignore_errors=True)
                
                print(f"✅ Successfully added folder: {folder_name}")
                return True
            else:
                shutil.rmtree(temp_dir, ignore_errors=True)
                print(f"❌ Failed to encrypt folder: {folder_name}")
                return False
                
        except Exception as e:
            print(f"Error adding folder: {e}")
            return False
    
    def open_file(self, file_id, temp_path):
        """
        Decrypt and open a file from the virtual file system.
        
        Args:
            file_id: File ID
            temp_path: Path to decrypt to
        
        Returns:
            bool: True if successful
        """
        try:
            # Get file info
            file_info = self.manifest.get_file_info(file_id)
            if not file_info:
                return False
            
            # Encrypted file path
            encrypted_path = self.data_path / f"{file_id}.enc"
            
            # Decrypt
            decrypted_path = Path(temp_path) / file_info["name"]
            return self.crypto_manager.decrypt_file(encrypted_path, decrypted_path, self.current_key)
            
        except Exception as e:
            print(f"Error opening file: {e}")
            return False
    
    def delete_file(self, file_id):
        """
        Delete a file from the virtual file system.
        
        Args:
            file_id: File ID
        
        Returns:
            bool: True if successful
        """
        try:
            # Delete encrypted file
            encrypted_path = self.data_path / f"{file_id}.enc"
            if encrypted_path.exists():
                encrypted_path.unlink()
            
            # Remove from manifest
            self.manifest.remove_file(file_id)
            
            # Save manifest
            self.manifest.save(self.crypto_manager, self.current_key)
            return True
            
        except Exception as e:
            print(f"Error deleting file: {e}")
            return False
    
    def export_file(self, file_id, export_path):
        """
        Export (decrypt and copy) a file to PC.
        For folder packages (ZIP), extracts the contents.
        
        Args:
            file_id: File ID
            export_path: Destination path on PC
        
        Returns:
            bool: True if successful
        """
        import zipfile
        
        try:
            # Get file info
            file_info = self.manifest.get_file_info(file_id)
            if not file_info:
                return False
            
            # Encrypted file path
            encrypted_path = self.data_path / f"{file_id}.enc"
            
            # Clean filename - remove [FOLDER] prefix if present
            filename = file_info["name"]
            is_folder_package = filename.startswith("[FOLDER] ")
            if is_folder_package:
                filename = filename.replace("[FOLDER] ", "")
            
            # Decrypt to export location
            final_path = Path(export_path) / filename
            
            if self.crypto_manager.decrypt_file(encrypted_path, final_path, self.current_key):
                # If it's a folder package ZIP, extract it
                if is_folder_package and filename.endswith(".zip"):
                    try:
                        # Extract ZIP
                        extract_dir = Path(export_path)
                        with zipfile.ZipFile(final_path, 'r') as zipf:
                            zipf.extractall(extract_dir)
                        
                        # Delete the ZIP file after extraction
                        final_path.unlink()
                        print(f"✅ Extracted folder to: {export_path}")
                    except Exception as e:
                        print(f"⚠️ ZIP extraction failed: {e}")
                        # Keep the ZIP file if extraction fails
                
                return True
            return False
            
        except Exception as e:
            print(f"Error exporting file: {e}")
            return False
    
    def import_directory(self, directory_path, folder_name="Root", progress_callback=None):
        """
        Import an entire directory into the vault.
        
        Args:
            directory_path: Path to directory
            folder_name: Virtual folder name
            progress_callback: Optional callback(current, total, filename)
        
        Returns:
            tuple: (success_count, total_count)
        """
        directory_path = Path(directory_path)
        files = list(directory_path.rglob("*"))
        files = [f for f in files if f.is_file()]
        
        success_count = 0
        total_count = len(files)
        
        for i, file_path in enumerate(files):
            # Calculate relative folder path
            rel_path = file_path.relative_to(directory_path).parent
            virtual_folder = f"{folder_name}/{rel_path}" if str(rel_path) != "." else folder_name
            
            # Progress callback
            if progress_callback:
                progress_callback(i + 1, total_count, file_path.name)
            
            # Add file
            if self.add_file(file_path, virtual_folder, delete_source=False):
                success_count += 1
        
        return success_count, total_count
    
    def get_folder_tree(self):
        """
        Get the folder tree structure.
        
        Returns:
            dict: Folder tree with file counts and sizes
        """
        folders = {}
        for folder_path in self.manifest.get_folders():
            files = self.manifest.get_files_in_folder(folder_path)
            total_size = sum(f[1]["size"] for f in files)
            folders[folder_path] = {
                "file_count": len(files),
                "total_size": total_size,
                "files": files
            }
        return folders


# Example usage
if __name__ == "__main__":
    from crypto import CryptoManager
    
    crypto = CryptoManager()
    password = "test123"
    key = crypto.derive_key(password)
    
    browser = VirtualFileBrowser(".vault", crypto)
    browser.unlock(key)
    
    print("Virtual file browser initialized successfully!")
