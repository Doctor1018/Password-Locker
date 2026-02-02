"""
Test script to verify encryption/decryption
Run this to check if files are being corrupted
"""

from pathlib import Path
from crypto import CryptoManager

# Test crypto operations
crypto = CryptoManager()

# Derive key from password
password = "test123"
key = crypto.derive_key(password)

print(f"Testing encryption/decryption...")
print(f"Key (hex): {key.hex()[:32]}...")

# Create a test file
test_file = Path("test_file.txt")
with open(test_file, 'w') as f:
    f.write("Hello World! This is a test file.\nLine 2\nLine 3\n")

print(f"✅ Created test file: {test_file}")
print(f"Original content:")
with open(test_file, 'r') as f:
    original_content = f.read()
    print(original_content)

# Encrypt the file
encrypted_file = Path("test_file.enc")
success = crypto.encrypt_file(test_file, encrypted_file, key, delete_source=False)

if success:
    print(f"✅ Encrypted to: {encrypted_file}")
    
    # Decrypt the file
    decrypted_file = Path("test_file_decrypted.txt")
    success2 = crypto.decrypt_file(encrypted_file, decrypted_file, key)
    
    if success2:
        print(f"✅ Decrypted to: {decrypted_file}")
        
        # Check if content matches
        with open(decrypted_file, 'r') as f:
            decrypted_content = f.read()
        
        print(f"\nDecrypted content:")
        print(decrypted_content)
        
        if original_content == decrypted_content:
            print("\n✅ SUCCESS! Content matches perfectly!")
        else:
            print("\n❌ CORRUPTION DETECTED!")
            print(f"Original length: {len(original_content)}")
            print(f"Decrypted length: {len(decrypted_content)}")
    else:
        print("❌ Decryption failed!")
else:
    print("❌ Encryption failed!")

# Cleanup
for file in [test_file, encrypted_file, decrypted_file]:
    if file.exists():
        file.unlink()
