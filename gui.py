"""
GUI Module
Handles the user interface for password setup, login, and file management.
Uses tkinter for a clean, modern interface.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import sys
import os

# Import our modules
from auth import AuthManager
from crypto import CryptoManager
from file_manager import FileManager
from behavior import BehaviorAnalyzer


class SecureVaultGUI:
    """Main GUI application for the secure USB vault."""
    
    def __init__(self):
        """Initialize the GUI application."""
        self.root = tk.Tk()
        self.root.title("Secure USB Vault")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        # Initialize backend modules
        self.file_manager = FileManager()
        self.auth_manager = AuthManager()
        self.crypto_manager = CryptoManager()
        self.behavior_analyzer = BehaviorAnalyzer()
        
        # Initialize USB structure
        self.file_manager.init_usb()
        
        # Current session data
        self.current_key = None
        self.is_authenticated = False
        
        # Configure styles
        self._configure_styles()
        
        # Check if first time or locked out
        self._check_initial_state()
    
    def _configure_styles(self):
        """Configure ttk styles for modern look."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        bg_color = "#2c3e50"
        fg_color = "#ecf0f1"
        accent_color = "#3498db"
        
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, foreground=fg_color, font=("Arial", 10))
        style.configure("Title.TLabel", font=("Arial", 18, "bold"))
        style.configure("Subtitle.TLabel", font=("Arial", 12))
        style.configure("TButton", font=("Arial", 10))
        
        self.root.configure(bg=bg_color)
    
    def _check_initial_state(self):
        """Check initial state and show appropriate screen."""
        # Check if locked out
        is_locked, remaining = self.behavior_analyzer.is_locked_out()
        if is_locked:
            self.show_lockout_screen(remaining)
        elif self.auth_manager.is_first_time():
            self.show_password_setup_screen()
        else:
            self.show_login_screen()
    
    def clear_screen(self):
        """Clear all widgets from the window."""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    # ========== PASSWORD SETUP SCREEN ==========
    
    def show_password_setup_screen(self):
        """Display the password setup screen for first-time users."""
        self.clear_screen()
        
        frame = ttk.Frame(self.root, padding="40")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(frame, text="🔐 Secure USB Vault", style="Title.TLabel").pack(pady=(0, 10))
        ttk.Label(frame, text="First-Time Setup", style="Subtitle.TLabel").pack(pady=(0, 30))
        
        # Instructions
        ttk.Label(frame, text="Create a strong password to protect your vault:").pack(pady=(0, 20))
        
        # Password fields
        ttk.Label(frame, text="Password:").pack(anchor=tk.W, pady=(0, 5))
        password_entry = ttk.Entry(frame, show="*", width=40, font=("Arial", 11))
        password_entry.pack(pady=(0, 15))
        
        ttk.Label(frame, text="Confirm Password:").pack(anchor=tk.W, pady=(0, 5))
        confirm_entry = ttk.Entry(frame, show="*", width=40, font=("Arial", 11))
        confirm_entry.pack(pady=(0, 20))
        
        # Password strength indicator
        strength_label = ttk.Label(frame, text="")
        strength_label.pack(pady=(0, 20))
        
        def check_password_strength(*args):
            pwd = password_entry.get()
            if len(pwd) == 0:
                strength_label.config(text="")
            elif len(pwd) < 6:
                strength_label.config(text="⚠️ Weak - Use at least 6 characters", foreground="#e74c3c")
            elif len(pwd) < 10:
                strength_label.config(text="✓ Medium - Good", foreground="#f39c12")
            else:
                strength_label.config(text="✓✓ Strong - Excellent!", foreground="#2ecc71")
        
        password_entry.bind("<KeyRelease>", check_password_strength)
        
        # Setup button
        def setup_password():
            password = password_entry.get()
            confirm = confirm_entry.get()
            
            if not password:
                messagebox.showerror("Error", "Please enter a password")
                return
            
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters long")
                return
            
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match")
                return
            
            # Set the password
            if self.auth_manager.set_password(password):
                messagebox.showinfo("Success", "Password set successfully!\n\nYour vault is now secure.")
                self.show_login_screen()
            else:
                messagebox.showerror("Error", "Failed to set password. Please try again.")
        
        setup_btn = ttk.Button(frame, text="Create Vault", command=setup_password, width=20)
        setup_btn.pack(pady=(10, 0))
        
        # Focus on password field
        password_entry.focus()
        
        # Enter key to submit
        confirm_entry.bind("<Return>", lambda e: setup_password())
    
    # ========== LOGIN SCREEN ==========
    
    def show_login_screen(self):
        """Display the login screen."""
        self.clear_screen()
        
        frame = ttk.Frame(self.root, padding="40")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(frame, text="🔐 Secure USB Vault", style="Title.TLabel").pack(pady=(0, 10))
        ttk.Label(frame, text="Authentication Required", style="Subtitle.TLabel").pack(pady=(0, 30))
        
        # Security status
        failed_attempts = self.behavior_analyzer.count_recent_failed_attempts()
        if failed_attempts > 0:
            warning_text = f"⚠️ {failed_attempts} failed attempt(s) detected"
            ttk.Label(frame, text=warning_text, foreground="#e74c3c", font=("Arial", 9)).pack(pady=(0, 15))
        
        # Password field
        ttk.Label(frame, text="Enter Password:").pack(anchor=tk.W, pady=(0, 5))
        password_entry = ttk.Entry(frame, show="*", width=40, font=("Arial", 11))
        password_entry.pack(pady=(0, 30))
        
        # Login button
        def attempt_login():
            # Check behavior analysis first
            allow, reason = self.behavior_analyzer.should_allow_access()
            
            if not allow:
                messagebox.showerror("Access Denied", reason)
                # Check if locked out
                is_locked, remaining = self.behavior_analyzer.is_locked_out()
                if is_locked:
                    self.show_lockout_screen(remaining)
                return
            
            password = password_entry.get()
            
            if not password:
                messagebox.showerror("Error", "Please enter your password")
                return
            
            # Verify password
            if self.auth_manager.verify_password(password):
                # Derive encryption key
                self.current_key = self.crypto_manager.derive_key(password)
                self.is_authenticated = True
                messagebox.showinfo("Success", "✓ Authentication successful!")
                self.show_file_manager_screen()
            else:
                messagebox.showerror("Error", "❌ Incorrect password")
                password_entry.delete(0, tk.END)
                
                # Check again for lockout after failed attempt
                allow, reason = self.behavior_analyzer.should_allow_access()
                if not allow:
                    is_locked, remaining = self.behavior_analyzer.is_locked_out()
                    if is_locked:
                        self.show_lockout_screen(remaining)
        
        login_btn = ttk.Button(frame, text="Login", command=attempt_login, width=20)
        login_btn.pack(pady=(10, 0))
        
        # Exit button
        exit_btn = ttk.Button(frame, text="Exit", command=self._exit_app, width=20)
        exit_btn.pack(pady=(10, 0))
        
        # Focus on password field
        password_entry.focus()
        
        # Enter key to submit
        password_entry.bind("<Return>", lambda e: attempt_login())
    
    # ========== LOCKOUT SCREEN ==========
    
    def show_lockout_screen(self, remaining_minutes):
        """Display the lockout screen."""
        self.clear_screen()
        
        frame = ttk.Frame(self.root, padding="40")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Warning icon and title
        ttk.Label(frame, text="🚨", font=("Arial", 48)).pack(pady=(0, 20))
        ttk.Label(frame, text="SECURITY LOCKOUT", style="Title.TLabel", foreground="#e74c3c").pack(pady=(0, 10))
        ttk.Label(frame, text="Suspicious Activity Detected", style="Subtitle.TLabel").pack(pady=(0, 30))
        
        # Message
        message = f"Your vault has been locked for security reasons.\n\n"
        message += f"Time remaining: {remaining_minutes} minute(s)\n\n"
        message += "This lockout will automatically expire."
        
        ttk.Label(frame, text=message, justify=tk.CENTER).pack(pady=(0, 30))
        
        # Retry button
        def check_lockout():
            is_locked, remaining = self.behavior_analyzer.is_locked_out()
            if is_locked:
                messagebox.showinfo("Still Locked", f"Lockout expires in {remaining} minute(s)")
            else:
                messagebox.showinfo("Lockout Expired", "You may now attempt to log in again.")
                self.show_login_screen()
        
        ttk.Button(frame, text="Check Status", command=check_lockout, width=20).pack(pady=(10, 0))
        ttk.Button(frame, text="Exit", command=self._exit_app, width=20).pack(pady=(10, 0))
    
    # ========== FILE MANAGER SCREEN ==========
    
    def show_file_manager_screen(self):
        """Display the file management interface."""
        self.clear_screen()
        
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Top bar
        top_bar = ttk.Frame(main_frame, padding="10")
        top_bar.pack(fill=tk.X)
        
        ttk.Label(top_bar, text="🔓 Vault Unlocked", style="Title.TLabel").pack(side=tk.LEFT)
        
        # Security status
        status_frame = ttk.Frame(top_bar)
        status_frame.pack(side=tk.RIGHT)
        
        analysis = self.behavior_analyzer.analyze_access_pattern()
        risk_colors = {"LOW": "#2ecc71", "MEDIUM": "#f39c12", "HIGH": "#e67e22", "CRITICAL": "#e74c3c"}
        risk_color = risk_colors.get(analysis['risk_level'], "#95a5a6")
        
        ttk.Label(status_frame, text="Security Status: ").pack(side=tk.LEFT)
        ttk.Label(status_frame, text=analysis['risk_level'], foreground=risk_color, font=("Arial", 10, "bold")).pack(side=tk.LEFT)
        
        # File list area
        file_frame = ttk.Frame(main_frame, padding="10")
        file_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(file_frame, text="Encrypted Files:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(0, 10))
        
        # Listbox for files
        listbox_frame = ttk.Frame(file_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        scrollbar = ttk.Scrollbar(listbox_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        file_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, font=("Arial", 10), height=15)
        file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=file_listbox.yview)
        
        # Load encrypted files
        def refresh_file_list():
            file_listbox.delete(0, tk.END)
            data_path = self.file_manager.data_path
            if data_path.exists():
                files = list(data_path.glob("*"))
                if files:
                    for file in files:
                        file_listbox.insert(tk.END, file.name)
                else:
                    file_listbox.insert(tk.END, "(No encrypted files yet)")
        
        refresh_file_list()
        
        # Button panel
        button_frame = ttk.Frame(file_frame)
        button_frame.pack(fill=tk.X)
        
        def encrypt_file():
            file_path = filedialog.askopenfilename(title="Select file to encrypt and move to vault")
            if file_path:
                source = Path(file_path)
                dest = self.file_manager.get_vault_data_path(source.name + ".enc")
                
                # Confirm with user that original file will be deleted
                confirm = messagebox.askyesno(
                    "Confirm Encryption",
                    f"Encrypt and move '{source.name}' to vault?\n\n"
                    f"⚠️ WARNING: The original file will be DELETED from:\n"
                    f"{source.parent}\n\n"
                    f"The encrypted file will only exist in the vault.\n\n"
                    f"Continue?"
                )
                
                if not confirm:
                    return
                
                # Encrypt and delete original (delete_source=True by default)
                if self.crypto_manager.encrypt_file(source, dest, self.current_key, delete_source=True):
                    messagebox.showinfo(
                        "Success", 
                        f"✅ File encrypted and moved to vault!\n\n"
                        f"Original file: DELETED (secure)\n"
                        f"Encrypted file: {source.name}.enc\n\n"
                        f"The file now exists ONLY in encrypted form."
                    )
                    refresh_file_list()
                else:
                    messagebox.showerror("Error", "Failed to encrypt file")
        
        def decrypt_file():
            selection = file_listbox.curselection()
            if not selection:
                messagebox.showwarning("No Selection", "Please select a file to decrypt")
                return
            
            filename = file_listbox.get(selection[0])
            if filename == "(No encrypted files yet)":
                return
            
            vault_path = self.file_manager.get_vault_data_path(filename)
            
            # Remove .enc extension for decrypted file
            original_name = filename.replace(".enc", "")
            temp_path = self.file_manager.get_temp_path(original_name)
            
            if self.crypto_manager.decrypt_file(vault_path, temp_path, self.current_key):
                messagebox.showinfo("Success", f"File decrypted to temp folder:\n{original_name}")
            else:
                messagebox.showerror("Error", "Failed to decrypt file")
        
        def delete_file():
            selection = file_listbox.curselection()
            if not selection:
                messagebox.showwarning("No Selection", "Please select a file to delete")
                return
            
            filename = file_listbox.get(selection[0])
            if filename == "(No encrypted files yet)":
                return
            
            if messagebox.askyesno("Confirm Delete", f"Delete {filename}?"):
                vault_path = self.file_manager.get_vault_data_path(filename)
                vault_path.unlink()
                messagebox.showinfo("Success", "File deleted")
                refresh_file_list()
        
        def logout():
            # Clean temp folder
            self.file_manager.clean_temp()
            self.current_key = None
            self.is_authenticated = False
            messagebox.showinfo("Logged Out", "Vault locked. Temporary files cleaned.")
            self.show_login_screen()
        
        ttk.Button(button_frame, text="🔐 Add File to Vault", command=encrypt_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔓 Decrypt File", command=decrypt_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑️ Delete File", command=delete_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔄 Refresh", command=refresh_file_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🚪 Logout", command=logout).pack(side=tk.RIGHT, padx=5)
    
    def _exit_app(self):
        """Clean up and exit the application."""
        if self.is_authenticated:
            self.file_manager.clean_temp()
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Start the GUI application."""
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._exit_app)
        
        # Run the main loop
        self.root.mainloop()


# Main entry point
if __name__ == "__main__":
    app = SecureVaultGUI()
    app.run()
