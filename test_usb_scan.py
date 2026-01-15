"""
Quick Test Script for USB Drive
Run this from D:\ drive to test file detection
"""

from pathlib import Path
import sys

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

from pendrive_protector import PendriveProtector
from file_manager import FileManager
from crypto import CryptoManager

print("="*50)
print("USB DRIVE TEST SCRIPT")
print("="*50)
print()

# Get current directory (should be D:\)
drive_path = Path.cwd()
print(f"Current directory: {drive_path}")
print()

# Initialize
file_manager = FileManager()
crypto_manager = CryptoManager()
protector = PendriveProtector(drive_path, file_manager, crypto_manager)

# Scan for files
print("Scanning for files...")
files = protector.scan_existing_files()

print(f"\nFound {len(files)} files:")
for file_path, size in files:
    size_kb = size / 1024
    print(f"  - {file_path.name} ({size_kb:.1f} KB)")

print("\nFiles by type:")
pdf_files = [f for f, s in files if f.suffix == '.pdf']
txt_files = [f for f, s in files if f.suffix == '.txt']
py_files = [f for f, s in files if f.suffix == '.py']

print(f"  PDF files: {len(pdf_files)}")
print(f"  TXT files: {len(txt_files)}")
print(f"  PY files: {len(py_files)} (these will be excluded)")

print("\n" + "="*50)
