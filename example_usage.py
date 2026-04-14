#!/usr/bin/env python3
"""
Example script demonstrating the authentication system API usage.
"""
import cv2
import numpy as np
from src.auth import AuthenticationSystem


def example_usage():
    """Demonstrate basic usage of the authentication system."""
    
    print("=" * 60)
    print("Secure Two-Factor Facial Authentication - API Example")
    print("=" * 60)
    
    # Initialize authentication system
    auth = AuthenticationSystem()
    
    print("\n1. Creating test user...")
    print("-" * 60)
    
    # Create a sample image (in real use, load from file)
    # This is just a placeholder - use actual face images
    test_image = np.zeros((480, 640, 3), dtype=np.uint8)
    test_image[:] = (128, 128, 128)  # Gray image
    
    # Register user
    success, message, qr_code = auth.register_user(
        username="test_user",
        email="test@example.com",
        password="secure_password_123",
        face_image=test_image
    )
    
    print(f"Registration: {'✓ Success' if success else '✗ Failed'}")
    print(f"Message: {message}")
    
    if success and qr_code:
        print("QR Code generated for 2FA setup")
    
    print("\n2. Authentication Flow...")
    print("-" * 60)
    
    # Step 1: Password
    success, message = auth.authenticate_step1_password(
        username="test_user",
        password="secure_password_123"
    )
    print(f"Step 1 (Password): {'✓ Passed' if success else '✗ Failed'}")
    
    # Step 2: Face (would need actual face image)
    success, message, details = auth.authenticate_step2_face(
        username="test_user",
        face_image=test_image
    )
    print(f"Step 2 (Face): {'✓ Passed' if success else '✗ Failed'}")
    if details:
        print(f"  - Deepfake confidence: {details.get('deepfake_confidence', 0):.2%}")
        print(f"  - Face similarity: {details.get('face_similarity', 0):.2%}")
    
    # Step 3: TOTP (would need actual code from authenticator app)
    # For demo purposes only - in production, get from authenticator app
    user = auth.db.get_user("test_user")
    if user and user['totp_secret']:
        from src.auth.totp import TwoFactorAuth
        totp = TwoFactorAuth()
        current_code = totp.get_current_totp(user['totp_secret'])
        
        success, message = auth.authenticate_step3_totp(
            username="test_user",
            token=current_code
        )
        print(f"Step 3 (2FA): {'✓ Passed' if success else '✗ Failed'}")
    
    print("\n3. Get all users...")
    print("-" * 60)
    users = auth.get_all_users()
    print(f"Registered users: {', '.join(users)}")
    
    print("\n" + "=" * 60)
    print("Example complete!")
    print("=" * 60)


def load_image_example():
    """Example of loading an image from file."""
    
    print("\nLoading image from file example:")
    print("-" * 60)
    
    # Example 1: Load with OpenCV
    image = cv2.imread("path/to/face/image.jpg")
    if image is not None:
        print("✓ Image loaded with OpenCV")
        print(f"  Shape: {image.shape}")
        print(f"  Type: {image.dtype}")
    
    # Example 2: Load with PIL and convert
    from PIL import Image as PILImage
    try:
        pil_image = PILImage.open("path/to/face/image.jpg")
        cv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        print("✓ Image loaded with PIL and converted")
    except:
        print("✗ Could not load image (file may not exist)")


if __name__ == "__main__":
    print("\n" + "!" * 60)
    print("NOTE: This is a demonstration script.")
    print("For the full web interface, run: uv run main.py")
    print("!" * 60 + "\n")
    
    try:
        example_usage()
        print("\n")
        load_image_example()
    except Exception as e:
        print(f"\nError: {e}")
        print("\nThis is expected if using placeholder images.")
        print("Use the web UI (uv run main.py) for full functionality.")
