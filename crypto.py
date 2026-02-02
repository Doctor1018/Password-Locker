"""
Encryption Module
Handles all encryption and decryption operations for secure data storage.
Uses AES-256 encryption with PBKDF2 key derivation.
"""

import os
import hashlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend


class CryptoManager:
    """Handles encryption and decryption operations."""
    
    # Constants for encryption
    SALT_SIZE = 32  # 256 bits
    KEY_SIZE = 32   # 256 bits for AES-256
    IV_SIZE = 16    # 128 bits for AES
    ITERATIONS = 100000  # PBKDF2 iterations
    
    def __init__(self, config_path=None):
        """
        Initialize the crypto manager.
        
        Args:
            config_path: Path to store salt file. If None, uses current directory.
        """
        if config_path is None:
            self.config_path = Path.cwd() / ".vault" / "config"
        else:
            self.config_path = Path(config_path)
        
        self.salt_file = self.config_path / "salt.key"
    
    def generate_salt(self):
        """
        Generate a random salt for key derivation.
        
        Returns:
            bytes: Random salt.
        """
        return os.urandom(self.SALT_SIZE)
    
    def save_salt(self, salt):
        """
        Save salt to file.
        
        Args:
            salt: Salt bytes to save.
        """
        self.config_path.mkdir(parents=True, exist_ok=True)
        with open(self.salt_file, 'wb') as f:
            f.write(salt)
    
    def load_salt(self):
        """
        Load salt from file. If file doesn't exist, generate and save new salt.
        
        Returns:
            bytes: Salt for key derivation.
        """
        if self.salt_file.exists():
            with open(self.salt_file, 'rb') as f:
                return f.read()
        else:
            # Generate new salt
            salt = self.generate_salt()
            self.save_salt(salt)
            return salt
    
    def derive_key(self, password, salt=None):
        """
        Derive an AES key from password using PBKDF2.
        
        Args:
            password: User password (string).
            salt: Optional salt bytes. If None, loads from file.
        
        Returns:
            bytes: Derived AES key.
        """
        if salt is None:
            salt = self.load_salt()
        
        # Convert password to bytes
        if isinstance(password, str):
            password = password.encode('utf-8')
        
        # Use PBKDF2 to derive key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=self.KEY_SIZE,
            salt=salt,
            iterations=self.ITERATIONS,
            backend=default_backend()
        )
        
        key = kdf.derive(password)
        return key
    
    def encrypt_file(self, source_path, dest_vault_path, key, delete_source=True):
        """
        Encrypt a file and save it to the vault.
        
        Args:
            source_path: Path to the file to encrypt (string or Path).
            dest_vault_path: Destination path in vault (string or Path).
            key: AES encryption key (bytes).
            delete_source: If True, securely delete the source file after encryption (default: True).
        
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            source_path = Path(source_path)
            dest_vault_path = Path(dest_vault_path)
            
            # Read source file
            with open(source_path, 'rb') as f:
                plaintext = f.read()
            
            # Generate random IV (Initialization Vector)
            iv = os.urandom(self.IV_SIZE)
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.CFB(iv),
                backend=default_backend()
            )
            encryptor = cipher.encryptor()
            
            # Encrypt data
            ciphertext = encryptor.update(plaintext) + encryptor.finalize()
            
            # Ensure destination directory exists
            dest_vault_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write IV + ciphertext to file
            with open(dest_vault_path, 'wb') as f:
                f.write(iv)  # Write IV first
                f.write(ciphertext)  # Then encrypted data
                f.flush()  # Ensure data is written to OS buffer
                try:
                    os.fsync(f.fileno())  # Force OS to write buffer to disk
                except (OSError, AttributeError) as e:
                    # fsync might fail on some file systems (network drives, FAT32)
                    print(f"Warning: fsync failed (non-critical): {e}")
                    pass
            
            print(f"Encrypted: {source_path.name} -> {dest_vault_path}")
            
            # Securely delete the source file if requested
            if delete_source:
                try:
                    # Overwrite the file with random data before deletion (more secure)
                    file_size = source_path.stat().st_size
                    with open(source_path, 'wb') as f:
                        f.write(os.urandom(file_size))
                    
                    # Delete the file
                    source_path.unlink()
                    print(f"Securely deleted original file: {source_path}")
                except Exception as e:
                    print(f"Warning: Could not delete source file: {e}")
                    # Don't fail the whole operation if deletion fails
            
            return True
            
        except Exception as e:
            print(f"Error encrypting file: {e}")
            return False
    
    def decrypt_file(self, vault_path, dest_temp_path, key):
        """
        Decrypt a file from the vault and save it to temp folder.
        
        Args:
            vault_path: Path to encrypted file in vault (string or Path).
            dest_temp_path: Destination path in temp folder (string or Path).
            key: AES decryption key (bytes).
        
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            vault_path = Path(vault_path)
            dest_temp_path = Path(dest_temp_path)
            
            # Read encrypted file
            with open(vault_path, 'rb') as f:
                iv = f.read(self.IV_SIZE)  # Read IV first
                ciphertext = f.read()  # Read encrypted data
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.CFB(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            
            # Decrypt data
            plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            
            # Ensure destination directory exists
            dest_temp_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write decrypted data to temp file
            with open(dest_temp_path, 'wb') as f:
                f.write(plaintext)
                f.flush()  # Ensure data is written to OS buffer
                try:
                    os.fsync(f.fileno())  # Force OS to write buffer to disk
                except (OSError, AttributeError) as e:
                    # fsync might fail on some file systems (network drives, FAT32)
                    print(f"Warning: fsync failed (non-critical): {e}")
                    pass
            
            print(f"Decrypted: {vault_path.name} -> {dest_temp_path}")
            return True
            
        except Exception as e:
            print(f"Error decrypting file: {e}")
            return False
    
    def encrypt_data(self, data, key):
        """
        Encrypt raw data (bytes or string).
        
        Args:
            data: Data to encrypt (bytes or string).
            key: AES encryption key (bytes).
        
        Returns:
            bytes: IV + encrypted data, or None if error.
        """
        try:
            if isinstance(data, str):
                data = data.encode('utf-8')
            
            # Generate random IV
            iv = os.urandom(self.IV_SIZE)
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.CFB(iv),
                backend=default_backend()
            )
            encryptor = cipher.encryptor()
            
            # Encrypt
            ciphertext = encryptor.update(data) + encryptor.finalize()
            
            # Return IV + ciphertext
            return iv + ciphertext
            
        except Exception as e:
            print(f"Error encrypting data: {e}")
            return None
    
    def decrypt_data(self, encrypted_data, key):
        """
        Decrypt raw data.
        
        Args:
            encrypted_data: IV + encrypted data (bytes).
            key: AES decryption key (bytes).
        
        Returns:
            bytes: Decrypted data, or None if error.
        """
        try:
            # Extract IV and ciphertext
            iv = encrypted_data[:self.IV_SIZE]
            ciphertext = encrypted_data[self.IV_SIZE:]
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.CFB(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            
            # Decrypt
            plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            
            return plaintext
            
        except Exception as e:
            print(f"Error decrypting data: {e}")
            return None


# Example usage
if __name__ == "__main__":
    # Create crypto manager
    crypto = CryptoManager()
    
    # Derive key from password
    password = "MySecurePassword123"
    key = crypto.derive_key(password)
    
    print(f"Derived key (hex): {key.hex()[:32]}...")

