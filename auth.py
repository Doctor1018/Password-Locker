"""
Authentication Module
Handles user authentication, password management, and login attempts tracking.
Uses SHA-256 for password hashing.
"""

import os
import hashlib
import json
from pathlib import Path
from datetime import datetime


class AuthManager:
    """Manages user authentication and password verification."""
    
    def __init__(self, config_path=None):
        """
        Initialize the authentication manager.
        
        Args:
            config_path: Path to store password hash file. If None, uses current directory.
        """
        if config_path is None:
            self.config_path = Path.cwd() / ".vault" / "config"
        else:
            self.config_path = Path(config_path)
        
        self.password_file = self.config_path / "password.hash"
        self.logs_path = Path.cwd() / ".vault" / "logs"
        self.access_log = self.logs_path / "access.log"
        
        # Ensure directories exist
        self.config_path.mkdir(parents=True, exist_ok=True)
        self.logs_path.mkdir(parents=True, exist_ok=True)
    
    def hash_password(self, password, salt=None):
        """
        Hash a password using SHA-256 with salt.
        
        Args:
            password: Password to hash (string).
            salt: Optional salt (bytes). If None, generates new salt.
        
        Returns:
            tuple: (hash_hex, salt_hex) - both as hex strings.
        """
        if salt is None:
            salt = os.urandom(32)  # Generate 256-bit salt
        
        # Convert password to bytes
        if isinstance(password, str):
            password = password.encode('utf-8')
        
        # Hash password with salt using SHA-256
        hash_obj = hashlib.sha256(salt + password)
        password_hash = hash_obj.digest()
        
        return password_hash.hex(), salt.hex()
    
    def is_first_time(self):
        """
        Check if this is the first time using the application.
        
        Returns:
            bool: True if no password file exists, False otherwise.
        """
        return not self.password_file.exists()
    
    def set_password(self, password):
        """
        Set a new password (for first-time setup).
        
        Args:
            password: Password to set (string).
        
        Returns:
            bool: True if successful, False otherwise.
        """
        try:
            # Hash the password
            password_hash, salt = self.hash_password(password)
            
            # Save hash and salt to file
            password_data = {
                'hash': password_hash,
                'salt': salt,
                'created': datetime.now().isoformat()
            }
            
            with open(self.password_file, 'w') as f:
                json.dump(password_data, f)
            
            print("Password set successfully.")
            self.log_access("PASSWORD_SET", success=True)
            return True
            
        except Exception as e:
            print(f"Error setting password: {e}")
            return False
    
    def verify_password(self, password):
        """
        Verify a password against the stored hash.
        
        Args:
            password: Password to verify (string).
        
        Returns:
            bool: True if password matches, False otherwise.
        """
        try:
            # Check if password file exists
            if not self.password_file.exists():
                print("No password set. Please set up password first.")
                return False
            
            # Load stored hash and salt
            with open(self.password_file, 'r') as f:
                password_data = json.load(f)
            
            stored_hash = password_data['hash']
            stored_salt = bytes.fromhex(password_data['salt'])
            
            # Hash the provided password with stored salt
            password_hash, _ = self.hash_password(password, stored_salt)
            
            # Compare hashes
            if password_hash == stored_hash:
                self.log_access("LOGIN", success=True)
                return True
            else:
                self.log_access("LOGIN", success=False)
                return False
                
        except Exception as e:
            print(f"Error verifying password: {e}")
            self.log_access("LOGIN_ERROR", success=False, details=str(e))
            return False
    
    def change_password(self, old_password, new_password):
        """
        Change the password (requires old password verification).
        
        Args:
            old_password: Current password (string).
            new_password: New password to set (string).
        
        Returns:
            bool: True if successful, False otherwise.
        """
        # Verify old password first
        if not self.verify_password(old_password):
            print("Incorrect current password.")
            return False
        
        # Set new password
        if self.set_password(new_password):
            self.log_access("PASSWORD_CHANGED", success=True)
            print("Password changed successfully.")
            return True
        else:
            return False
    
    def log_access(self, action, success=True, details=""):
        """
        Log access attempts and actions.
        
        Args:
            action: Type of action (e.g., "LOGIN", "PASSWORD_SET").
            success: Whether the action was successful.
            details: Optional additional details.
        """
        try:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'action': action,
                'success': success,
                'details': details
            }
            
            # Append to access log
            with open(self.access_log, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
                
        except Exception as e:
            print(f"Error writing to access log: {e}")
    
    def get_recent_attempts(self, count=10):
        """
        Get recent login attempts from the log.
        
        Args:
            count: Number of recent attempts to retrieve.
        
        Returns:
            list: List of log entries (dicts).
        """
        try:
            if not self.access_log.exists():
                return []
            
            with open(self.access_log, 'r') as f:
                lines = f.readlines()
            
            # Get last 'count' lines
            recent_lines = lines[-count:] if len(lines) > count else lines
            
            # Parse JSON entries
            attempts = []
            for line in recent_lines:
                try:
                    attempts.append(json.loads(line.strip()))
                except json.JSONDecodeError:
                    continue
            
            return attempts
            
        except Exception as e:
            print(f"Error reading access log: {e}")
            return []
    
    def count_failed_attempts(self, minutes=5):
        """
        Count failed login attempts in the last N minutes.
        
        Args:
            minutes: Time window to check (default 5 minutes).
        
        Returns:
            int: Number of failed attempts.
        """
        try:
            attempts = self.get_recent_attempts(count=100)  # Check last 100 attempts
            
            from datetime import timedelta
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            
            failed_count = 0
            for attempt in attempts:
                if attempt['action'] == 'LOGIN' and not attempt['success']:
                    attempt_time = datetime.fromisoformat(attempt['timestamp'])
                    if attempt_time > cutoff_time:
                        failed_count += 1
            
            return failed_count
            
        except Exception as e:
            print(f"Error counting failed attempts: {e}")
            return 0
    
    # ========== VMK (Vault Master Key) Methods for QR Authentication ==========
    
    def setup_vmk_with_password(self, password, crypto_manager):
        """
        Initial setup: Create VMK and encrypt with password + QR token.
        
        Args:
            password: User's password
            crypto_manager: CryptoManager instance
        
        Returns:
            tuple: (VMK, qr_data) or (None, None) if failed
        """
        import secrets
        import uuid
        
        try:
            # 1. Generate Vault Master Key (random!)
            VMK = secrets.token_bytes(32)
            
            # 2. Derive key from password
            salt = crypto_manager.generate_salt()
            crypto_manager.save_salt(salt)
            key_from_password = crypto_manager.derive_key(password, salt)
            
            # 3. Encrypt VMK with password
            vmk_encrypted_by_password = crypto_manager.encrypt_data(VMK, key_from_password)
            
            # 4. Generate QR token
            token_id = str(uuid.uuid4())
            token_secret = secrets.token_bytes(32)
            
            # 5. Encrypt VMK with token secret
            vmk_encrypted_by_token = crypto_manager.encrypt_data(VMK, token_secret)
            
            # 6. Save master config
            vault_id = str(uuid.uuid4())
            master_config = {
                "vmk_encrypted_by_password": vmk_encrypted_by_password.hex(),
                "vmk_encrypted_by_token": vmk_encrypted_by_token.hex(),
                "vault_id": vault_id,
                "version": 1,
                "created": datetime.now().isoformat()
            }
            
            master_file = self.config_path / "master.json"
            with open(master_file, 'w') as f:
                json.dump(master_config, f, indent=2)
            
            # 7. Create QR data (public part with secret!)
            qr_data = {
                "vault_id": vault_id,
                "token_id": token_id,
                "token_secret": token_secret.hex(),
                "version": 1
            }
            
            self.log_access("VMK_CREATED", success=True)
            return VMK, qr_data
            
        except Exception as e:
            print(f"Error setting up VMK: {e}")
            return None, None
    
    def unlock_with_password(self, password, crypto_manager):
        """
        Unlock VMK using password.
        
        Args:
            password: User's password
            crypto_manager: CryptoManager instance
        
        Returns:
            bytes: VMK if successful, None otherwise
        """
        try:
            # Load master config
            master_file = self.config_path / "master.json"
            if not master_file.exists():
                return None
            
            with open(master_file, 'r') as f:
                master_config = json.load(f)
            
            # Derive key from password
            key_from_password = crypto_manager.derive_key(password)
            
            # Decrypt VMK
            vmk_encrypted = bytes.fromhex(master_config["vmk_encrypted_by_password"])
            VMK = crypto_manager.decrypt_data(vmk_encrypted, key_from_password)
            
            if VMK:
                self.log_access("VMK_UNLOCK_PASSWORD", success=True)
                return VMK
            else:
                self.log_access("VMK_UNLOCK_PASSWORD", success=False)
                return None
                
        except Exception as e:
            print(f"Error unlocking with password: {e}")
            self.log_access("VMK_UNLOCK_PASSWORD", success=False, details=str(e))
            return None
    
    def unlock_with_qr(self, qr_data, crypto_manager):
        """
        Unlock VMK using QR token (NO PASSWORD NEEDED!).
        
        Args:
            qr_data: Scanned QR data dict
            crypto_manager: CryptoManager instance
        
        Returns:
            bytes: VMK if successful, None otherwise
        """
        try:
            # Load master config
            master_file = self.config_path / "master.json"
            if not master_file.exists():
                return None
                
            with open(master_file, 'r') as f:
                master_config = json.load(f)
            
            # Verify vault_id
            if qr_data["vault_id"] != master_config["vault_id"]:
                self.log_access("VMK_UNLOCK_QR", success=False, details="Wrong vault")
                return None
            
            # Decrypt VMK using token_secret from QR
            token_secret = bytes.fromhex(qr_data["token_secret"])
            vmk_encrypted = bytes.fromhex(master_config["vmk_encrypted_by_token"])
            VMK = crypto_manager.decrypt_data(vmk_encrypted, token_secret)
            
            if VMK:
                self.log_access("VMK_UNLOCK_QR", success=True)
                return VMK
            else:
                self.log_access("VMK_UNLOCK_QR", success=False)
                return None
                
        except Exception as e:
            print(f"Error unlocking with QR: {e}")
            self.log_access("VMK_UNLOCK_QR", success=False, details=str(e))
            return None
    
    def regenerate_qr_token(self, password, crypto_manager):
        """
        Regenerate QR token (requires password to unlock VMK first).
        Revokes old QR token and creates new one.
        
        Args:
            password: User's password
            crypto_manager: CryptoManager instance
        
        Returns:
            dict: New QR data, or None if failed
        """
        import secrets
        import uuid
        
        try:
            # 1. Unlock VMK with password
            VMK = self.unlock_with_password(password, crypto_manager)
            if not VMK:
                return None
            
            # 2. Generate new token
            token_id = str(uuid.uuid4())
            token_secret = secrets.token_bytes(32)
            
            # 3. Encrypt VMK with new token secret
            vmk_encrypted_by_token = crypto_manager.encrypt_data(VMK, token_secret)
            
            # 4. Update master config
            master_file = self.config_path / "master.json"
            with open(master_file, 'r') as f:
                master_config = json.load(f)
            
            master_config["vmk_encrypted_by_token"] = vmk_encrypted_by_token.hex()
            
            with open(master_file, 'w') as f:
                json.dump(master_config, f, indent=2)
            
            # 5. Return new QR data
            qr_data = {
                "vault_id": master_config["vault_id"],
                "token_id": token_id,
                "token_secret": token_secret.hex(),
                "version": 1
            }
            
            self.log_access("QR_TOKEN_REGENERATED", success=True)
            return qr_data
            
        except Exception as e:
            print(f"Error regenerating QR token: {e}")
            return None
    
    def has_vmk(self):
        """
        Check if VMK has been set up.
        
        Returns:
            bool: True if master.json exists
        """
        master_file = self.config_path / "master.json"
        return master_file.exists()



# Example usage
if __name__ == "__main__":
    # Create auth manager
    auth = AuthManager()
    
    # Check if first time
    if auth.is_first_time():
        print("First time setup - setting password...")
        auth.set_password("MySecurePassword123")
    
    # Verify password
    if auth.verify_password("MySecurePassword123"):
        print("✅ Password correct!")
    else:
        print("❌ Password incorrect!")
    
    # Test wrong password
    if auth.verify_password("WrongPassword"):
        print("✅ Password correct!")
    else:
        print("❌ Password incorrect!")
    
    # Check failed attempts
    print(f"Failed attempts in last 5 minutes: {auth.count_failed_attempts()}")
