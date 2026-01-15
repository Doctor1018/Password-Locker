"""
Main Controller
Entry point and coordinator for the secure USB pendrive application.
This is the main executable that should be run to start the application.
"""

import sys
from pathlib import Path

# Ensure all modules can be imported
sys.path.insert(0, str(Path(__file__).parent))

try:
    from gui import SecureVaultGUI
except ImportError as e:
    print(f"Error importing GUI module: {e}")
    print("Please ensure all required modules are present:")
    print("  - gui.py")
    print("  - auth.py")
    print("  - crypto.py")
    print("  - file_manager.py")
    print("  - behavior.py")
    sys.exit(1)


def main():
    """Main entry point for the Secure USB Vault application."""
    print("=" * 50)
    print("  SECURE USB VAULT - Starting Application")
    print("=" * 50)
    print()
    
    try:
        # Initialize and run the GUI application
        app = SecureVaultGUI()
        app.run()
        
    except KeyboardInterrupt:
        print("\n\nApplication interrupted by user.")
        sys.exit(0)
        
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
        print("\nPlease check that:")
        print("  1. All required Python packages are installed (pip install -r requirements.txt)")
        print("  2. The application has write permissions to the current directory")
        print("  3. All module files are present and not corrupted")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
