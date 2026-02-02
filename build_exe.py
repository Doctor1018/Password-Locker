# Build script for creating standalone executable
# Run this to package the application as SecureVault.exe

import PyInstaller.__main__
import sys
from pathlib import Path

# Get the directory containing this script
script_dir = Path(__file__).parent

# PyInstaller arguments
args = [
    'gui_pendrive.py',                  # Entry point (corrected)
    '--name=SecureVault',               # Executable name
    '--onefile',                        # Single executable file (PORTABLE!)
    '--windowed',                       # No console window (GUI app)
    '--icon=NONE',                      # No custom icon (can add later)
    '--clean',                          # Clean cache
    '--noconfirm',                      # Overwrite without asking
    # Add all required modules
    '--hidden-import=tkinter',
    '--hidden-import=tkinter.ttk',
    '--hidden-import=tkinter.filedialog',
    '--hidden-import=tkinter.messagebox',
    '--hidden-import=cryptography',
    '--hidden-import=cryptography.hazmat.primitives.ciphers',
    '--hidden-import=cryptography.hazmat.primitives.kdf.pbkdf2',
    '--hidden-import=auth',
    '--hidden-import=crypto',
    '--hidden-import=file_manager',
    '--hidden-import=behavior',
    '--hidden-import=pendrive_protector',
    '--hidden-import=virtual_browser',
]

if __name__ == '__main__':
    print("=" * 60)
    print("  Building Secure USB Vault Executable")
    print("=" * 60)
    print()
    print("This may take a few minutes...")
    print()
    
    try:
        PyInstaller.__main__.run(args)
        print()
        print("=" * 60)
        print("  BUILD SUCCESSFUL!")
        print("=" * 60)
        print()
        print("The executable is located at:")
        print(f"  {script_dir / 'dist' / 'SecureVault.exe'}")
        print()
        print("To deploy to USB:")
        print("  1. Copy SecureVault.exe to the USB root")
        print("  2. Run SecureVault.exe from the USB drive")
        print("  3. The .vault folder will be created automatically")
        print()
        
    except Exception as e:
        print()
        print("=" * 60)
        print("  BUILD FAILED!")
        print("=" * 60)
        print()
        print(f"Error: {e}")
        print()
        print("Make sure PyInstaller is installed:")
        print("  pip install pyinstaller")
        sys.exit(1)
