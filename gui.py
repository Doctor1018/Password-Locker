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
import threading

# Import our modules
from auth import AuthManager
from crypto import CryptoManager
from file_manager import FileManager
from behavior import BehaviorAnalyzer
from qr_manager import QRManager


class ProgressDialog:
    """Simple progress dialog to show during heavy operations."""
    
    def __init__(self, parent, message="Processing..."):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Please Wait")
        self.dialog.geometry("400x150")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - (400 // 2)
        y = parent.winfo_y() + (parent.winfo_height() // 2) - (150 // 2)
        self.dialog.geometry(f"+{x}+{y}")
        
        # Progress message
        self.message_label = ttk.Label(
            self.dialog, 
            text=message,
            font=("Arial", 11),
            wraplength=350
        )
        self.message_label.pack(pady=20)
        
        # Progress bar (indeterminate)
        self.progressbar = ttk.Progressbar(
            self.dialog,
            mode='indeterminate',
            length=300
        )
        self.progressbar.pack(pady=10)
        self.progressbar.start(10)
        
        # Status label (smaller text for details)
        self.status_label = ttk.Label(
            self.dialog,
            text="",
            font=("Arial", 9),
            foreground="#7f8c8d"
        )
        self.status_label.pack(pady=5)
        
        # Prevent closing
        self.dialog.protocol("WM_DELETE_WINDOW", lambda: None)
    
    def update_status(self, status):
        """Update the status text."""
        if self.status_label.winfo_exists():
            self.status_label.config(text=status)
    
    def close(self):
        """Close the dialog."""
        if self.dialog.winfo_exists():
            self.progressbar.stop()
            self.dialog.destroy()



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
        self.qr_manager = QRManager()
        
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
            
            # Set the password (legacy method)
            if not self.auth_manager.set_password(password):
                messagebox.showerror("Error", "Failed to set password. Please try again.")
                return
            
            # Create VMK and generate QR code
            vmk, qr_data = self.auth_manager.setup_vmk_with_password(password, self.crypto_manager)
            
            if vmk and qr_data:
                # Save QR data to a file for the user to download/scan
                from pathlib import Path
                qr_image_path = Path.cwd() / ".vault" / "qr_code.png"
                self.qr_manager.save_qr_to_file(qr_data, str(qr_image_path))
                
                # Show success message with QR info
                messagebox.showinfo(
                    "Success", 
                    f"Password set successfully!\n\n"
                    f"🔐 Your vault is now secure.\n\n"
                    f"✅ QR code generated!\n"
                    f"Location: {qr_image_path}\n\n"
                    f"You can use this QR code for quick login."
                )
                self.show_login_screen()
            else:
                messagebox.showerror("Error", "Failed to generate QR code. Please try again.")
        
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
        
        # Increase window size to accommodate QR code
        self.root.geometry("700x600")
        
        frame = ttk.Frame(self.root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        ttk.Label(frame, text="🔐 Secure USB Vault", style="Title.TLabel").pack(pady=(0, 10))
        ttk.Label(frame, text="Authentication Required", style="Subtitle.TLabel").pack(pady=(0, 20))
        
        # Security status
        failed_attempts = self.behavior_analyzer.count_recent_failed_attempts()
        if failed_attempts > 0:
            warning_text = f"⚠️ {failed_attempts} failed attempt(s) detected"
            ttk.Label(frame, text=warning_text, foreground="#e74c3c", font=("Arial", 9)).pack(pady=(0, 15))
        
        # Create container for QR code if VMK is set up
        if self.auth_manager.has_vmk():
            # QR code section - SCANNER MODE
            qr_frame = ttk.LabelFrame(frame, text="QR Code Authentication", padding="10")
            qr_frame.pack(pady=(0, 20), fill=tk.X)
            
            ttk.Label(qr_frame, text="📷 Scan your QR code to login instantly", 
                     font=("Arial", 10)).pack(pady=5)
            
            def scan_qr_login():
                """Scan QR code from camera and login."""
                # Create scanning dialog
                scan_dialog = tk.Toplevel(self.root)
                scan_dialog.title("Scanning QR Code...")
                scan_dialog.geometry("640x550")
                scan_dialog.transient(self.root)
                scan_dialog.grab_set()
                
                ttk.Label(scan_dialog, text="📷 Position QR code in front of camera", 
                         font=("Arial", 12, "bold")).pack(pady=10)
                
                # Status label
                status_label = ttk.Label(scan_dialog, text="Initializing camera...", 
                                        font=("Arial", 10))
                status_label.pack(pady=5)
                
                # Camera frame label
                from PIL import Image, ImageTk
                camera_label = ttk.Label(scan_dialog)
                camera_label.pack(pady=10)
                
                # Container for result
                scan_result = {"qr_data": None, "scanning": True}
                
                def update_frame(frame_image):
                    """Callback to update camera frame."""
                    if scan_result["scanning"]:
                        # Resize for display
                        frame_image = frame_image.resize((640, 480), Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(frame_image)
                        # Schedule UI update on main thread
                        scan_dialog.after(0, lambda: _update_frame_ui(photo))
                
                def _update_frame_ui(photo):
                    """Update UI on main thread."""
                    if scan_result["scanning"] and camera_label.winfo_exists():
                        camera_label.configure(image=photo)
                        camera_label.image = photo
                
                def update_status(message):
                    """Callback to update status."""
                    # Schedule UI update on main thread
                    scan_dialog.after(0, lambda: _update_status_ui(message))
                
                def _update_status_ui(message):
                    """Update status on main thread."""
                    if status_label.winfo_exists():
                        status_label.configure(text=message)
                
                def cancel_scan():
                    """Cancel scanning."""
                    scan_result["scanning"] = False
                    scan_dialog.destroy()
                
                cancel_btn = ttk.Button(scan_dialog, text="Cancel", command=cancel_scan, width=15)
                cancel_btn.pack(pady=10)
                
                # Start scanning in background thread
                import threading
                
                def scan_thread():
                    qr_data = self.qr_manager.scan_qr_from_camera(
                        timeout_seconds=30,
                        on_frame=update_frame,
                        on_status=update_status
                    )
                    
                    scan_result["qr_data"] = qr_data
                    scan_result["scanning"] = False
                    
                    # Close dialog and process result
                    scan_dialog.after(100, lambda: process_scan_result(qr_data, scan_dialog))
                
                thread = threading.Thread(target=scan_thread, daemon=True)
                thread.start()
                
                def process_scan_result(qr_data, dialog):
                    """Process the scanned QR code."""
                    dialog.destroy()
                    
                    if qr_data:
                        # Try to unlock with QR
                        vmk = self.auth_manager.unlock_with_qr(qr_data, self.crypto_manager)
                        if vmk:
                            self.current_key = vmk
                            self.is_authenticated = True
                            messagebox.showinfo("Success", "✅ QR Authentication successful!")
                            self.show_file_manager_screen()
                        else:
                            messagebox.showerror("Error", "❌ Invalid QR code for this vault")
                    else:
                        messagebox.showwarning("Timeout", "No QR code detected. Please try again.")
            
            ttk.Button(qr_frame, text="📷 Scan QR Code to Login", command=scan_qr_login, 
                      width=25).pack(pady=10)
            
            ttk.Label(qr_frame, text="or use password below", 
                     font=("Arial", 9, "italic"), foreground="#95a5a6").pack(pady=5)
        
        # Password field
        password_frame = ttk.LabelFrame(frame, text="Password Authentication", padding="10")
        password_frame.pack(pady=(0, 20), fill=tk.X)
        
        ttk.Label(password_frame, text="Enter Password:").pack(anchor=tk.W, pady=(0, 5))
        password_entry = ttk.Entry(password_frame, show="*", width=40, font=("Arial", 11))
        password_entry.pack(pady=(0, 10), fill=tk.X)
        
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
            
            # Show progress dialog
            progress = ProgressDialog(self.root, "Authenticating...")
            progress.update_status("Verifying credentials...")
            
            def login_worker():
                """Background worker for authentication."""
                try:
                    # Check if using VMK authentication
                    if self.auth_manager.has_vmk():
                        # Update status
                        self.root.after(0, lambda: progress.update_status("Unlocking vault..."))
                        
                        # Try to unlock VMK with password
                        vmk = self.auth_manager.unlock_with_password(password, self.crypto_manager)
                        
                        # Schedule result handling on main thread
                        self.root.after(0, lambda: on_vmk_login_complete(vmk))
                    else:
                        # Update status
                        self.root.after(0, lambda: progress.update_status("Deriving encryption key..."))
                        
                        # Legacy authentication (old method)
                        verified = self.auth_manager.verify_password(password)
                        
                        if verified:
                            key = self.crypto_manager.derive_key(password)
                            self.root.after(0, lambda: on_legacy_login_complete(True, key))
                        else:
                            self.root.after(0, lambda: on_legacy_login_complete(False, None))
                except Exception as e:
                    self.root.after(0, lambda: on_login_error(e))
            
            def on_vmk_login_complete(vmk):
                """Handle VMK authentication result."""
                progress.close()
                if vmk:
                    self.current_key = vmk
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
            
            def on_legacy_login_complete(success, key):
                """Handle legacy authentication result."""
                progress.close()
                if success:
                    self.current_key = key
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
            
            def on_login_error(error):
                """Handle login error."""
                progress.close()
                messagebox.showerror("Error", f"Authentication error:\n{str(error)}")
                password_entry.delete(0, tk.END)
            
            # Start authentication in background thread
            thread = threading.Thread(target=login_worker, daemon=True)
            thread.start()
        
        login_btn = ttk.Button(password_frame, text="Login", command=attempt_login, width=20)
        login_btn.pack(pady=(5, 0))
        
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
        
        file_listbox = tk.Listbox(
            listbox_frame, 
            yscrollcommand=scrollbar.set, 
            font=("Arial", 10), 
            height=15,
            selectmode=tk.EXTENDED  # Allow multiple selections with Ctrl+Click or Shift+Click
        )
        file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=file_listbox.yview)
        
        # Hint for multiple selection
        ttk.Label(
            file_frame, 
            text="💡 Tip: Use Ctrl+Click or Shift+Click to select multiple files", 
            font=("Arial", 9, "italic"),
            foreground="#7f8c8d"
        ).pack(anchor=tk.W, pady=(5, 10))
        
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
                
                # Show progress dialog
                progress = ProgressDialog(self.root, f"Encrypting file: {source.name}")
                progress.update_status("Reading file data...")
                
                def encrypt_worker():
                    """Background worker for encryption."""
                    try:
                        # Update status
                        self.root.after(0, lambda: progress.update_status("Encrypting data..."))
                        
                        # Perform encryption
                        success = self.crypto_manager.encrypt_file(source, dest, self.current_key, delete_source=True)
                        
                        # Schedule UI updates on main thread
                        self.root.after(0, lambda: on_encrypt_complete(success, source.name))
                    except Exception as e:
                        self.root.after(0, lambda: on_encrypt_error(e))
                
                def on_encrypt_complete(success, filename):
                    """Called on main thread when encryption completes."""
                    progress.close()
                    if success:
                        messagebox.showinfo(
                            "Success", 
                            f"✅ File encrypted and moved to vault!\n\n"
                            f"Original file: DELETED (secure)\n"
                            f"Encrypted file: {filename}.enc\n\n"
                            f"The file now exists ONLY in encrypted form."
                        )
                        refresh_file_list()
                    else:
                        messagebox.showerror("Error", "❌ Failed to encrypt file")
                
                def on_encrypt_error(error):
                    """Called on main thread if error occurs."""
                    progress.close()
                    messagebox.showerror("Error", f"Encryption error:\n{str(error)}")
                
                # Start encryption in background thread
                thread = threading.Thread(target=encrypt_worker, daemon=True)
                thread.start()
        
        def encrypt_folder():
            """Encrypt all files in a selected folder."""
            folder_path = filedialog.askdirectory(title="Select folder to encrypt and move to vault")
            if not folder_path:
                return
            
            folder_path = Path(folder_path)
            folder_name = folder_path.name
            
            # Get all files (recursively)
            all_files = []
            for item in folder_path.rglob("*"):
                if item.is_file():
                    all_files.append(item)
            
            if not all_files:
                messagebox.showwarning("Empty Folder", "The selected folder contains no files.")
                return
            
            # Confirm with user
            confirm = messagebox.askyesno(
                "Confirm Folder Encryption",
                f"Encrypt and move folder '{folder_name}' to vault?\n\n"
                f"📁 Folder: {folder_path}\n"
                f"📄 Total files: {len(all_files)}\n\n"
                f"⚠️ WARNING: The original folder and all files will be DELETED!\n\n"
                f"Continue?"
            )
            
            if not confirm:
                return
            
            # Show progress dialog
            progress = ProgressDialog(self.root, f"Encrypting folder: {folder_name}")
            progress.update_status(f"Preparing {len(all_files)} files...")
            
            def encrypt_folder_worker():
                """Background worker for folder encryption."""
                try:
                    success_count = 0
                    failed_files = []
                    
                    for idx, file_path in enumerate(all_files, 1):
                        # Calculate relative path from folder
                        rel_path = file_path.relative_to(folder_path)
                        
                        # Create unique name: foldername__subfolder__filename.ext.enc
                        # Replace path separators with double underscore
                        encrypted_name = f"{folder_name}__{str(rel_path).replace(os.sep, '__')}.enc"
                        
                        # Update progress
                        self.root.after(0, lambda i=idx, f=file_path.name: progress.update_status(
                            f"Encrypting file {i} of {len(all_files)}: {f}"
                        ))
                        
                        # Encrypt file
                        dest = self.file_manager.get_vault_data_path(encrypted_name)
                        if self.crypto_manager.encrypt_file(file_path, dest, self.current_key, delete_source=False):
                            success_count += 1
                        else:
                            failed_files.append(str(rel_path))
                    
                    # Delete original folder only if all files encrypted successfully
                    if success_count == len(all_files):
                        self.root.after(0, lambda: progress.update_status("Deleting original folder..."))
                        import shutil
                        shutil.rmtree(folder_path)
                    
                    # Show results on main thread
                    self.root.after(0, lambda: on_folder_encrypt_complete(
                        success_count, failed_files, folder_name, len(all_files)
                    ))
                except Exception as e:
                    self.root.after(0, lambda: on_encrypt_error(e))
            
            def on_folder_encrypt_complete(success_count, failed_files, foldername, total):
                """Called on main thread when folder encryption completes."""
                progress.close()
                
                if not failed_files:
                    messagebox.showinfo(
                        "Success",
                        f"✅ Folder encrypted successfully!\n\n"
                        f"📁 Folder: {foldername}\n"
                        f"📄 Files encrypted: {success_count}\n\n"
                        f"Original folder: DELETED (secure)\n"
                        f"Files now exist ONLY in encrypted form in vault."
                    )
                    refresh_file_list()
                elif success_count > 0:
                    messagebox.showwarning(
                        "Partial Success",
                        f"⚠️ Folder partially encrypted\n\n"
                        f"✅ {success_count} files encrypted\n"
                        f"❌ {len(failed_files)} files failed\n\n"
                        f"Original folder NOT deleted (some files failed).\n"
                        f"Failed files:\n" + "\n".join(failed_files[:5]) +
                        (f"\n... and {len(failed_files)-5} more" if len(failed_files) > 5 else "")
                    )
                    refresh_file_list()
                else:
                    messagebox.showerror(
                        "Error",
                        f"❌ Failed to encrypt folder\n\nNo files were encrypted."
                    )
            
            def on_encrypt_error(error):
                """Called on main thread if error occurs."""
                progress.close()
                messagebox.showerror("Error", f"Folder encryption error:\n{str(error)}")
            
            # Start encryption in background thread
            thread = threading.Thread(target=encrypt_folder_worker, daemon=True)
            thread.start()
        
        def decrypt_file():
            selections = file_listbox.curselection()
            if not selections:
                messagebox.showwarning("No Selection", "Please select file(s) to decrypt")
                return
            
            # Get all selected filenames
            filenames = [file_listbox.get(idx) for idx in selections]
            
            # Filter out placeholder
            filenames = [f for f in filenames if f != "(No encrypted files yet)"]
            
            if not filenames:
                return
            
            # Single file - use save file dialog
            if len(filenames) == 1:
                filename = filenames[0]
                vault_path = self.file_manager.get_vault_data_path(filename)
                original_name = filename.replace(".enc", "")
                
                # Ask user where to save the decrypted file
                save_path = filedialog.asksaveasfilename(
                    title="Save decrypted file as",
                    initialfile=original_name,
                    defaultextension="",
                    filetypes=[("All Files", "*.*")]
                )
                
                if not save_path:
                    return
                
                save_path = Path(save_path)
                
                # Show progress dialog
                progress = ProgressDialog(self.root, f"Decrypting file: {original_name}")
                progress.update_status("Reading encrypted data...")
                
                def decrypt_worker():
                    try:
                        self.root.after(0, lambda: progress.update_status("Decrypting data..."))
                        success = self.crypto_manager.decrypt_file(vault_path, save_path, self.current_key)
                        self.root.after(0, lambda: on_single_complete(success, save_path))
                    except Exception as e:
                        self.root.after(0, lambda: on_error(e))
                
                def on_single_complete(success, destination):
                    progress.close()
                    if success:
                        messagebox.showinfo(
                            "Success", 
                            f"✅ File decrypted successfully!\n\n"
                            f"Saved to:\n{destination}"
                        )
                    else:
                        messagebox.showerror("Error", "❌ Failed to decrypt file")
                
                def on_error(error):
                    progress.close()
                    messagebox.showerror("Error", f"Decryption error:\n{str(error)}")
                
                thread = threading.Thread(target=decrypt_worker, daemon=True)
                thread.start()
            
            # Multiple files - use folder dialog
            else:
                # Ask user to select a folder
                folder_path = filedialog.askdirectory(
                    title=f"Select folder to save {len(filenames)} decrypted files"
                )
                
                if not folder_path:
                    return
                
                folder_path = Path(folder_path)
                
                # Show progress dialog
                progress = ProgressDialog(self.root, f"Decrypting {len(filenames)} files...")
                progress.update_status("Preparing files...")
                
                def decrypt_batch_worker():
                    try:
                        success_count = 0
                        failed_files = []
                        
                        for idx, filename in enumerate(filenames, 1):
                            # Update progress
                            self.root.after(0, lambda i=idx, f=filename: progress.update_status(
                                f"Decrypting file {i} of {len(filenames)}: {f}"
                            ))
                            
                            vault_path = self.file_manager.get_vault_data_path(filename)
                            original_name = filename.replace(".enc", "")
                            save_path = folder_path / original_name
                            
                            # Decrypt file
                            if self.crypto_manager.decrypt_file(vault_path, save_path, self.current_key):
                                success_count += 1
                            else:
                                failed_files.append(original_name)
                        
                        # Show results on main thread
                        self.root.after(0, lambda: on_batch_complete(success_count, failed_files, folder_path))
                    except Exception as e:
                        self.root.after(0, lambda: on_error(e))
                
                def on_batch_complete(success_count, failed_files, destination):
                    progress.close()
                    
                    if not failed_files:
                        messagebox.showinfo(
                            "Success",
                            f"✅ All {success_count} files decrypted successfully!\n\n"
                            f"Saved to:\n{destination}"
                        )
                    elif success_count > 0:
                        messagebox.showwarning(
                            "Partial Success",
                            f"✅ {success_count} files decrypted\n"
                            f"❌ {len(failed_files)} files failed:\n\n" +
                            "\n".join(failed_files[:5]) +
                            (f"\n... and {len(failed_files)-5} more" if len(failed_files) > 5 else "")
                        )
                    else:
                        messagebox.showerror(
                            "Error",
                            f"❌ Failed to decrypt all {len(filenames)} files"
                        )
                
                def on_error(error):
                    progress.close()
                    messagebox.showerror("Error", f"Batch decryption error:\n{str(error)}")
                
                thread = threading.Thread(target=decrypt_batch_worker, daemon=True)
                thread.start()
        
        def decrypt_folder():
            """Decrypt multiple files and reconstruct folder structure."""
            selections = file_listbox.curselection()
            if not selections:
                messagebox.showwarning("No Selection", "Please select encrypted folder files to decrypt")
                return
            
            # Get all selected filenames
            filenames = [file_listbox.get(idx) for idx in selections]
            filenames = [f for f in filenames if f != "(No encrypted files yet)"]
            
            if not filenames:
                return
            
            # Filter for folder-encrypted files (contain __)
            folder_files = [f for f in filenames if "__" in f.replace(".enc", "")]
            
            if not folder_files:
                messagebox.showwarning(
                    "Not Folder Files",
                    "Selected files don't appear to be from an encrypted folder.\n\n"
                    "Folder files have names like: FolderName__subfolder__file.ext.enc"
                )
                return
            
            # Extract folder name (everything before first __)
            first_file = folder_files[0].replace(".enc", "")
            folder_name = first_file.split("__")[0]
            
            # Ask user where to restore the folder
            destination = filedialog.askdirectory(
                title=f"Select location to restore folder '{folder_name}'"
            )
            
            if not destination:
                return
            
            destination = Path(destination)
            restored_folder = destination / folder_name
            
            # Confirm
            confirm = messagebox.askyesno(
                "Confirm Folder Decryption",
                f"Decrypt and restore folder?\n\n"
                f"📁 Folder: {folder_name}\n"
                f"📄 Files to decrypt: {len(folder_files)}\n"
                f"📍 Restore to: {restored_folder}\n\n"
                f"Continue?"
            )
            
            if not confirm:
                return
            
            # Show progress dialog
            progress = ProgressDialog(self.root, f"Decrypting folder: {folder_name}")
            progress.update_status(f"Preparing {len(folder_files)} files...")
            
            def decrypt_folder_worker():
                """Background worker for folder decryption."""
                try:
                    success_count = 0
                    failed_files = []
                    
                    # Create base folder
                    restored_folder.mkdir(parents=True, exist_ok=True)
                    
                    for idx, filename in enumerate(folder_files, 1):
                        # Parse the encrypted filename
                        # Format: FolderName__subfolder__file.ext.enc
                        name_without_enc = filename.replace(".enc", "")
                        parts = name_without_enc.split("__")
                        
                        # Skip folder name, reconstruct path from remaining parts
                        if len(parts) > 1:
                            relative_path = os.path.join(*parts[1:])  # Join path components
                        else:
                            relative_path = parts[0]  # Single file in root
                        
                        # Update progress
                        self.root.after(0, lambda i=idx, f=relative_path: progress.update_status(
                            f"Decrypting file {i} of {len(folder_files)}: {f}"
                        ))
                        
                        # Full destination path
                        dest_file = restored_folder / relative_path
                        
                        # Create subdirectories if needed
                        dest_file.parent.mkdir(parents=True, exist_ok=True)
                        
                        # Decrypt file
                        vault_path = self.file_manager.get_vault_data_path(filename)
                        if self.crypto_manager.decrypt_file(vault_path, dest_file, self.current_key):
                            success_count += 1
                        else:
                            failed_files.append(relative_path)
                    
                    # Show results on main thread
                    self.root.after(0, lambda: on_folder_decrypt_complete(
                        success_count, failed_files, folder_name, restored_folder
                    ))
                except Exception as e:
                    self.root.after(0, lambda: on_error(e))
            
            def on_folder_decrypt_complete(success_count, failed_files, foldername, folder_path):
                """Called on main thread when folder decryption completes."""
                progress.close()
                
                if not failed_files:
                    messagebox.showinfo(
                        "Success",
                        f"✅ Folder decrypted successfully!\n\n"
                        f"📁 Folder: {foldername}\n"
                        f"📄 Files decrypted: {success_count}\n\n"
                        f"Restored to:\n{folder_path}"
                    )
                elif success_count > 0:
                    messagebox.showwarning(
                        "Partial Success",
                        f"⚠️ Folder partially decrypted\n\n"
                        f"✅ {success_count} files decrypted\n"
                        f"❌ {len(failed_files)} files failed\n\n"
                        f"Restored to: {folder_path}\n\n"
                        f"Failed files:\n" + "\n".join(failed_files[:5]) +
                        (f"\n... and {len(failed_files)-5} more" if len(failed_files) > 5 else "")
                    )
                else:
                    messagebox.showerror(
                        "Error",
                        f"❌ Failed to decrypt folder\n\nNo files were decrypted."
                    )
            
            def on_error(error):
                """Called on main thread if error occurs."""
                progress.close()
                messagebox.showerror("Error", f"Folder decryption error:\n{str(error)}")
            
            # Start decryption in background thread
            thread = threading.Thread(target=decrypt_folder_worker, daemon=True)
            thread.start()
        
        def delete_file():
            selections = file_listbox.curselection()
            if not selections:
                messagebox.showwarning("No Selection", "Please select file(s) to delete")
                return
            
            # Get all selected filenames
            filenames = [file_listbox.get(idx) for idx in selections]
            filenames = [f for f in filenames if f != "(No encrypted files yet)"]
            
            if not filenames:
                return
            
            # Confirm deletion
            if len(filenames) == 1:
                confirm_msg = f"Delete {filenames[0]}?"
            else:
                confirm_msg = f"Delete {len(filenames)} files?\n\n" + "\n".join(filenames[:5])
                if len(filenames) > 5:
                    confirm_msg += f"\n... and {len(filenames)-5} more"
            
            if messagebox.askyesno("Confirm Delete", confirm_msg):
                for filename in filenames:
                    vault_path = self.file_manager.get_vault_data_path(filename)
                    vault_path.unlink()
                
                if len(filenames) == 1:
                    messagebox.showinfo("Success", "File deleted")
                else:
                    messagebox.showinfo("Success", f"✅ {len(filenames)} files deleted")
                
                refresh_file_list()
        
        def logout():
            # Clean temp folder
            self.file_manager.clean_temp()
            self.current_key = None
            self.is_authenticated = False
            messagebox.showinfo("Logged Out", "Vault locked. Temporary files cleaned.")
            self.show_login_screen()
        
        def generate_qr_code():
            """Generate or regenerate QR code for the vault."""
            # Ask for password to verify
            password_dialog = tk.Toplevel(self.root)
            password_dialog.title("Enter Password")
            password_dialog.geometry("400x200")
            password_dialog.transient(self.root)
            password_dialog.grab_set()
            
            ttk.Label(password_dialog, text="Enter your password to generate QR code:", 
                     font=("Arial", 10)).pack(pady=20)
            
            password_entry = ttk.Entry(password_dialog, show="*", width=30, font=("Arial", 11))
            password_entry.pack(pady=10)
            password_entry.focus()
            
            result_container = {"success": False}
            
            def confirm_generate():
                password = password_entry.get()
                if not password:
                    messagebox.showerror("Error", "Please enter your password", parent=password_dialog)
                    return
                
                # Check if VMK already exists
                if self.auth_manager.has_vmk():
                    # Regenerate QR token
                    qr_data = self.auth_manager.regenerate_qr_token(password, self.crypto_manager)
                    if qr_data:
                        # Save QR image
                        from pathlib import Path
                        qr_image_path = Path.cwd() / ".vault" / "qr_code.png"
                        self.qr_manager.save_qr_to_file(qr_data, str(qr_image_path))
                        
                        messagebox.showinfo("Success", 
                                          f"✅ QR code regenerated!\n\n"
                                          f"Location: {qr_image_path}\n\n"
                                          f"Old QR code is now invalid.",
                                          parent=password_dialog)
                        result_container["success"] = True
                        password_dialog.destroy()
                    else:
                        messagebox.showerror("Error", "Failed to regenerate QR code. Check password.", 
                                           parent=password_dialog)
                else:
                    # First time - create VMK
                    if self.auth_manager.verify_password(password):
                        vmk, qr_data = self.auth_manager.setup_vmk_with_password(password, self.crypto_manager)
                        if vmk and qr_data:
                            # Save QR image
                            from pathlib import Path
                            qr_image_path = Path.cwd() / ".vault" / "qr_code.png"
                            self.qr_manager.save_qr_to_file(qr_data, str(qr_image_path))
                            
                            messagebox.showinfo("Success", 
                                              f"✅ QR code generated!\n\n"
                                              f"Location: {qr_image_path}\n\n"
                                              f"You can now use QR code to login!",
                                              parent=password_dialog)
                            result_container["success"] = True
                            password_dialog.destroy()
                        else:
                            messagebox.showerror("Error", "Failed to generate QR code.", 
                                               parent=password_dialog)
                    else:
                        messagebox.showerror("Error", "Incorrect password!", parent=password_dialog)
            
            ttk.Button(password_dialog, text="Generate", command=confirm_generate, 
                      width=15).pack(pady=10)
            ttk.Button(password_dialog, text="Cancel", command=password_dialog.destroy, 
                      width=15).pack(pady=5)
            
            password_entry.bind("<Return>", lambda e: confirm_generate())
            
            password_dialog.wait_window()
            
            # Show QR code if generated
            if result_container["success"]:
                from pathlib import Path
                qr_image_path = Path.cwd() / ".vault" / "qr_code.png"
                if qr_image_path.exists():
                    # Show QR code in a new window
                    qr_window = tk.Toplevel(self.root)
                    qr_window.title("Your QR Code")
                    qr_window.geometry("400x500")
                    qr_window.transient(self.root)
                    
                    from PIL import Image, ImageTk
                    qr_pil = Image.open(qr_image_path)
                    qr_pil_display = qr_pil.resize((300, 300), Image.Resampling.LANCZOS)
                    qr_photo = ImageTk.PhotoImage(qr_pil_display)
                    
                    ttk.Label(qr_window, text="🔐 Vault QR Code", 
                             font=("Arial", 14, "bold")).pack(pady=10)
                    
                    qr_label = ttk.Label(qr_window, image=qr_photo)
                    qr_label.image = qr_photo
                    qr_label.pack(pady=10)
                    
                    ttk.Label(qr_window, text="Save this QR code for quick login!", 
                             font=("Arial", 10, "italic")).pack(pady=10)
                    
                    def export_qr():
                        file_path = filedialog.asksaveasfilename(
                            defaultextension=".png",
                            filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
                            initialfile="vault_qr_code.png"
                        )
                        if file_path:
                            qr_pil.save(file_path)
                            messagebox.showinfo("Success", f"QR code exported to:\n{file_path}")
                    
                    ttk.Button(qr_window, text="Export QR Code", command=export_qr, 
                              width=20).pack(pady=10)
                    ttk.Button(qr_window, text="Close", command=qr_window.destroy, 
                              width=20).pack(pady=5)
        
        def view_qr_code():
            """View the saved QR code."""
            from pathlib import Path
            from PIL import Image, ImageTk
            
            qr_image_path = Path.cwd() / ".vault" / "qr_code.png"
            
            if not qr_image_path.exists():
                messagebox.showwarning("QR Not Found", 
                                      "QR code not found. Click 'Generate QR' first.")
                return
            
            # Show QR code in a new window
            qr_window = tk.Toplevel(self.root)
            qr_window.title("Your QR Code")
            qr_window.geometry("400x500")
            qr_window.transient(self.root)
            
            qr_pil = Image.open(qr_image_path)
            qr_pil_display = qr_pil.resize((300, 300), Image.Resampling.LANCZOS)
            qr_photo = ImageTk.PhotoImage(qr_pil_display)
            
            ttk.Label(qr_window, text="🔐 Vault QR Code", 
                     font=("Arial", 14, "bold")).pack(pady=10)
            
            qr_label = ttk.Label(qr_window, image=qr_photo)
            qr_label.image = qr_photo
            qr_label.pack(pady=10)
            
            ttk.Label(qr_window, text="Use this QR code to login via camera scan!", 
                     font=("Arial", 10, "italic")).pack(pady=10)
            
            def export_qr():
                file_path = filedialog.asksaveasfilename(
                    defaultextension=".png",
                    filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
                    initialfile="vault_qr_code.png"
                )
                if file_path:
                    qr_pil.save(file_path)
                    messagebox.showinfo("Success", f"QR code exported to:\n{file_path}")
            
            ttk.Button(qr_window, text="Export QR Code", command=export_qr, 
                      width=20).pack(pady=10)
            ttk.Button(qr_window, text="Close", command=qr_window.destroy, 
                      width=20).pack(pady=5)
        
        ttk.Button(button_frame, text="🔐 Add File to Vault", command=encrypt_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="📁 Add Folder to Vault", command=encrypt_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔓 Decrypt File", command=decrypt_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="📂 Decrypt Folder", command=decrypt_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑️ Delete File", command=delete_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔄 Refresh", command=refresh_file_list).pack(side=tk.LEFT, padx=5)
        
        # QR Code management buttons
        qr_buttons_frame = ttk.Frame(file_frame)
        qr_buttons_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(qr_buttons_frame, text="📱 Generate QR", command=generate_qr_code).pack(side=tk.LEFT, padx=5)
        ttk.Button(qr_buttons_frame, text="👁️ View QR Code", command=view_qr_code).pack(side=tk.LEFT, padx=5)
        ttk.Button(qr_buttons_frame, text="🚪 Logout", command=logout).pack(side=tk.RIGHT, padx=5)
    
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
