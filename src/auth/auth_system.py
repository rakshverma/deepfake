"""
Main authentication orchestrator combining face recognition, deepfake detection, and 2FA.
"""
from typing import Tuple, Optional, Dict, List
import numpy as np
import cv2
from PIL import Image

from .database import UserDatabase
from .face_detection import FaceDetector
from .totp import TwoFactorAuth


class AuthenticationSystem:
    """Main authentication system combining all security features."""
    
    def __init__(self, db_path: str = "data/users.db"):
        self.db = UserDatabase(db_path)
        self.face_detector = FaceDetector()
        self.totp = TwoFactorAuth()
    
    def register_user(
        self, 
        username: str, 
        email: str, 
        password: str, 
        face_image: np.ndarray
    ) -> Tuple[bool, str, Optional[Image.Image]]:
        """
        Register a new user with face and 2FA setup.
        Returns: (success, message, qr_code_image)
        """
        # Check if user already exists
        if self.db.get_user(username):
            return False, "Username already exists", None
        
        # Detect face in image
        face_bbox = self.face_detector.detect_face(face_image)
        if not face_bbox:
            return False, "No face detected in image", None
        
        # Check for deepfake
        is_real, confidence, indicators = self.face_detector.check_deepfake_indicators(face_image)
        if not is_real:
            msg = f"Potential deepfake detected (confidence: {confidence:.2f}). Issues: {', '.join(indicators)}"
            return False, msg, None

        if not self.face_detector.is_robust_identity_ready():
            error_detail = getattr(self.face_detector, "identity_model_error", "")
            return (
                False,
                "Identity model is not ready. "
                "Ensure network access once so YuNet/SFace models can be downloaded."
                + (f" Details: {error_detail}" if error_detail else ""),
                None,
            )
        
        # Extract face encoding
        face_encoding = self.face_detector.extract_face_encoding(face_image)
        if face_encoding is None:
            return False, "Failed to extract face features", None
        
        # Generate TOTP secret
        totp_secret = self.totp.generate_secret()
        
        # Create user in database
        success = self.db.create_user(username, email, password, totp_secret)
        if not success:
            return False, "Failed to create user (username or email may be taken)", None
        
        # Get user ID
        user = self.db.get_user(username)
        if not user:
            return False, "User creation verification failed", None
        
        # Store face encoding
        image_hash = self.face_detector.compute_image_hash(face_image)
        self.db.add_face_encoding(user["id"], face_encoding.tolist(), image_hash)
        
        # Generate QR code for 2FA
        qr_image = self.totp.generate_qr_code(username, totp_secret)
        
        return True, f"User registered successfully! Deepfake confidence: {confidence:.2%}", qr_image
    
    def authenticate_step1_password(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Step 1: Password authentication.
        Returns: (success, message)
        """
        success = self.db.verify_password(username, password)
        
        self.db.log_auth_attempt(username, success, "password")
        
        if success:
            return True, "Password verified. Proceed to face authentication."
        else:
            return False, "Invalid username or password"
    
    def authenticate_step2_face(
        self, 
        username: str, 
        face_image: np.ndarray
    ) -> Tuple[bool, str, Dict]:
        """
        Step 2: Face authentication with deepfake detection.
        Returns: (success, message, details_dict)
        """
        # Get user
        user = self.db.get_user(username)
        if not user:
            return False, "User not found", {}
        
        # Detect face
        face_bbox = self.face_detector.detect_face(face_image)
        if not face_bbox:
            self.db.log_auth_attempt(username, False, "face_no_detection")
            return False, "No face detected in image", {}
        
        # Check for deepfake
        is_real, confidence, indicators = self.face_detector.check_deepfake_indicators(face_image)
        
        details = {
            "deepfake_confidence": confidence,
            "is_real": is_real,
            "indicators": indicators
        }
        
        if not is_real:
            self.db.log_auth_attempt(username, False, "face_deepfake_detected")
            msg = f"⚠️ Potential deepfake detected (confidence: {confidence:.2%})\nIssues: {', '.join(indicators)}"
            return False, msg, details

        if not self.face_detector.is_robust_identity_ready():
            self.db.log_auth_attempt(username, False, "face_model_not_ready")
            error_detail = getattr(self.face_detector, "identity_model_error", "")
            return (
                False,
                "Identity model not ready. Retry after model download."
                + (f" Details: {error_detail}" if error_detail else ""),
                details,
            )
        
        # Extract face encoding
        face_encoding = self.face_detector.extract_face_encoding(face_image)
        if face_encoding is None:
            self.db.log_auth_attempt(username, False, "face_encoding_failed")
            return False, "Failed to extract face features", details
        
        # Compare with stored encodings
        stored_encodings = self.db.get_face_encodings(user["id"])
        if not stored_encodings:
            self.db.log_auth_attempt(username, False, "face_no_stored_encoding")
            return False, "No face data found for user", details
        
        best_match = False
        best_similarity = 0.0
        compatible_encodings = 0
        
        for stored_encoding in stored_encodings:
            if len(stored_encoding) != len(face_encoding):
                continue

            compatible_encodings += 1
            match, similarity = self.face_detector.compare_faces(
                face_encoding, 
                np.array(stored_encoding),
                threshold=0.85
            )
            if similarity > best_similarity:
                best_similarity = similarity
            if match:
                best_match = True
                break
        
        details["face_similarity"] = best_similarity

        if compatible_encodings == 0:
            self.db.log_auth_attempt(username, False, "face_encoding_incompatible")
            return (
                False,
                "Stored face data is from an older model. Re-register face data for this user.",
                details,
            )
        
        if best_match:
            self.db.log_auth_attempt(username, True, "face")
            msg = f"✓ Face verified (similarity: {best_similarity:.2%}, deepfake check: {confidence:.2%})"
            return True, msg, details
        else:
            self.db.log_auth_attempt(username, False, "face_no_match")
            msg = f"Face does not match (similarity: {best_similarity:.2%})"
            return False, msg, details
    
    def authenticate_step3_totp(self, username: str, token: str) -> Tuple[bool, str]:
        """
        Step 3: TOTP verification.
        Returns: (success, message)
        """
        user = self.db.get_user(username)
        if not user:
            return False, "User not found"
        
        if not user["totp_secret"]:
            return False, "2FA not set up for this user"
        
        success = self.totp.verify_totp(user["totp_secret"], token)
        
        self.db.log_auth_attempt(username, success, "totp")
        
        if success:
            return True, "✓ 2FA verified. Authentication complete!"
        else:
            return False, "Invalid 2FA code"
    
    def add_additional_face(self, username: str, face_image: np.ndarray) -> Tuple[bool, str]:
        """Add additional face image for existing user."""
        user = self.db.get_user(username)
        if not user:
            return False, "User not found"
        
        # Detect and verify face
        face_bbox = self.face_detector.detect_face(face_image)
        if not face_bbox:
            return False, "No face detected"
        
        is_real, confidence, indicators = self.face_detector.check_deepfake_indicators(face_image)
        if not is_real:
            return False, f"Deepfake detected: {', '.join(indicators)}"

        if not self.face_detector.is_robust_identity_ready():
            error_detail = getattr(self.face_detector, "identity_model_error", "")
            return (
                False,
                "Identity model not ready. Retry after model download."
                + (f" Details: {error_detail}" if error_detail else ""),
            )
        
        face_encoding = self.face_detector.extract_face_encoding(face_image)
        if face_encoding is None:
            return False, "Failed to extract face features"
        
        image_hash = self.face_detector.compute_image_hash(face_image)
        success = self.db.add_face_encoding(user["id"], face_encoding.tolist(), image_hash)
        
        if success:
            return True, f"Additional face added (confidence: {confidence:.2%})"
        else:
            return False, "Failed to store face encoding"
    
    def get_all_users(self) -> List[str]:
        """Get list of all registered users."""
        return self.db.get_all_users()
