# 🔐 Secure Two-Factor Facial Authentication System

A comprehensive authentication system combining **password protection**, **facial recognition with deepfake detection**, and **two-factor authentication (2FA)** to provide enterprise-grade security.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## ✨ Features

### 🛡️ Multi-Layer Security
- **Password Authentication**: Traditional first layer of security
- **Facial Recognition**: Advanced face detection using MediaPipe Face Mesh
- **Two-Factor Authentication**: TOTP-based verification compatible with Google Authenticator, Authy, etc.

### 🎯 Advanced Deepfake Detection
Our system employs multiple AI-powered techniques to detect deepfakes:

1. **Image Quality Analysis**: Detects compression artifacts and blur using Laplacian variance
2. **Face Consistency Check**: Verifies facial landmark symmetry and geometric consistency
3. **Color Distribution Analysis**: Checks for natural skin tones and color patterns
4. **Eye Region Analysis**: Examines eye aspect ratios for abnormalities

### 🎨 Modern User Interface
- Clean, intuitive Gradio-based web interface
- Real-time feedback and status updates
- Detailed security analysis reports
- QR code generation for 2FA setup

## 🚀 Quick Start

### Prerequisites
- Python 3.11 or higher
- UV package manager ([installation guide](https://github.com/astral-sh/uv))

### Installation

1. **Clone or navigate to the project directory**:
```bash
cd /path/to/deepfake
```

2. **Install dependencies using UV**:
```bash
uv sync
```

3. **Run the application**:
```bash
uv run main.py
```

The web interface will open at `http://localhost:7860`

## 📖 Usage Guide

### Registration Process

1. **Navigate to the "Register" tab**
2. **Fill in your details**:
   - Username (unique)
   - Email address
   - Password (minimum 6 characters)
   - Confirm password
3. **Upload a face image**:
   - Use good lighting
   - Face the camera directly
   - Remove glasses/masks if possible
   - Use a clear, high-quality image
4. **Click "Register Account"**
5. **Scan the QR code** with your authenticator app:
   - Google Authenticator
   - Authy
   - Microsoft Authenticator
   - Any TOTP-compatible app

### Login Process

The login process has three sequential steps:

#### Step 1: Password Authentication
- Enter your username and password
- Click "Verify Password"

#### Step 2: Face Authentication
- Upload a face image
- System performs:
  - Face detection
  - Deepfake analysis
  - Face matching against stored encodings
- View detailed analysis results

#### Step 3: Two-Factor Authentication
- Enter the 6-digit code from your authenticator app
- Complete authentication

### Adding Additional Face Images

To improve recognition accuracy:

1. Navigate to "Add Face Image" tab
2. Enter your username and password
3. Upload an additional face image (different angle, lighting, etc.)
4. System validates and stores the new encoding

## 🏗️ Project Structure

```
deepfake/
├── src/
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── auth_system.py      # Main authentication orchestrator
│   │   ├── database.py          # SQLite database management
│   │   ├── face_detection.py   # Face detection & deepfake detection
│   │   └── totp.py              # TOTP 2FA implementation
│   └── ui/
│       ├── __init__.py
│       └── gradio_app.py        # Gradio web interface
├── data/
│   └── users.db                 # SQLite database (created on first run)
├── main.py                      # Application entry point
├── pyproject.toml               # UV project configuration
└── README.md                    # This file
```

## 🔧 Technology Stack

- **Package Manager**: UV (fast Python package installer)
- **Web Framework**: Gradio 4.0+
- **Face Detection**: MediaPipe Face Detection & Face Mesh
- **Image Processing**: OpenCV, Pillow, NumPy
- **Machine Learning**: scikit-learn
- **2FA**: PyOTP (TOTP implementation)
- **Database**: SQLite3
- **Security**: Cryptography, hashlib

## 🔬 How Deepfake Detection Works

### 1. Image Quality Analysis
```python
# Measures sharpness using Laplacian variance
# Blurry or low-quality images often indicate manipulation
```

### 2. Face Consistency Check
```python
# Analyzes 468 facial landmarks from MediaPipe
# Checks geometric symmetry between left and right face
# Detects unnatural landmark patterns
```

### 3. Color Distribution Analysis
```python
# Converts to HSV color space
# Verifies skin tone ranges (Hue: 0-30 or 150-180)
# Checks color variance (deepfakes often too smooth)
```

### 4. Eye Region Analysis
```python
# Calculates Eye Aspect Ratio (EAR)
# Typical range: 0.15-0.5 for natural open eyes
# Detects abnormalities in eye structure
```

### Confidence Scoring
- Each check produces a score (0.0 to 1.0)
- Scores are averaged for overall confidence
- Threshold: **0.55** for determining authenticity
- Detailed report provided for each authentication

## 📊 Security Features

### Database Security
- Passwords hashed using SHA-256
- Face encodings stored as JSON
- Authentication attempts logged
- User isolation (no cross-user data access)

### Anti-Replay Protection
- Image hashes stored to detect duplicate images
- TOTP codes valid for 30-second windows
- Failed attempts logged for monitoring

### Privacy
- Face images not stored, only mathematical encodings
- Local database (no cloud storage)
- All processing happens locally

## 🎯 Use Cases

- **Enterprise Security**: Employee authentication systems
- **Banking & Finance**: Secure account access
- **Healthcare**: Patient identity verification
- **Government**: Citizen identification
- **E-Learning**: Student verification for exams
- **Access Control**: Physical security systems

## 🛠️ Configuration

### Database Location
Default: `data/users.db`

To change, modify in `src/auth/auth_system.py`:
```python
def __init__(self, db_path: str = "your/custom/path/users.db"):
```

### Face Matching Threshold
Default: **0.85** (85% similarity)

Adjust in `src/auth/face_detection.py`:
```python
def compare_faces(self, encoding1, encoding2, threshold: float = 0.85):
```

### Server Configuration
Default: `http://0.0.0.0:7860`

Modify in `src/ui/gradio_app.py`:
```python
demo.launch(
    server_name="0.0.0.0",  # Change to "127.0.0.1" for local only
    server_port=7860,        # Change port here
    share=False              # Set True for Gradio public link
)
```

## 📝 API Reference

### AuthenticationSystem

```python
from src.auth import AuthenticationSystem

auth = AuthenticationSystem()

# Register user
success, message, qr_code = auth.register_user(
    username="john_doe",
    email="john@example.com",
    password="secure_password",
    face_image=numpy_array
)

# Authenticate - Step 1: Password
success, message = auth.authenticate_step1_password(
    username="john_doe",
    password="secure_password"
)

# Authenticate - Step 2: Face
success, message, details = auth.authenticate_step2_face(
    username="john_doe",
    face_image=numpy_array
)

# Authenticate - Step 3: TOTP
success, message = auth.authenticate_step3_totp(
    username="john_doe",
    token="123456"
)
```

## 🐛 Troubleshooting

### Face Not Detected
- Ensure good lighting
- Face camera directly
- Use higher resolution image
- Remove obstructions (masks, glasses)

### Deepfake False Positives
- Use original, unedited photos
- Avoid heavily filtered images
- Ensure image quality is high
- Try multiple registration images

### 2FA Code Not Working
- Check device time synchronization
- Ensure correct username
- Code expires after 30 seconds
- Try the next code if timing is close

### Installation Issues
```bash
# Clear UV cache
uv cache clean

# Reinstall dependencies
uv sync --reinstall
```

## 🔒 Security Best Practices

1. **Password Security**:
   - Use strong, unique passwords (10+ characters)
   - Include mix of letters, numbers, symbols
   - Never share passwords

2. **Face Image Security**:
   - Use clear, well-lit photos
   - Register multiple images from different angles
   - Update images periodically

3. **2FA Security**:
   - Keep authenticator app secure
   - Back up 2FA secret keys safely
   - Never screenshot QR codes on insecure devices

4. **System Security**:
   - Run on trusted networks
   - Keep system updated
   - Monitor authentication logs
   - Regular database backups

## 📄 License

MIT License - feel free to use for personal or commercial projects.

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- Additional deepfake detection algorithms
- Support for video-based liveness detection
- Mobile app integration
- Hardware security key support
- Biometric fusion (face + fingerprint)

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review authentication logs in the database
3. Test with different images/lighting conditions

## 🙏 Acknowledgments

- **MediaPipe**: Google's ML framework for face detection
- **Gradio**: Easy-to-use web UI framework
- **UV**: Fast Python package management
- **PyOTP**: TOTP implementation

---

**Built with ❤️ using UV and modern Python tools**

Version: 0.1.0
