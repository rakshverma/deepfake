"""
Two-Factor Authentication using TOTP (Time-based One-Time Password).
"""
import pyotp
import qrcode
from io import BytesIO
from PIL import Image
import base64


class TwoFactorAuth:
    """Handles TOTP-based two-factor authentication."""
    
    def __init__(self):
        pass
    
    def generate_secret(self) -> str:
        """Generate a new TOTP secret key."""
        return pyotp.random_base32()
    
    def get_totp_uri(self, username: str, secret: str, issuer: str = "DeepfakeAuth") -> str:
        """Generate TOTP provisioning URI for QR code."""
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(name=username, issuer_name=issuer)
    
    def generate_qr_code(self, username: str, secret: str) -> Image.Image:
        """Generate QR code image for TOTP setup."""
        uri = self.get_totp_uri(username, secret)
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to standard PIL Image
        pil_img = img.convert('RGB')
        return pil_img
    
    def verify_totp(self, secret: str, token: str) -> bool:
        """Verify a TOTP token."""
        totp = pyotp.TOTP(secret)
        return totp.verify(token, valid_window=1)  # Allow 1 time step variance
    
    def get_current_totp(self, secret: str) -> str:
        """Get current TOTP token (for testing)."""
        totp = pyotp.TOTP(secret)
        return totp.now()
