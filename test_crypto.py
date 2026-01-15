from crypto import CryptoManager

# Initialize
crypto = CryptoManager()
password = "YourPassword"
key = crypto.derive_key(password)

print("🔑 Key derived from password")
print(f"Key (first 32 chars): {key.hex()[:32]}...\n")

# Encrypt a test file
print("🔒 Encrypting test.txt...")
success = crypto.encrypt_file("test.txt", ".vault/data/test.txt.enc", key)
if success:
    print("✅ File encrypted successfully!\n")

# Decrypt it back
print("🔓 Decrypting file...")
success = crypto.decrypt_file(".vault/data/test.txt.enc", "temp/test_decrypted.txt", key)
if success:
    print("✅ File decrypted successfully!")
    print("\n📄 Reading decrypted content:")
    with open("temp/test_decrypted.txt", 'r') as f:
        print(f.read())
