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
        
        # Initialize backend modules
        self.file_manager = FileManager()
        self.auth_manager = AuthManager()
        self.crypto_manager = CryptoManager()
        self.behavior_analyzer = BehaviorAnalyzer()
        self.pendrive_protector = PendriveProtector(
            Path.cwd(),  # This should be the USB drive root (D:\)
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
            
            # Progress callback
            def progress(current, total, message):
                progress_label.config(text=f"[{current}/{total}] {message}")
                self.root.update()
            
            # Set up password first
            if self.auth_manager.set_password(password):
                # Save password hint if provided (ignore placeholder)
                hint = hint_entry.get().strip()
                if hint and hint != "e.g., My pet's name + year":
                    hint_file = self.file_manager.vault_path / "config" / "hint.txt"
                    hint_file.parent.mkdir(parents=True, exist_ok=True)
                    with open(hint_file, 'w', encoding='utf-8') as f:
                        f.write(hint)
                    print(f"Saved password hint to: {hint_file}")
                
                # Initialize protection
                results = self.pendrive_protector.setup_protection(
                    password,
                    encrypt_existing=encrypt_existing_var.get(),
                    progress_callback=progress
                )
                
                if results["success"]:
                    messagebox.showinfo(
                        "Success",
                        f"✅ USB Drive Protected!\n\n"
                        f"Files found: {results['files_found']}\n"
                        f"Files encrypted: {results['files_encrypted']}\n\n"
                        f"Your drive is now secure!"
                    )
                    self.show_login_screen()
                else:
                    errors = "\n".join(results["errors"][:3])  # Show first 3 errors
                    messagebox.showerror("Setup Error", f"Protection setup failed:\n{errors}")
                    protect_btn.config(state=tk.NORMAL)
            else:
                messagebox.showerror("Error", "Failed to set password")
                protect_btn.config(state=tk.NORMAL)
        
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
        
        # Show password hint if available
        hint_file = self.file_manager.vault_path / "config" / "hint.txt"
        if hint_file.exists():
            try:
                with open(hint_file, 'r', encoding='utf-8') as f:
                    hint = f.read().strip()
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
                print(f"Error loading hint: {e}")
        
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
            
            # Verify password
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
        
        ttk.Button(frame, text="Unlock", command=attempt_login).pack(pady=20)
        password_entry.bind('<Return>', lambda e: attempt_login())
    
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
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file tree: {e}")
            self.file_ids = []
        
        # Buttons
        button_frame = tk.Frame(main_frame, bg="#2c3e50")
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        def get_selected_file():
            """Get the selected file ID."""
            selection = file_list.curselection()
            if not selection:
                messagebox.showwarning("No Selection", "Please select a file first")
                return None
            
            idx = selection[0]
            if idx >= len(self.file_ids):
                return None
            return self.file_ids[idx]
        
        def open_file():
            """Decrypt and open selected file."""
            file_id = get_selected_file()
            if not file_id:
                return
            
            # Get file info
            file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
            if not file_info:
                messagebox.showerror("Error", "File not found in vault")
                return
            
            # Decrypt to temp folder
            temp_path = self.file_manager.temp_path
            temp_path.mkdir(parents=True, exist_ok=True)
            
            if self.pendrive_protector.virtual_browser.open_file(file_id, temp_path):
                decrypted_file = temp_path / file_info['name']
                messagebox.showinfo(
                    "File Decrypted",
                    f"✅ File decrypted to:\n{decrypted_file}\n\n"
                    f"Open the file from the temp folder.\n"
                    f"It will be deleted when you Lock Drive."
                )
                # Try to open with default application
                try:
                    import subprocess
                    subprocess.Popen(['start', '', str(decrypted_file)], shell=True)
                except:
                    pass
            else:
                messagebox.showerror("Error", "Failed to decrypt file")
        
        def export_file():
            """Export (decrypt and save) selected file to chosen location."""
            file_id = get_selected_file()
            if not file_id:
                return
            
            # Get file info
            file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
            if not file_info:
                messagebox.showerror("Error", "File not found in vault")
                return
            
            # Ask where to save
            export_dir = filedialog.askdirectory(title="Select folder to export file to")
            if export_dir:
                if self.pendrive_protector.virtual_browser.export_file(file_id, export_dir):
                    messagebox.showinfo(
                        "Exported",
                        f"✅ File exported to:\n{Path(export_dir) / file_info['name']}\n\n"
                        f"⚠️ This is an UNENCRYPTED copy!"
                    )
                else:
                    messagebox.showerror("Error", "Failed to export file")
        
        def delete_file():
            """Delete selected file from vault."""
            file_id = get_selected_file()
            if not file_id:
                return
            
            # Get file info
            file_info = self.pendrive_protector.virtual_browser.manifest.get_file_info(file_id)
            if not file_info:
                messagebox.showerror("Error", "File not found in vault")
                return
            
            # Confirm deletion
            if messagebox.askyesno(
                "Confirm Delete",
                f"⚠️ PERMANENTLY delete '{file_info['name']}'?\n\n"
                f"This cannot be undone!"
            ):
                if self.pendrive_protector.virtual_browser.delete_file(file_id):
                    messagebox.showinfo("Deleted", f"✅ File deleted from vault")
                    self.show_virtual_browser_screen()  # Refresh
                else:
                    messagebox.showerror("Error", "Failed to delete file")
        
        def add_files():
            file_paths = filedialog.askopenfilenames(title="Select files to add to vault")
            if file_paths:
                success_count = 0
                failed_files = []
                
                for file_path in file_paths:
                    try:
                        if self.pendrive_protector.virtual_browser.add_file(file_path, "Root", delete_source=True):
                            success_count += 1
                        else:
                            failed_files.append(Path(file_path).name)
                    except Exception as e:
                        failed_files.append(f"{Path(file_path).name} ({str(e)})")
                
                # Show detailed results
                if success_count > 0:
                    msg = f"✅ Added {success_count} file(s) to vault\n"
                    if failed_files:
                        msg += f"\n❌ Failed: {len(failed_files)} file(s)\n" + "\n".join(failed_files[:3])
                    messagebox.showinfo("Success", msg)
                    self.show_virtual_browser_screen()  # Refresh
                else:
                    msg = "❌ Failed to add any files!\n\n"
                    if failed_files:
                        msg += "Errors:\n" + "\n".join(failed_files[:3])
                    messagebox.showerror("Error", msg)
        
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
