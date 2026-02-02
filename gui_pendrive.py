# -*- coding: utf-8 -*-
"""
GUI Module - Enhanced for Full Pendrive Protection Mode
Modern user interface with setup wizard and virtual file browser.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import os
import sys

from file_manager import FileManager
from auth import AuthManager
from crypto import CryptoManager
from behavior import BehaviorAnalyzer
from pendrive_protector import PendriveProtector
from qr_manager import QRManager
import threading  # For preventing GUI freeze during heavy operations


class ProgressDialog:
    """Windows-style progress dialog for file operations."""
    
    def __init__(self, parent, title="Processing...", max_value=100):
        self.cancelled = False
        
        # Create toplevel window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("450x180")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center on screen
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() - 450) // 2
        y = (self.dialog.winfo_screenheight() - 180) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        # Configure style
        self.dialog.configure(bg="#2c3e50")
        
        # Title label
        self.title_label = tk.Label(
            self.dialog,
            text=title,
            font=("Arial", 11, "bold"),
            bg="#2c3e50",
            fg="#ecf0f1"
        )
        self.title_label.pack(pady=(15, 5))
        
        # Current file label
        self.file_label = tk.Label(
            self.dialog,
            text="Preparing...",
            font=("Arial", 9),
            bg="#2c3e50",
            fg="#bdc3c7",
            wraplength=400
        )
        self.file_label.pack(pady=5)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            self.dialog,
            variable=self.progress_var,
            maximum=max_value,
            length=380,
            mode='determinate'
        )
        self.progress_bar.pack(pady=10)
        
        # Progress text (percentage and file count)
        self.progress_text = tk.Label(
            self.dialog,
            text="0%",
            font=("Arial", 10),
            bg="#2c3e50",
            fg="#3498db"
        )
        self.progress_text.pack()
        
        # Cancel button
        self.cancel_btn = ttk.Button(
            self.dialog,
            text="Cancel",
            command=self._cancel
        )
        self.cancel_btn.pack(pady=10)
        
        # Prevent closing via X button
        self.dialog.protocol("WM_DELETE_WINDOW", self._cancel)
    
    def update(self, current, total, filename=""):
        """Update progress display."""
        if self.cancelled:
            return False
        
        # Update progress bar
        self.progress_var.set(current)
        self.progress_bar.configure(maximum=total)
        
        # Update percentage and count
        percentage = int((current / total) * 100) if total > 0 else 0
        self.progress_text.configure(text=f"{percentage}% ({current}/{total} files)")
        
        # Update filename
        if filename:
            display_name = filename if len(filename) < 50 else filename[:47] + "..."
            self.file_label.configure(text=f"📄 {display_name}")
        
        # Process events to update display
        self.dialog.update()
        return True
    
    def _cancel(self):
        """Handle cancel button."""
        self.cancelled = True
        self.file_label.configure(text="Cancelling...")
        self.dialog.update()
    
    def close(self):
        """Close the dialog."""
        self.dialog.grab_release()
        self.dialog.destroy()


class SecureVaultGUI:
    """Main GUI application with pendrive protection support."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Secure USB Vault - Pendrive Protection")
        self.root.geometry("700x600")
        self.root.resizable(False, False)
        
        # State
        self.current_key = None
        self.is_authenticated = False
        self.pendrive_mode = True  # NEW: Enable full pendrive protection
        
        # Detect USB root dynamically from executable location
        # This ensures correct path even if drive letter changes
        try:
            # If running as .exe, use executable directory
            if getattr(sys, 'frozen', False):
                usb_root = Path(sys.executable).parent
            else:
                # If running as script, use script directory
                usb_root = Path(sys.argv[0]).resolve().parent
        except:
            # Fallback to current working directory
            usb_root = Path.cwd()
        
        print(f"[INFO] Detected USB root: {usb_root}")
        
        # Initialize backend modules with dynamic USB root
        self.file_manager = FileManager(usb_root)
        self.auth_manager = AuthManager()
        self.crypto_manager = CryptoManager()
        self.behavior_analyzer = BehaviorAnalyzer()
        self.qr_manager = QRManager()  # NEW: QR authentication
        self.pendrive_protector = PendriveProtector(
            usb_root,
            self.file_manager,
            self.crypto_manager
        )
        
        # Initialize vault structure
        # Don't init automatically if in pendrive mode
        if not self.pendrive_mode:
            self.file_manager.init_usb()
        
        # Configure styles
        self._configure_styles()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Check initial state
        self._check_initial_state()
    
    def _configure_styles(self):
        """Configure UI styles."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Colors
        bg_color = "#2c3e50"
        fg_color = "#ecf0f1"
        accent_color = "#3498db"
        
        # Root window
        self.root.configure(bg=bg_color)
        
        # Style configurations
        style.configure("TLabel", background=bg_color, foreground=fg_color, font=("Arial", 10))
        style.configure("Title.TLabel", font=("Arial", 18, "bold"))
        style.configure("Subtitle.TLabel", font=("Arial", 12))
        style.configure("TButton", font=("Arial", 10))
        style.configure("TEntry", font=("Arial", 11))
    
    def _check_initial_state(self):
        """Determine which screen to show on startup."""
        # Check if drive is already protected
        if self.pendrive_protector.is_protected():
            # Drive is protected, check for lockout
            is_locked, remaining_mins = self.behavior_analyzer.is_locked_out()
            if is_locked:
                self.show_lockout_screen(remaining_mins)
            elif self.auth_manager.is_first_time():
                self.show_password_setup_screen()
            else:
                self.show_login_screen()
        else:
            # Drive not protected - show setup wizard
            self.show_protection_setup_wizard()
    
    def clear_screen(self):
        """Clear all widgets from the screen."""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_protection_setup_wizard(self):
        """Show setup wizard for protecting the pendrive for the first time."""
        self.clear_screen()
        
        frame = tk.Frame(self.root, bg="#2c3e50")
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Title
        ttk.Label(frame, text="🔐 USB Drive Protection Setup", style="Title.TLabel").pack(pady=20)
        
        # Info
        info_text = (
            "Welcome to Secure USB Vault!\n\n"
            "This wizard will protect your entire USB drive.\n"
            "All files will be encrypted and hidden until you unlock with a password."
        )
        ttk.Label(frame, text=info_text, style="Subtitle.TLabel", justify=tk.CENTER).pack(pady=10)
        
        # Scan results
        scan_frame = tk.Frame(frame, bg="#34495e", padx=20, pady=15)
        scan_frame.pack(pady=20, fill=tk.X)
        
        existing_files = self.pendrive_protector.scan_existing_files()
        total_size = sum(size for _, size in existing_files)
        
        size_mb = total_size / (1024 * 1024)
        ttk.Label(
            scan_frame,
            text=f"📁 Found: {len(existing_files)} files ({size_mb:.1f} MB)",
            style="Subtitle.TLabel"
        ).pack()
        
        # Options
        options_frame = tk.Frame(frame, bg="#2c3e50")
        options_frame.pack(pady=10)
        
        encrypt_existing_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Encrypt existing files (recommended)",
            variable=encrypt_existing_var
        ).pack(anchor=tk.W, pady=5)
        
        # Password fields
        pwd_frame = tk.Frame(frame, bg="#2c3e50")
        pwd_frame.pack(pady=20)
        
        ttk.Label(pwd_frame, text="Create Password:").grid(row=0, column=0, sticky=tk.W, pady=5)
        password_entry = ttk.Entry(pwd_frame, show="*", width=25)
        password_entry.grid(row=0, column=1, padx=10, pady=5)
        
        ttk.Label(pwd_frame, text="Confirm Password:").grid(row=1, column=0, sticky=tk.W, pady=5)
        confirm_entry = ttk.Entry(pwd_frame, show="*", width=25)
        confirm_entry.grid(row=1, column=1, padx=10, pady=5)
        
        ttk.Label(pwd_frame, text="Password Hint:").grid(row=2, column=0, sticky=tk.W, pady=5)
        hint_entry = tk.Entry(pwd_frame, width=25, font=("Arial", 10), bg="#ecf0f1", fg="#2c3e50")
        hint_entry.grid(row=2, column=1, padx=10, pady=5)
        hint_entry.insert(0, "e.g., My pet's name + year")
        hint_entry.bind('<FocusIn>', lambda e: hint_entry.delete(0, tk.END) if hint_entry.get() == "e.g., My pet's name + year" else None)
        hint_entry.bind('<FocusOut>', lambda e: hint_entry.insert(0, "e.g., My pet's name + year") if not hint_entry.get() else None)
        
        hint_help = ttk.Label(
            pwd_frame, 
            text="💡 This hint will help you remember your password",
            font=("Arial", 8),
            foreground="#3498db"
        )
        hint_help.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))
        
        # Progress label
        progress_label = ttk.Label(frame, text="", style="Subtitle.TLabel")
        progress_label.pack(pady=10)
        
        # Buttons
        button_frame = tk.Frame(frame, bg="#2c3e50")
        button_frame.pack(pady=20)
        
        def start_protection():
            """Validate inputs and start protection in a thread."""
            password = password_entry.get()
            confirm = confirm_entry.get()
            
            if not password:
                messagebox.showerror("Error", "Please enter a password")
                return
            
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match")
                return
            
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters")
                return
            
            # Disable button
            protect_btn.config(state=tk.DISABLED)
            
            # Run the actual protection setup in a thread
            def run_protection():
                try:
                    # Progress callback (thread-safe)
                    def progress(current, total, message):
                        self.root.after(0, lambda: progress_label.config(text=f"[{current}/{total}] {message}"))
                    
                    # Set up password first (old system)
                    if self.auth_manager.set_password(password):
                        # NEW: Set up VMK with password and get QR data
                        VMK, qr_data = self.auth_manager.setup_vmk_with_password(password, self.crypto_manager)
                        
                        if VMK and qr_data:
                            # Save QR data for later display
                            self._qr_data = qr_data
                            
                            # Set current_key to VMK
                            self.current_key = VMK
                            
                            # Save password hint if provided (ignore placeholder)
                            hint = hint_entry.get().strip()
                            print(f"[DEBUG] Hint input value: '{hint}'")
                            if hint and hint != "e.g., My pet's name + year":
                                # Use vault_root from pendrive_protector for consistency
                                hint_file = self.pendrive_protector.vault_root / "config" / "hint.txt"
                                print(f"[DEBUG] Saving hint to: {hint_file}")
                                hint_file.parent.mkdir(parents=True, exist_ok=True)
                                with open(hint_file, 'w', encoding='utf-8') as f:
                                    f.write(hint)
                                print(f"[DEBUG] ✅ Successfully saved password hint")
                                print(f"[DEBUG] File exists after save: {hint_file.exists()}")
                            else:
                                print(f"[DEBUG] ⚠️ Hint not saved (empty or placeholder)")
                            
                            # Initialize protection
                            results = self.pendrive_protector.setup_protection(
                                password,
                                encrypt_existing=encrypt_existing_var.get(),
                                progress_callback=progress
                            )
                            
                            # Show results in main thread
                            if results["success"]:
                                def show_success_and_qr():
                                    messagebox.showinfo(
                                        "Success",
                                        f"✅ USB Drive Protected!\n\n"
                                        f"Files found: {results['files_found']}\n"
                                        f"Files encrypted: {results['files_encrypted']}\n\n"
                                        f"Your drive is now secure!"
                                    )
                                    # Show QR code after success message
                                    self.show_qr_code_window(qr_data)
                                
                                self.root.after(0, show_success_and_qr)
                            else:
                                errors = "\n".join(results["errors"][:3])  # Show first 3 errors
                                self.root.after(0, lambda: messagebox.showerror("Setup Error", f"Protection setup failed:\n{errors}"))
                                self.root.after(0, lambda: protect_btn.config(state=tk.NORMAL))
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Error", "Failed to set password"))
                        self.root.after(0, lambda: protect_btn.config(state=tk.NORMAL))
                except Exception as e:
                    print(f"[ERROR] Exception in protection thread: {e}")
                    import traceback
                    traceback.print_exc()
                    self.root.after(0, lambda: messagebox.showerror("Error", f"Protection failed: {str(e)}"))
                    self.root.after(0, lambda: protect_btn.config(state=tk.NORMAL))
            
            # Start thread
            threading.Thread(target=run_protection, daemon=True).start()
        
        protect_btn = ttk.Button(button_frame, text="🔒 Protect Drive", command=start_protection)
        protect_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Cancel", command=self.root.quit).pack(side=tk.LEFT, padx=5)
    
    def show_password_setup_screen(self):
        """Show password setup screen (legacy mode or after protection setup)."""
        # This is now only used in non-pendrive mode
        # In pendrive mode, password is set during protection setup
        self.clear_screen()
        
        frame = tk.Frame(self.root, bg="#2c3e50")
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        ttk.Label(frame, text="🔐 Create Vault Password", style="Title.TLabel").pack(pady=20)
        
        # Password fields
        ttk.Label(frame, text="Password:").pack(pady=(10, 5))
        password_entry = ttk.Entry(frame, show="*", width=30)
        password_entry.pack(pady=5)
        
        ttk.Label(frame, text="Confirm Password:").pack(pady=(10, 5))
        confirm_entry = ttk.Entry(frame, show="*", width=30)
        confirm_entry.pack(pady=5)
        
        # Strength indicator
        strength_label = ttk.Label(frame, text="Password Strength: ", style="Subtitle.TLabel")
        strength_label.pack(pady=10)
        
        def check_strength(*args):
            pwd = password_entry.get()
            if len(pwd) < 6:
                strength_label.config(text="Password Strength: 🔴 Weak", foreground="#e74c3c")
            elif len(pwd) < 10:
                strength_label.config(text="Password Strength: 🟡 Medium", foreground="#f39c12")
            else:
                strength_label.config(text="Password Strength: 🟢 Strong", foreground="#2ecc71")
        
        password_entry.bind('<KeyRelease>', check_strength)
        
        def setup_password():
            password = password_entry.get()
            confirm = confirm_entry.get()
            
            if not password:
                messagebox.showerror("Error", "Please enter a password")
                return
            
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match")
                return
            
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters")
                return
            
            if self.auth_manager.set_password(password):
                messagebox.showinfo("Success", "Password set successfully!")
                self.show_login_screen()
            else:
                messagebox.showerror("Error", "Failed to set password")
        
        ttk.Button(frame, text="Create Vault", command=setup_password).pack(pady=20)
    
    def show_qr_code_window(self, qr_data):
        """Display QR code for user to scan and save."""
        qr_window = tk.Toplevel(self.root)
        qr_window.title("📱 QR Login Code")
        qr_window.geometry("500x650")
        qr_window.resizable(False, False)
        qr_window.configure(bg="#2c3e50")
        
        # Center window
        qr_window.update_idletasks()
        x = (qr_window.winfo_screenwidth() - 500) // 2
        y = (qr_window.winfo_screenheight() - 650) // 2
        qr_window.geometry(f"+{x}+{y}")
        
        # Title
        title_frame = tk.Frame(qr_window, bg="#27ae60", height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        
        tk.Label(
            title_frame,
            text="🎉 Setup Complete!",
            font=("Arial", 18, "bold"),
            bg="#27ae60",
            fg="white"
        ).pack(expand=True)
        
        # Content
        content_frame = tk.Frame(qr_window, bg="#2c3e50")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
        
        # Instructions
        tk.Label(
            content_frame,
            text="Your QR Login Code:",
            font=("Arial", 14, "bold"),
            bg="#2c3e50",
            fg="white"
        ).pack(pady=(0, 10))
        
        # QR Code
        qr_img = self.qr_manager.generate_qr_for_display(qr_data, size=(300, 300))
        qr_label = tk.Label(content_frame, image=qr_img, bg="white", bd=0)
        qr_label.image = qr_img  # Keep reference
        qr_label.pack(pady=10)
        
        # Info text
        info_text = (
            "📱 Scan this QR code with your phone camera\n"
            "and save the image to your photo gallery.\n\n"
            "🔓 You can use it to unlock your vault instantly!\n"
            "🔑 Your password still works as backup."
        )
        
        tk.Label(
            content_frame,
            text=info_text,
            font=("Arial", 10),
            bg="#2c3e50",
            fg="#ecf0f1",
            justify=tk.CENTER
        ).pack(pady=10)
        
        # Buttons
        button_frame = tk.Frame(content_frame, bg="#2c3e50")
        button_frame.pack(pady=20)
        
        def save_qr():
            from tkinter import filedialog
            filepath = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG Image", "*.png")],
                initialfile="vault_qr_code.png"
            )
            if filepath:
                if self.qr_manager.save_qr_to_file(qr_data, filepath):
                    messagebox.showinfo("Saved", f"QR code saved to:\n{filepath}")
        
        def done():
            qr_window.destroy()
            self.show_login_screen()
        
        tk.Button(
            button_frame,
            text="💾 Save QR Image",
            command=save_qr,
            bg="#3498db",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=20,
            pady=10,
            relief=tk.FLAT,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            button_frame,
            text="✅ Done",
            command=done,
            bg="#27ae60",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=30,
            pady=10,
            relief=tk.FLAT,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=5)
    
    def show_login_screen(self):
        """Show login screen."""
        self.clear_screen()
        
        frame = tk.Frame(self.root, bg="#2c3e50")
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Title
        title_text = "🔒 USB Drive Locked" if self.pendrive_mode else "🔒 Vault Locked"
        ttk.Label(frame, text=title_text, style="Title.TLabel").pack(pady=20)
        
        subtitle_text = "Enter password to unlock drive" if self.pendrive_mode else "Enter password to unlock vault"
        ttk.Label(frame, text=subtitle_text, style="Subtitle.TLabel").pack(pady=5)
        
        # Check for recent failed attempts
        failed_attempts = self.auth_manager.count_failed_attempts(minutes=5)
        if failed_attempts > 0:
            warning_label = ttk.Label(
                frame,
                text=f"⚠️ {failed_attempts} failed attempts in last 5 minutes",
                foreground="#f39c12",
                background="#2c3e50"
            )
            warning_label.pack(pady=5)
        
        # Show password hint if available (only after failed attempts for security)
        # Use vault_root from pendrive_protector for consistency
        hint_file = self.pendrive_protector.vault_root / "config" / "hint.txt"
        print(f"[DEBUG] Checking for hint file at: {hint_file}")
        print(f"[DEBUG] Hint file exists: {hint_file.exists()}")
        
        # Security: Only show hint after at least 1 failed attempt
        if failed_attempts >= 1 and hint_file.exists():
            try:
                with open(hint_file, 'r', encoding='utf-8') as f:
                    hint = f.read().strip()
                print(f"[DEBUG] Loaded hint: {hint}")
                if hint:
                    # Hint container with visible border
                    hint_frame = tk.Frame(frame, bg="#2980b9", padx=2, pady=2)
                    hint_frame.pack(pady=15)
                    
                    hint_inner = tk.Frame(hint_frame, bg="#34495e", padx=20, pady=12)
                    hint_inner.pack()
                    
                    tk.Label(
                        hint_inner, 
                        text="💡 PASSWORD HINT:", 
                        font=("Arial", 10, "bold"),
                        bg="#34495e",
                        fg="#f1c40f"
                    ).pack()
                    
                    tk.Label(
                        hint_inner,
                        text=hint,
                        font=("Arial", 12),
                        bg="#34495e",
                        fg="#3498db",
                        wraplength=300
                    ).pack(pady=(8, 0))
            except Exception as e:
                print(f"[DEBUG] ❌ Error loading hint: {e}")
                import traceback
                traceback.print_exc()
        elif failed_attempts == 0:
            print(f"[DEBUG] ℹ️ Hint hidden - no failed attempts yet (security)")
        else:
            print(f"[DEBUG] ⚠️ Hint file not found - no hint will be displayed")
        
        # Password entry
        ttk.Label(frame, text="Password:").pack(pady=(20, 5))
        password_entry = ttk.Entry(frame, show="*", width=30)
        password_entry.pack(pady=5)
        password_entry.focus()
        
        def attempt_login():
            password = password_entry.get()
            
            if not password:
                messagebox.showerror("Error", "Please enter a password")
                return
            
            # Check behavior analysis first
            allow, reason = self.behavior_analyzer.should_allow_access()
            if not allow:
                messagebox.showerror("Access Denied", reason)
                is_locked, remaining_mins = self.behavior_analyzer.is_locked_out()
                if is_locked:
                    self.show_lockout_screen(remaining_mins)
                return
            
            # NEW: Use VMK authentication if available, otherwise fall back to old method
            if self.auth_manager.has_vmk():
                # Unlock VMK with password
                VMK = self.auth_manager.unlock_with_password(password, self.crypto_manager)
                if VMK:
                    self.current_key = VMK
                    self.is_authenticated = True
                    
                    # Unlock virtual browser in pendrive mode
                    if self.pendrive_mode:
                        self.pendrive_protector.virtual_browser.unlock(self.current_key)
                    
                    # Show appropriate screen
                    if self.pendrive_mode:
                        self.show_virtual_browser_screen()
                    else:
                        self.show_file_manager_screen()
                else:
                    messagebox.showerror("Error", "❌ Incorrect password")
                    password_entry.delete(0, tk.END)
            else:
                # Fallback to old password verification (backwards compatibility)
                if self.auth_manager.verify_password(password):
                    # Derive encryption key
                    self.current_key = self.crypto_manager.derive_key(password)
                    self.is_authenticated = True
                    
                    # Unlock virtual browser in pendrive mode
                    if self.pendrive_mode:
                        self.pendrive_protector.virtual_browser.unlock(self.current_key)
                    
                    # Show appropriate screen
                    if self.pendrive_mode:
                        self.show_virtual_browser_screen()
                    else:
                        self.show_file_manager_screen()
                else:
                    messagebox.showerror("Error", "❌ Incorrect password")
                    password_entry.delete(0, tk.END)
        
        def scan_qr_login():
            """Open QR scanner for passwordless login."""
            self.show_qr_scanner()
        
        # Login buttons
        button_frame = tk.Frame(frame, bg="#2c3e50")
        button_frame.pack(pady=20)
        
        ttk.Button(button_frame, text="🔑 Unlock with Password", command=attempt_login).pack(pady=5)
        password_entry.bind('<Return>', lambda e: attempt_login())
        
        # Only show QR button if VMK is set up
        if self.auth_manager.has_vmk():
            ttk.Label(frame, text="─── OR ───", style="Subtitle.TLabel").pack(pady=10)
            
            tk.Button(
                frame,
                text="📱 Scan QR Code to Unlock",
                command=scan_qr_login,
                bg="#3498db",
                fg="white",
                font=("Arial", 11, "bold"),
                padx=20,
                pady=10,
                relief=tk.FLAT,
                cursor="hand2"
            ).pack(pady=10)
    
    def show_lockout_screen(self, remaining_mins):
        """Show lockout screen."""
        self.clear_screen()
        
        frame = tk.Frame(self.root, bg="#2c3e50")
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        ttk.Label(frame, text="🚨 System Locked", style="Title.TLabel", foreground="#e74c3c").pack(pady=20)
        
        message = (
            f"Suspicious behavior detected!\n\n"
            f"System is locked for security.\n"
            f"Remaining time: {remaining_mins} minutes\n\n"
            f"Please wait before trying again."
        )
        ttk.Label(frame, text=message, style="Subtitle.TLabel", justify=tk.CENTER).pack(pady=20)
        
        def check_status():
            is_locked, mins = self.behavior_analyzer.is_locked_out()
            if is_locked:
                messagebox.showinfo("Still Locked", f"Lockout expires in {mins} minutes")
            else:
                messagebox.showinfo("Unlocked", "Lockout has expired. You may try again.")
                self.show_login_screen()
        
        ttk.Button(frame, text="Check Status", command=check_status).pack(pady=20)
    
    def show_qr_scanner(self):
        """Show QR code scanner window with camera feed."""
        from PIL import Image, ImageTk
        
        scanner_window = tk.Toplevel(self.root)
        scanner_window.title("📷 Scan QR Code")
        scanner_window.geometry("500x600")
        scanner_window.resizable(False, False)
        scanner_window.configure(bg="#2c3e50")
        scanner_window.grab_set()  # Modal
        
        # Center window
        scanner_window.update_idletasks()
        x = (scanner_window.winfo_screenwidth() - 500) // 2
        y = (scanner_window.winfo_screenheight() - 600) // 2
        scanner_window.geometry(f"+{x}+{y}")
        
        # Title
        title_frame = tk.Frame(scanner_window, bg="#3498db", height=60)
        title_frame.pack(fill=tk.X)
        title_frame.pack_propagate(False)
        
        tk.Label(
            title_frame,
            text="📱 Scan QR Code to Unlock",
            font=("Arial", 16, "bold"),
            bg="#3498db",
            fg="white"
        ).pack(expand=True)
        
        # Camera preview
        camera_label = tk.Label(scanner_window, bg="#000000")
        camera_label.pack(pady=20, padx=20)
        
        # Status label
        status_label = tk.Label(
            scanner_window,
            text="🔍 Looking for QR code...",
            font=("Arial", 11),
            bg="#2c3e50",
            fg="#ecf0f1"
        )
        status_label.pack(pady=10)
        
        # Cancel button
        def cancel_scan():
            nonlocal scanning
            scanning = False
            scanner_window.destroy()
        
        tk.Button(
            scanner_window,
            text="❌ Cancel",
            command=cancel_scan,
            bg="#e74c3c",
            fg="white",
            font=("Arial", 11, "bold"),
            padx=30,
            pady=10,
            relief=tk.FLAT,
            cursor="hand2"
        ).pack(pady=20)
        
        # Start scanning in thread
        scanning = True
        
        def scan_thread():
            def on_frame(pil_img):
                # Display frame
                resized = pil_img.resize((460, 345), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(resized)
                scanner_window.after(0, lambda: camera_label.config(image=photo))
                camera_label.image = photo  # Keep reference
            
            def on_status(msg):
                scanner_window.after(0, lambda: status_label.config(text=msg))
            
            # Scan QR code
            qr_data = self.qr_manager.scan_qr_from_camera(
                timeout_seconds=30,
                on_frame=on_frame,
                on_status=on_status
            )
            
            def handle_result():
                if not qr_data:
                    if scanning:  # Only show if user didn't cancel
                        messagebox.showinfo(
                            "Timeout",
                            "QR scan timed out.\nPlease use password to unlock."
                        )
                    scanner_window.destroy()
                    return
                
                # Unlock with QR
                VMK = self.auth_manager.unlock_with_qr(qr_data, self.crypto_manager)
                scanner_window.destroy()
                
                if VMK:
                    # Success!
                    self.current_key = VMK
                    self.is_authenticated = True
                    
                    # Unlock virtual browser
                    if self.pendrive_mode:
                        self.pendrive_protector.virtual_browser.unlock(self.current_key)
                    
                    # Show appropriate screen
                    if self.pendrive_mode:
                        self.show_virtual_browser_screen()
                    else:
                        self.show_file_manager_screen()
                else:
                    messagebox.showerror(
                        "QR Error",
                        "❌ Invalid QR code or wrong vault.\nPlease use the correct QR code or password."
                    )
                    self.show_login_screen()
            
            scanner_window.after(0, handle_result)
        
        threading.Thread(target=scan_thread, daemon=True).start()
    
    def show_virtual_browser_screen(self):
        """Show virtual file browser (pendrive mode)."""
        self.clear_screen()
        
        main_frame = tk.Frame(self.root, bg="#2c3e50")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg="#34495e", padx=15, pady=10)
        header_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(header_frame, text="🔓 USB Drive Unlocked", style="Title.TLabel").pack(side=tk.LEFT)
        
        # Security status
        analysis = self.behavior_analyzer.analyze_access_pattern()
        risk_level = analysis['risk_level']
        risk_colors = {"LOW": "#2ecc71", "MEDIUM": "#f39c12", "HIGH": "#e67e22", "CRITICAL": "#e74c3c"}
        ttk.Label(
            header_frame,
            text=f"Security: {risk_level}",
            foreground=risk_colors.get(risk_level, "#ecf0f1"),
            background="#34495e"
        ).pack(side=tk.RIGHT)
        
        # Get folder tree
        try:
            folder_tree = self.pendrive_protector.virtual_browser.get_folder_tree()
            
            # Main content area with two panels
            content_frame = tk.Frame(main_frame, bg="#2c3e50")
            content_frame.pack(fill=tk.BOTH, expand=True)
            
            # Files list (main view)
            files_frame = tk.LabelFrame(content_frame, text="📄 Files in Vault", bg="#2c3e50", fg="#ecf0f1", padx=10, pady=10)
            files_frame.pack(fill=tk.BOTH, expand=True)
            
            # Create listbox with scrollbar
            list_frame = tk.Frame(files_frame, bg="#2c3e50")
            list_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = tk.Scrollbar(list_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            file_list = tk.Listbox(
                list_frame,
                yscrollcommand=scrollbar.set,
                selectmode=tk.EXTENDED,  # Enable multi-select (Ctrl+Click, Shift+Click)
                font=("Arial", 11),
                bg="#34495e",
                fg="#ecf0f1",
                selectbackground="#3498db",
                height=12
            )
            file_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.config(command=file_list.yview)
            
            # Store file IDs for selection
            self.file_ids = []
            
            # Populate files from all folders
            total_files = 0
            for folder_path, folder_data in folder_tree.items():
                for file_id, file_info in folder_data['files']:
                    size_kb = file_info['size'] / 1024
                    if size_kb > 1024:
                        size_str = f"{size_kb/1024:.1f} MB"
                    else:
                        size_str = f"{size_kb:.1f} KB"
                    
                    display_text = f"📄 {file_info['name']}  ({size_str}) - [{folder_path}]"
                    file_list.insert(tk.END, display_text)
                    self.file_ids.append(file_id)
                    total_files += 1
            
            if total_files == 0:
                file_list.insert(tk.END, "📭 No files in vault yet")
                file_list.insert(tk.END, "")
                file_list.insert(tk.END, "Click '➕ Add Files' to encrypt and add files")
            
            # Status bar
            status_frame = tk.Frame(main_frame, bg="#34495e", padx=10, pady=5)
            status_frame.pack(fill=tk.X, pady=(10, 0))
            
            ttk.Label(
                status_frame,
                text=f"Total: {total_files} files",
                background="#34495e",
                foreground="#ecf0f1"
            ).pack(side=tk.LEFT)
            
            # Multi-select hint
            ttk.Label(
                status_frame,
                text="💡 Tip: Ctrl+Click or Shift+Click to select multiple files",
                background="#34495e",
                foreground="#3498db",
                font=("Arial", 9, "italic")
            ).pack(side=tk.RIGHT)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file tree: {e}")
            self.file_ids = []
        
        # Buttons
        button_frame = tk.Frame(main_frame, bg="#2c3e50")
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        def get_selected_files():
            """Get all selected file IDs (supports multi-select)."""
            selection = file_list.curselection()
            if not selection:
                messagebox.showwarning("No Selection", "Please select at least one file")
                return []
            
            selected_ids = []
            for idx in selection:
                if idx < len(self.file_ids):
                    selected_ids.append(self.file_ids[idx])
            return selected_ids
        
        def open_file():
            """Decrypt and open selected file(s)."""
            file_ids = get_selected_files()
            if not file_ids:
                return
            
            # Limit to avoid opening too many files
            if len(file_ids) > 10:
                if not messagebox.askyesno("Confirm", f"Open {len(file_ids)} files? This may take a while."):
                    return
            
            temp_path = self.file_manager.temp_path
            temp_path.mkdir(parents=True, exist_ok=True)
            
            success_count = 0
            for file_id in file_ids:
                file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
                if file_info and self.pendrive_protector.virtual_browser.open_file(file_id, temp_path):
                    decrypted_file = temp_path / file_info['name']
                    # Try to open with default application
                    try:
                        import subprocess
                        subprocess.Popen(['start', '', str(decrypted_file)], shell=True)
                    except:
                        pass
                    success_count += 1
            
            if success_count > 0:
                messagebox.showinfo(
                    "Files Decrypted",
                    f"✅ {success_count}/{len(file_ids)} file(s) decrypted to:\n{temp_path}\n\n"
                    f"Files will be deleted when you Lock Drive."
                )
            else:
                messagebox.showerror("Error", "Failed to decrypt files")
        
        def export_file():
            """Export (decrypt and save) selected file(s) to chosen location."""
            file_ids = get_selected_files()
            if not file_ids:
                return
            
            # Ask where to save
            export_dir = filedialog.askdirectory(title="Select folder to export files to")
            if not export_dir:
                return
            
            # Export files (with threading for multiple files)
            def run_export():
                success_count = 0
                failed_files = []
                
                for file_id in file_ids:
                    file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
                    if file_info:
                        if self.pendrive_protector.virtual_browser.export_file(file_id, export_dir):
                            success_count += 1
                        else:
                            failed_files.append(file_info['name'])
                    else:
                        failed_files.append(f"Unknown (ID: {file_id})")
                
                # Show results
                msg = f"✅ Exported {success_count}/{len(file_ids)} file(s) to:\n{export_dir}\n\n"
                if failed_files:
                    msg += f"\n❌ Failed:\n" + "\n".join(failed_files[:3])
                msg += "\n\n⚠️ These are UNENCRYPTED copies!"
                
                if success_count > 0:
                    self.root.after(0, lambda: messagebox.showinfo("Export Complete", msg))
                else:
                    self.root.after(0, lambda: messagebox.showerror("Export Failed", "Failed to export any files"))
            
            # Run in thread if multiple files
            if len(file_ids) > 1:
                threading.Thread(target=run_export, daemon=True).start()
            else:
                run_export()
        
        def delete_file():
            """Delete selected file(s) from vault."""
            file_ids = get_selected_files()
            if not file_ids:
                return
            
            # Get file names for confirmation
            file_names = []
            for file_id in file_ids:
                file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
                if file_info:
                    file_names.append(file_info['name'])
            
            # Confirm deletion
            if len(file_ids) == 1:
                msg = f"⚠️ PERMANENTLY delete '{file_names[0]}'?\n\nThis cannot be undone!"
            else:
                msg = f"⚠️ PERMANENTLY delete {len(file_ids)} files?\n\nFiles:\n"
                msg += "\n".join(f"• {name}" for name in file_names[:5])
                if len(file_names) > 5:
                    msg += f"\n... and {len(file_names) - 5} more"
                msg += "\n\nThis cannot be undone!"
            
            if messagebox.askyesno("Confirm Delete", msg):
                success_count = 0
                for file_id in file_ids:
                    if self.pendrive_protector.virtual_browser.delete_file(file_id):
                        success_count += 1
                
                if success_count > 0:
                    messagebox.showinfo("Deleted", f"✅ {success_count}/{len(file_ids)} file(s) deleted from vault")
                    self.show_virtual_browser_screen()  # Refresh
                else:
                    messagebox.showerror("Error", "Failed to delete files")
        
        def add_files():
            """Select and add files to vault (runs in thread to prevent GUI freeze)."""
            file_paths = filedialog.askopenfilenames(title="Select files to add to vault")
            if file_paths:
                total_files = len(file_paths)
                
                # Use progress dialog for multiple files
                if total_files > 1:
                    progress = ProgressDialog(
                        self.root,
                        title=f"🔐 Encrypting {total_files} Files",
                        max_value=total_files
                    )
                else:
                    progress = None
                
                # Run encryption in thread
                def run_encryption():
                    success_count = 0
                    failed_files = []
                    cancelled = False
                    
                    for i, file_path in enumerate(file_paths):
                        # Update progress if dialog exists
                        if progress:
                            if not progress.update(i + 1, total_files, Path(file_path).name):
                                cancelled = True
                                break
                        
                        try:
                            if self.pendrive_protector.virtual_browser.add_file(file_path, "Root", delete_source=True):
                                success_count += 1
                            else:
                                failed_files.append(Path(file_path).name)
                        except Exception as e:
                            failed_files.append(f"{Path(file_path).name} ({str(e)})")
                    
                    # Close progress dialog
                    if progress:
                        progress.close()
                    
                    # Show detailed results (in main thread)
                    if cancelled:
                        msg = f"⚠️ Operation cancelled!\n\n"
                        msg += f"Files encrypted: {success_count}\n"
                        msg += f"Files remaining: {total_files - success_count - len(failed_files)}"
                        self.root.after(0, lambda: messagebox.showwarning("Cancelled", msg))
                    elif success_count > 0:
                        msg = f"✅ Added {success_count} file(s) to vault\n"
                        if failed_files:
                            msg += f"\n❌ Failed: {len(failed_files)} file(s)\n" + "\n".join(failed_files[:3])
                        self.root.after(0, lambda: messagebox.showinfo("Success", msg))
                    else:
                        msg = "❌ Failed to add any files!\n\n"
                        if failed_files:
                            msg += "Errors:\n" + "\n".join(failed_files[:3])
                        self.root.after(0, lambda: messagebox.showerror("Error", msg))
                    
                    # Refresh screen
                    self.root.after(0, self.show_virtual_browser_screen)
                
                # Start thread
                threading.Thread(target=run_encryption, daemon=True).start()
        
        def add_folder():
            """Add entire folder to vault as a single encrypted package."""
            folder_path = filedialog.askdirectory(title="Select folder to add to vault")
            if folder_path:
                folder_path = Path(folder_path)
                
                # Count files first
                all_files = list(folder_path.rglob("*"))
                files_to_add = [f for f in all_files if f.is_file()]
                
                if not files_to_add:
                    messagebox.showwarning("Empty Folder", "No files found in the selected folder")
                    return
                
                # Confirm with user
                total_size = sum(f.stat().st_size for f in files_to_add) / (1024 * 1024)
                if not messagebox.askyesno(
                    "Confirm Add Folder",
                    f"📁 {folder_path.name}\n\n"
                    f"Files: {len(files_to_add)}\n"
                    f"Size: {total_size:.1f} MB\n\n"
                    f"The folder will be:\n"
                    f"1. Compressed into one ZIP file\n"
                    f"2. Encrypted as a single package\n"
                    f"3. Original folder DELETED\n\n"
                    f"Continue?"
                ):
                    return
                
                # Create progress dialog (indeterminate mode for ZIP)
                progress = ProgressDialog(
                    self.root,
                    title=f"🔐 Encrypting Folder: {folder_path.name}",
                    max_value=100
                )
                
                # Run folder encryption in thread
                def run_folder_encryption():
                    try:
                        # Progress callback
                        def update_progress(stage, message):
                            if stage == "zip":
                                progress.progress_var.set(30)
                                progress.progress_text.configure(text="Compressing...")
                            elif stage == "encrypt":
                                progress.progress_var.set(70)
                                progress.progress_text.configure(text="Encrypting...")
                            elif stage == "cleanup":
                                progress.progress_var.set(90)
                                progress.progress_text.configure(text="Cleaning up...")
                            
                            progress.file_label.configure(text=message)
                            progress.dialog.update()
                        
                        # Use new folder encryption method
                        success = self.pendrive_protector.virtual_browser.add_folder(
                            str(folder_path),
                            delete_source=True,
                            progress_callback=update_progress
                        )
                        
                        # Close progress dialog
                        progress.close()
                        
                        # Show results (in main thread)
                        if success:
                            self.root.after(0, lambda: messagebox.showinfo(
                                "Folder Added",
                                f"✅ Folder encrypted successfully!\n\n"
                                f"📁 {folder_path.name}\n"
                                f"📄 {len(files_to_add)} files compressed\n"
                                f"📦 Stored as: {folder_path.name}.zip\n\n"
                                f"Original folder deleted."
                            ))
                        else:
                            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to encrypt folder: {folder_path.name}"))
                        
                        # Refresh screen
                        self.root.after(0, self.show_virtual_browser_screen)
                    except Exception as e:
                        print(f"[ERROR] Exception in folder encryption thread: {e}")
                        import traceback
                        traceback.print_exc()
                        progress.close()
                        self.root.after(0, lambda: messagebox.showerror("Error", f"Folder encryption failed: {str(e)}"))
                
                # Start thread
                threading.Thread(target=run_folder_encryption, daemon=True).start()
        
        def lock_drive():
            self.file_manager.clean_temp()
            self.pendrive_protector.virtual_browser.lock()
            self.is_authenticated = False
            self.current_key = None
            self.show_login_screen()  # Switch screen first
            messagebox.showinfo("Locked", "✅ Drive locked securely.\nTemporary files cleaned.")
        
        # File operation buttons (row 1)
        file_btn_frame = tk.Frame(button_frame, bg="#2c3e50")
        file_btn_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(file_btn_frame, text="📂 Open File", command=open_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_btn_frame, text="💾 Export to PC", command=export_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_btn_frame, text="🗑️ Delete File", command=delete_file).pack(side=tk.LEFT, padx=5)
        
        # Main action buttons (row 2)
        action_btn_frame = tk.Frame(button_frame, bg="#2c3e50")
        action_btn_frame.pack(fill=tk.X)
        
        ttk.Button(action_btn_frame, text="➕ Add Files", command=add_files).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_btn_frame, text="📁 Add Folder", command=add_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_btn_frame, text="🔄 Refresh", command=self.show_virtual_browser_screen).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_btn_frame, text="🔒 Lock Drive", command=lock_drive).pack(side=tk.LEFT, padx=5)
        
        # Double-click to open
        def on_double_click(event):
            open_file()
        
        file_list.bind('<Double-Button-1>', on_double_click)
    
    # Keep the old file manager screen for non-pendrive mode
    def show_file_manager_screen(self):
        """Show file manager screen (legacy non-pendrive mode)."""
        # (Existing file manager code - keeping for compatibility)
        pass
    
    def on_closing(self):
        """Handle window close event."""
        if self.is_authenticated:
            if messagebox.askokcancel("Quit", "Lock drive and exit?"):
                self.file_manager.clean_temp()
                self.root.destroy()
        else:
            self.root.destroy()
    
    def run(self):
        """Run the GUI application."""
        self.root.mainloop()


# Entry point
if __name__ == "__main__":
    app = SecureVaultGUI()
    app.run()
