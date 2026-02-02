"""
QR Code Manager Module
Handles QR code generation and scanning for vault authentication.
"""

import json
import qrcode
import cv2
from pyzbar.pyzbar import decode
from PIL import Image, ImageTk
import io

class QRManager:
    """Manages QR code generation and scanning for authentication."""
    
    def __init__(self):
        """Initialize QR manager."""
        pass
    
    def generate_qr_image(self, qr_data):
        """
        Generate QR code image from data.
        
        Args:
            qr_data: Dictionary containing vault_id, token_id, token_secret
        
        Returns:
            PIL Image object
        """
        # Convert data to JSON string
        qr_string = json.dumps(qr_data)
        
        # Create QR code
        qr = qrcode.QRCode(
            version=1,  # Size (1 = smallest)
            error_correction=qrcode.constants.ERROR_CORRECT_H,  # High error correction
            box_size=10,
            border=4,
        )
        qr.add_data(qr_string)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        return img
    
    def generate_qr_for_display(self, qr_data, size=(300, 300)):
        """
        Generate QR code as PhotoImage for Tkinter display.
        
        Args:
            qr_data: Dictionary containing QR token data
            size: Tuple of (width, height) for display
        
        Returns:
            ImageTk.PhotoImage object
        """
        pil_img = self.generate_qr_image(qr_data)
        
        # Resize for display
        pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)
        
        # Convert to PhotoImage
        photo = ImageTk.PhotoImage(pil_img)
        
        return photo
    
    def save_qr_to_file(self, qr_data, filepath):
        """
        Save QR code as image file.
        
        Args:
            qr_data: Dictionary containing QR token data
            filepath: Path to save the image
        
        Returns:
            bool: True if successful
        """
        try:
            img = self.generate_qr_image(qr_data)
            img.save(filepath)
            return True
        except Exception as e:
            print(f"Error saving QR code: {e}")
            return False
    
    def scan_qr_from_camera(self, timeout_seconds=30, on_frame=None, on_status=None):
        """
        Scan QR code from camera with timeout.
        
        Args:
            timeout_seconds: Maximum time to scan (default 30s)
            on_frame: Callback(frame_image) called for each frame
            on_status: Callback(status_message) for status updates
        
        Returns:
            dict: Decoded QR data, or None if failed/timeout
        """
        import time
        
        start_time = time.time()
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            if on_status:
                on_status("Camera not available")
            return None
        
        result = None
        
        try:
            while time.time() - start_time < timeout_seconds:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Detect QR codes
                decoded_objects = decode(frame)
                
                if decoded_objects:
                    try:
                        # Parse QR data
                        qr_data = json.loads(decoded_objects[0].data.decode('utf-8'))
                        
                        # Validate QR structure
                        if all(key in qr_data for key in ['vault_id', 'token_id', 'token_secret', 'version']):
                            result = qr_data
                            if on_status:
                                on_status("QR Code detected!")
                            break
                        else:
                            if on_status:
                                on_status("Invalid QR code format")
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        if on_status:
                            on_status("Invalid QR code")
                
                # Send frame to callback for display
                if on_frame:
                    # Convert BGR to RGB
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(frame_rgb)
                    on_frame(pil_img)
                
                # Small delay for ~30 FPS
                time.sleep(0.03)
        
        finally:
            cap.release()
        
        return result
    
    def decode_qr_from_image(self, image_path):
        """
        Decode QR code from image file (for file upload option).
        
        Args:
            image_path: Path to image file
        
        Returns:
            dict: Decoded QR data, or None if failed
        """
        try:
            img = cv2.imread(str(image_path))
            decoded_objects = decode(img)
            
            if decoded_objects:
                qr_data = json.loads(decoded_objects[0].data.decode('utf-8'))
                
                # Validate structure
                if all(key in qr_data for key in ['vault_id', 'token_id', 'token_secret', 'version']):
                    return qr_data
            return None
        except Exception as e:
            print(f"Error decoding QR from image: {e}")
            return None


# Test code
if __name__ == "__main__":
    qr_mgr = QRManager()
    
    # Test QR generation
    test_data = {
        "vault_id": "test-vault-123",
        "token_id": "test-token-456",
        "token_secret": "a1b2c3d4e5f6",
        "version": 1
    }
    
    print("Generating test QR code...")
    img = qr_mgr.generate_qr_image(test_data)
    print(f"Generated QR: {img.size}")
    
    # Save to file
    qr_mgr.save_qr_to_file(test_data, "test_qr.png")
    print("Saved to test_qr.png")
