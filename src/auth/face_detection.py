"""
Face detection and deepfake detection module using OpenCV and ML techniques.
"""
import cv2
import numpy as np
from typing import Optional, Tuple, List
import hashlib
from pathlib import Path
from urllib.request import urlretrieve


class FaceDetector:
    """Handles face detection and anti-deepfake verification."""
    
    def __init__(self):
        # Use OpenCV's Haar Cascade face detector
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )

        # Preferred identity pipeline: YuNet detector + SFace recognizer.
        # These models provide significantly better person separation than
        # handcrafted histogram/texture features.
        project_root = Path(__file__).resolve().parents[2]
        self.models_dir = project_root / "data" / "models"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.face_detector_yn = None
        self.face_recognizer_sf = None
        self.identity_model_error = ""
        self._init_identity_models()

    def _init_identity_models(self) -> None:
        """Initialize YuNet and SFace models if available."""
        if not hasattr(cv2, "FaceDetectorYN") or not hasattr(cv2, "FaceRecognizerSF"):
            self.identity_model_error = "OpenCV build missing FaceDetectorYN/FaceRecognizerSF"
            return

        try:
            yunet_path = self.models_dir / "face_detection_yunet_2023mar.onnx"
            sface_candidates = [
                (
                    self.models_dir / "face_recognition_sface_2021dec.onnx",
                    "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
                ),
                (
                    self.models_dir / "face_recognition_sface_2021dec_int8.onnx",
                    "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec_int8.onnx",
                ),
                (
                    self.models_dir / "face_recognition_sface_2021dec_int8bq.onnx",
                    "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec_int8bq.onnx",
                ),
            ]

            if not yunet_path.exists():
                urlretrieve(
                    "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
                    str(yunet_path),
                )

            self.face_detector_yn = cv2.FaceDetectorYN.create(
                str(yunet_path),
                "",
                (320, 320),
                score_threshold=0.8,
                nms_threshold=0.3,
                top_k=5000,
            )

            last_err = None
            for sface_path, sface_url in sface_candidates:
                try:
                    if not sface_path.exists():
                        urlretrieve(sface_url, str(sface_path))
                    self.face_recognizer_sf = cv2.FaceRecognizerSF.create(str(sface_path), "")
                    break
                except Exception as sface_err:
                    last_err = sface_err
                    self.face_recognizer_sf = None

            if self.face_recognizer_sf is None:
                raise RuntimeError(f"Failed to initialize SFace model: {last_err}")

            self.identity_model_error = ""
        except Exception as err:
            # Fall back to handcrafted pipeline if model init/download fails.
            self.face_detector_yn = None
            self.face_recognizer_sf = None
            self.identity_model_error = str(err)

    def _detect_faces_yunet(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Detect faces with YuNet and return raw face rows."""
        if self.face_detector_yn is None:
            return None

        h, w = image.shape[:2]
        if h <= 0 or w <= 0:
            return None

        self.face_detector_yn.setInputSize((w, h))
        _, faces = self.face_detector_yn.detect(image)
        if faces is None or len(faces) == 0:
            return None

        return faces

    def is_robust_identity_ready(self) -> bool:
        """Return True when YuNet + SFace identity pipeline is available."""
        return self.face_detector_yn is not None and self.face_recognizer_sf is not None
    
    def detect_face(self, image: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detect face in image and return bounding box.
        Returns: (x, y, width, height) or None
        """
        faces_yn = self._detect_faces_yunet(image)
        if faces_yn is not None:
            # YuNet face row format starts with [x, y, w, h, score, ...]
            best_face = faces_yn[np.argmax(faces_yn[:, 4])]
            x, y, w, h = [int(v) for v in best_face[:4]]
            return (x, y, w, h)

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        if len(faces) == 0:
            return None
        
        # Return largest face
        largest_face = max(faces, key=lambda rect: rect[2] * rect[3])
        x, y, w, h = largest_face
        
        return (x, y, w, h)
    
    def extract_face_encoding(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract face features as encoding using histogram and texture features.
        Returns feature vector combining multiple descriptors.
        """
        # Preferred path: use SFace embeddings if available.
        if self.face_detector_yn is not None and self.face_recognizer_sf is not None:
            faces_yn = self._detect_faces_yunet(image)
            if faces_yn is not None:
                best_face = faces_yn[np.argmax(faces_yn[:, 4])]
                aligned = self.face_recognizer_sf.alignCrop(image, best_face)
                embedding = self.face_recognizer_sf.feature(aligned).flatten().astype(np.float32)

                if embedding.size == 0 or not np.all(np.isfinite(embedding)):
                    return None

                norm = float(np.linalg.norm(embedding))
                if norm <= 1e-8:
                    return None

                return embedding / norm

        # Fallback path for environments where YuNet/SFace cannot be initialized.
        face_bbox = self.detect_face(image)
        if not face_bbox:
            return None
        
        x, y, w, h = face_bbox
        face_roi = image[y:y+h, x:x+w]
        
        if face_roi.size == 0:
            return None
        
        # Resize to standard size
        face_resized = cv2.resize(face_roi, (128, 128))
        
        # Extract multiple features
        features = []
        
        # 1. Color histogram features (HSV)
        hsv = cv2.cvtColor(face_resized, cv2.COLOR_BGR2HSV)
        hist_h = cv2.calcHist([hsv], [0], None, [32], [0, 180])
        hist_s = cv2.calcHist([hsv], [1], None, [32], [0, 256])
        hist_v = cv2.calcHist([hsv], [2], None, [32], [0, 256])
        
        features.extend(hist_h.flatten())
        features.extend(hist_s.flatten())
        features.extend(hist_v.flatten())
        
        # 2. HOG (Histogram of Oriented Gradients) features
        gray_face = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        
        # Calculate gradients
        gx = cv2.Sobel(gray_face, cv2.CV_32F, 1, 0, ksize=1)
        gy = cv2.Sobel(gray_face, cv2.CV_32F, 0, 1, ksize=1)
        mag, ang = cv2.cartToPolar(gx, gy, angleInDegrees=True)
        
        # Compute histogram of gradients
        bins = 16
        hist_hog = np.histogram(ang, bins=bins, range=(0, 360), weights=mag)[0]
        features.extend(hist_hog)
        
        # 3. Texture features (LBP-like)
        # Sample texture at different regions
        h_regions = 4
        w_regions = 4
        region_h = gray_face.shape[0] // h_regions
        region_w = gray_face.shape[1] // w_regions
        
        for i in range(h_regions):
            for j in range(w_regions):
                region = gray_face[i*region_h:(i+1)*region_h, j*region_w:(j+1)*region_w]
                if region.size > 0:
                    features.append(np.mean(region))
                    features.append(np.std(region))
        
        # 4. Eye region features (if eyes detected)
        gray_full = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        face_gray = gray_full[y:y+h, x:x+w]
        eyes = self.eye_cascade.detectMultiScale(face_gray, scaleFactor=1.1, minNeighbors=5)
        
        # Add eye count and positions as features
        features.append(len(eyes))
        if len(eyes) >= 2:
            # Sort by x position (left to right)
            eyes_sorted = sorted(eyes, key=lambda e: e[0])
            left_eye = eyes_sorted[0]
            right_eye = eyes_sorted[1]
            
            # Eye distance ratio
            eye_distance = abs(right_eye[0] - left_eye[0])
            features.append(eye_distance / w if w > 0 else 0)
            
            # Eye sizes
            features.append(left_eye[2] * left_eye[3] / (w * h) if (w * h) > 0 else 0)
            features.append(right_eye[2] * right_eye[3] / (w * h) if (w * h) > 0 else 0)
        else:
            features.extend([0, 0, 0])
        
        feature_vector = np.array(features, dtype=np.float32)

        if feature_vector.size == 0 or not np.all(np.isfinite(feature_vector)):
            return None

        # Standardize and L2-normalize to make comparisons less sensitive to
        # lighting/scale differences across captures.
        mean = float(np.mean(feature_vector))
        std = float(np.std(feature_vector))
        if std > 1e-6:
            feature_vector = (feature_vector - mean) / std
        else:
            feature_vector = feature_vector - mean

        norm = float(np.linalg.norm(feature_vector))
        if norm > 1e-8:
            feature_vector = feature_vector / norm

        return feature_vector
    
    def check_deepfake_indicators(self, image: np.ndarray) -> Tuple[bool, float, List[str]]:
        """
        Check for deepfake indicators using multiple techniques.
        Returns: (is_real, confidence_score, indicators_found)
        """
        indicators = []
        scores = []
        
        # 1. Check image quality and compression artifacts
        quality_score = self._check_image_quality(image)
        scores.append(quality_score)
        if quality_score < 0.5:
            indicators.append("Low image quality/artifacts detected")
        
        # 2. Check for face consistency
        consistency_score = self._check_face_consistency(image)
        scores.append(consistency_score)
        if consistency_score < 0.6:
            indicators.append("Face landmark inconsistency")
        
        # 3. Check color distribution
        color_score = self._check_color_distribution(image)
        scores.append(color_score)
        if color_score < 0.5:
            indicators.append("Abnormal color distribution")
        
        # 4. Check for eye detection (liveness indicator)
        eye_score = self._check_eye_region(image)
        scores.append(eye_score)
        if eye_score < 0.4:
            indicators.append("Eye region abnormality")
        
        # Calculate overall confidence
        avg_score = np.mean(scores)
        is_real = avg_score >= 0.55  # Threshold for determining if image is real
        
        return is_real, avg_score, indicators
    
    def _check_image_quality(self, image: np.ndarray) -> float:
        """Check image quality using Laplacian variance (blur detection)."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Normalize score (higher variance = sharper image = better quality)
        # Typical good images have variance > 100
        score = min(laplacian_var / 200.0, 1.0)
        return score
    
    def _check_face_consistency(self, image: np.ndarray) -> float:
        """Check face detection consistency."""
        face_bbox = self.detect_face(image)
        
        if not face_bbox:
            return 0.0
        
        x, y, w, h = face_bbox
        
        # Check aspect ratio (faces should be roughly 0.7-1.3 ratio)
        aspect_ratio = w / h if h > 0 else 0
        if 0.7 <= aspect_ratio <= 1.3:
            ratio_score = 1.0
        else:
            ratio_score = 0.5
        
        # Check if face occupies reasonable portion of image
        img_area = image.shape[0] * image.shape[1]
        face_area = w * h
        coverage = face_area / img_area if img_area > 0 else 0
        
        if 0.05 <= coverage <= 0.8:
            coverage_score = 1.0
        else:
            coverage_score = 0.5
        
        # Check symmetry by comparing left and right halves
        face_roi = image[y:y+h, x:x+w]
        if face_roi.size > 0:
            mid = w // 2
            left_half = face_roi[:, :mid]
            right_half = cv2.flip(face_roi[:, mid:], 1)
            
            # Resize to ensure same dimensions
            min_width = min(left_half.shape[1], right_half.shape[1])
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            if left_half.shape == right_half.shape and left_half.size > 0:
                # Calculate similarity
                diff = cv2.absdiff(left_half, right_half)
                symmetry_score = 1.0 - (np.mean(diff) / 255.0)
            else:
                symmetry_score = 0.5
        else:
            symmetry_score = 0.5
        
        # Combine scores
        overall_score = (ratio_score * 0.3 + coverage_score * 0.3 + symmetry_score * 0.4)
        return overall_score
    
    def _check_color_distribution(self, image: np.ndarray) -> float:
        """Check for natural color distribution in face region."""
        face_bbox = self.detect_face(image)
        if not face_bbox:
            return 0.0
        
        x, y, w, h = face_bbox
        face_region = image[y:y+h, x:x+w]
        
        if face_region.size == 0:
            return 0.0
        
        # Convert to HSV
        hsv = cv2.cvtColor(face_region, cv2.COLOR_BGR2HSV)
        
        # Check if hue is in typical skin tone range
        h_channel = hsv[:, :, 0]
        s_channel = hsv[:, :, 1]
        v_channel = hsv[:, :, 2]
        
        # Skin tone typically in hue range 0-30 and saturation 20-200
        skin_mask = ((h_channel >= 0) & (h_channel <= 30)) | ((h_channel >= 150) & (h_channel <= 180))
        skin_percentage = np.sum(skin_mask) / skin_mask.size
        
        # Check color variance (deepfakes often have unnatural smoothness)
        color_variance = np.var(face_region) / 10000.0  # Normalize
        
        score = (skin_percentage * 0.6 + min(color_variance, 1.0) * 0.4)
        return min(score, 1.0)
    
    def _check_eye_region(self, image: np.ndarray) -> float:
        """Check eye region for abnormalities."""
        face_bbox = self.detect_face(image)
        if not face_bbox:
            return 0.0
        
        x, y, w, h = face_bbox
        
        # Extract face region
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        face_gray = gray[y:y+h, x:x+w]
        
        # Detect eyes
        eyes = self.eye_cascade.detectMultiScale(
            face_gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(20, 20)
        )
        
        # Score based on number of eyes detected
        num_eyes = len(eyes)
        
        if num_eyes == 2:
            # Ideal case: two eyes detected
            score = 0.9
            
            # Check eye positions are reasonable
            eyes_sorted = sorted(eyes, key=lambda e: e[0])
            left_eye = eyes_sorted[0]
            right_eye = eyes_sorted[1]
            
            # Eyes should be roughly horizontally aligned
            y_diff = abs(left_eye[1] - right_eye[1])
            if y_diff < h * 0.1:  # Within 10% of face height
                score = 1.0
            
        elif num_eyes == 1:
            score = 0.6
        elif num_eyes == 0:
            score = 0.3
        else:
            # More than 2 eyes detected (might be false positives)
            score = 0.5
        
        return score
    
    def compare_faces(self, encoding1: np.ndarray, encoding2: np.ndarray, threshold: float = 0.85) -> Tuple[bool, float]:
        """
        Compare two face encodings.
        Returns: (match, similarity_score)
        """
        if encoding1 is None or encoding2 is None:
            return False, 0.0
        
        # Ensure same length (encoders should always output fixed-size vectors)
        if len(encoding1) != len(encoding2):
            return False, 0.0

        # Convert to float arrays and flatten to avoid shape-related surprises
        encoding1 = np.asarray(encoding1, dtype=np.float32).flatten()
        encoding2 = np.asarray(encoding2, dtype=np.float32).flatten()

        # Normalize encodings
        norm1 = np.linalg.norm(encoding1)
        norm2 = np.linalg.norm(encoding2)

        if norm1 <= 0 or norm2 <= 0:
            return False, 0.0

        encoding1 = encoding1 / norm1
        encoding2 = encoding2 / norm2

        # Cosine similarity in [-1, 1]
        cosine_similarity = float(np.dot(encoding1, encoding2))
        cosine_similarity = float(np.clip(cosine_similarity, -1.0, 1.0))

        # Also incorporate normalized Euclidean distance for stronger separation
        euclidean_distance = float(np.linalg.norm(encoding1 - encoding2))  # [0, 2]
        distance_similarity = 1.0 - min(euclidean_distance / 2.0, 1.0)

        # Weighted final score in [0, 1]
        similarity = 0.7 * ((cosine_similarity + 1.0) / 2.0) + 0.3 * distance_similarity

        match = similarity >= threshold
        return match, float(similarity)
    
    def compute_image_hash(self, image: np.ndarray) -> str:
        """Compute hash of image for duplicate detection."""
        # Resize to standard size
        resized = cv2.resize(image, (64, 64))
        # Compute MD5 hash
        img_bytes = resized.tobytes()
        return hashlib.md5(img_bytes).hexdigest()
