"""
Modern Gradio UI for the Secure Two-Factor Facial Authentication System.
"""
import gradio as gr
import cv2
import numpy as np
from PIL import Image
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from auth.auth_system import AuthenticationSystem


class AuthenticationUI:
    """Gradio UI for authentication system."""
    
    def __init__(self):
        self.auth_system = AuthenticationSystem()
        self.current_username = None
        self.password_verified = False
        self.face_verified = False
    
    def register_user(self, username, email, password, confirm_password, face_image):
        """Handle user registration."""
        if not username or not email or not password:
            return "❌ Please fill in all fields", None
        
        if password != confirm_password:
            return "❌ Passwords do not match", None
        
        if len(password) < 6:
            return "❌ Password must be at least 6 characters", None
        
        if face_image is None:
            return "❌ Please upload a face image", None
        
        # Convert PIL Image to numpy array
        if isinstance(face_image, Image.Image):
            face_image = np.array(face_image)
        
        # Convert RGB to BGR for OpenCV
        if len(face_image.shape) == 3 and face_image.shape[2] == 3:
            face_image = cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR)
        
        success, message, qr_code = self.auth_system.register_user(
            username, email, password, face_image
        )
        
        if success:
            return f"✅ {message}\n\nScan this QR code with your authenticator app (Google Authenticator, Authy, etc.)", qr_code
        else:
            return f"❌ {message}", None
    
    def login_step1_password(self, username, password):
        """Step 1: Verify password."""
        if not username or not password:
            return "❌ Please enter username and password", gr.update(visible=False)
        
        success, message = self.auth_system.authenticate_step1_password(username, password)
        
        if success:
            self.current_username = username
            self.password_verified = True
            return f"✅ {message}", gr.update(visible=True)
        else:
            self.current_username = None
            self.password_verified = False
            return f"❌ {message}", gr.update(visible=False)
    
    def login_step2_face(self, face_image):
        """Step 2: Verify face."""
        if not self.password_verified or not self.current_username:
            return "❌ Please complete password authentication first", gr.update(visible=False), ""
        
        if face_image is None:
            return "❌ Please upload a face image", gr.update(visible=False), ""
        
        # Convert PIL Image to numpy array
        if isinstance(face_image, Image.Image):
            face_image = np.array(face_image)
        
        # Convert RGB to BGR for OpenCV
        if len(face_image.shape) == 3 and face_image.shape[2] == 3:
            face_image = cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR)
        
        success, message, details = self.auth_system.authenticate_step2_face(
            self.current_username, face_image
        )
        
        # Format details
        details_text = ""
        if details:
            details_text = f"\n\n📊 **Analysis Details:**\n"
            details_text += f"- Deepfake Detection Score: {details.get('deepfake_confidence', 0):.2%}\n"
            details_text += f"- Image Authenticity: {'✓ Real' if details.get('is_real', False) else '✗ Suspicious'}\n"
            if 'face_similarity' in details:
                details_text += f"- Face Match Score: {details['face_similarity']:.2%}\n"
            if details.get('indicators'):
                details_text += f"- Issues Found: {', '.join(details['indicators'])}\n"
        
        if success:
            self.face_verified = True
            return f"✅ {message}{details_text}", gr.update(visible=True), details_text
        else:
            self.face_verified = False
            return f"❌ {message}{details_text}", gr.update(visible=False), details_text
    
    def login_step3_totp(self, totp_code):
        """Step 3: Verify TOTP."""
        if not self.face_verified or not self.current_username:
            return "❌ Please complete previous authentication steps", ""
        
        if not totp_code or len(totp_code) != 6:
            return "❌ Please enter a valid 6-digit code", ""
        
        success, message = self.auth_system.authenticate_step3_totp(
            self.current_username, totp_code
        )
        
        if success:
            result = f"✅ {message}\n\n🎉 Welcome, {self.current_username}!"
            # Reset state
            self.current_username = None
            self.password_verified = False
            self.face_verified = False
            return result, "🎉 **AUTHENTICATION SUCCESSFUL!**"
        else:
            return f"❌ {message}", ""
    
    def reset_login(self):
        """Reset login state."""
        self.current_username = None
        self.password_verified = False
        self.face_verified = False
        return (
            "",
            gr.update(visible=False),
            "",
            gr.update(visible=False),
            "",
            "",
            ""
        )
    
    def add_face_image(self, username, password, face_image):
        """Add additional face image for user."""
        if not username or not password:
            return "❌ Please enter username and password"
        
        # Verify password first
        success, _ = self.auth_system.authenticate_step1_password(username, password)
        if not success:
            return "❌ Invalid username or password"
        
        if face_image is None:
            return "❌ Please upload a face image"
        
        # Convert PIL Image to numpy array
        if isinstance(face_image, Image.Image):
            face_image = np.array(face_image)
        
        # Convert RGB to BGR for OpenCV
        if len(face_image.shape) == 3 and face_image.shape[2] == 3:
            face_image = cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR)
        
        success, message = self.auth_system.add_additional_face(username, face_image)
        
        if success:
            return f"✅ {message}"
        else:
            return f"❌ {message}"
    
    def create_interface(self):
        """Create the Gradio interface."""
        
        with gr.Blocks(
            theme=gr.themes.Soft(
                primary_hue="blue",
                secondary_hue="indigo",
            ),
            css="""
                .header {text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 10px; margin-bottom: 20px;}
                .tab-content {padding: 20px;}
                .status-box {padding: 15px; border-radius: 8px; margin: 10px 0;}
                .success {background-color: #d4edda; border: 1px solid #c3e6cb; color: #155724;}
                .error {background-color: #f8d7da; border: 1px solid #f5c6cb; color: #721c24;}
            """
        ) as demo:
            
            gr.HTML("""
                <div class="header">
                    <h1>🔐 Secure Two-Factor Facial Authentication System</h1>
                    <p>Advanced Deepfake Detection & Multi-Factor Authentication</p>
                </div>
            """)
            
            with gr.Tabs():
                # Registration Tab
                with gr.Tab("📝 Register"):
                    gr.Markdown("""
                    ### Create Your Account
                    Register with password, face recognition, and 2FA protection.
                    """)
                    
                    with gr.Row():
                        with gr.Column():
                            reg_username = gr.Textbox(
                                label="Username",
                                placeholder="Enter username",
                                max_lines=1
                            )
                            reg_email = gr.Textbox(
                                label="Email",
                                placeholder="Enter email address",
                                max_lines=1
                            )
                            reg_password = gr.Textbox(
                                label="Password",
                                placeholder="Enter password (min 6 characters)",
                                type="password",
                                max_lines=1
                            )
                            reg_confirm_password = gr.Textbox(
                                label="Confirm Password",
                                placeholder="Re-enter password",
                                type="password",
                                max_lines=1
                            )
                        
                        with gr.Column():
                            reg_face_image = gr.Image(
                                label="Upload Face Image",
                                type="pil",
                                height=300
                            )
                            gr.Markdown("""
                            📸 **Tips for best results:**
                            - Use good lighting
                            - Face camera directly
                            - Remove glasses/masks
                            - Use a clear, high-quality image
                            """)
                    
                    reg_button = gr.Button("Register Account", variant="primary", size="lg")
                    reg_status = gr.Markdown(label="Status")
                    reg_qr_code = gr.Image(label="2FA QR Code - Scan with Authenticator App")
                    
                    reg_button.click(
                        fn=self.register_user,
                        inputs=[reg_username, reg_email, reg_password, reg_confirm_password, reg_face_image],
                        outputs=[reg_status, reg_qr_code]
                    )
                
                # Login Tab
                with gr.Tab("🔓 Login"):
                    gr.Markdown("""
                    ### Secure Login
                    Three-step authentication: Password → Face → 2FA
                    """)
                    
                    # Step 1: Password
                    with gr.Group():
                        gr.Markdown("### Step 1: Password Authentication")
                        with gr.Row():
                            login_username = gr.Textbox(
                                label="Username",
                                placeholder="Enter username",
                                max_lines=1
                            )
                            login_password = gr.Textbox(
                                label="Password",
                                placeholder="Enter password",
                                type="password",
                                max_lines=1
                            )
                        login_step1_button = gr.Button("Verify Password", variant="primary")
                        login_step1_status = gr.Markdown()
                    
                    # Step 2: Face
                    with gr.Group(visible=False) as step2_group:
                        gr.Markdown("### Step 2: Face Authentication")
                        login_face_image = gr.Image(
                            label="Upload Face Image",
                            type="pil",
                            height=300
                        )
                        login_step2_button = gr.Button("Verify Face", variant="primary")
                        login_step2_status = gr.Markdown()
                        login_analysis_details = gr.Markdown(label="Analysis Details")
                    
                    # Step 3: 2FA
                    with gr.Group(visible=False) as step3_group:
                        gr.Markdown("### Step 3: Two-Factor Authentication")
                        login_totp = gr.Textbox(
                            label="6-Digit 2FA Code",
                            placeholder="Enter code from authenticator app",
                            max_lines=1
                        )
                        login_step3_button = gr.Button("Verify 2FA Code", variant="primary")
                        login_step3_status = gr.Markdown()
                        login_final_status = gr.Markdown()
                    
                    gr.Markdown("---")
                    reset_button = gr.Button("Reset Login", variant="secondary")
                    
                    # Wire up login flow
                    login_step1_button.click(
                        fn=self.login_step1_password,
                        inputs=[login_username, login_password],
                        outputs=[login_step1_status, step2_group]
                    )
                    
                    login_step2_button.click(
                        fn=self.login_step2_face,
                        inputs=[login_face_image],
                        outputs=[login_step2_status, step3_group, login_analysis_details]
                    )
                    
                    login_step3_button.click(
                        fn=self.login_step3_totp,
                        inputs=[login_totp],
                        outputs=[login_step3_status, login_final_status]
                    )
                    
                    reset_button.click(
                        fn=self.reset_login,
                        inputs=[],
                        outputs=[
                            login_step1_status,
                            step2_group,
                            login_step2_status,
                            step3_group,
                            login_step3_status,
                            login_final_status,
                            login_analysis_details
                        ]
                    )
                
                # Add Face Tab
                with gr.Tab("➕ Add Face Image"):
                    gr.Markdown("""
                    ### Add Additional Face Image
                    Register multiple face images for better recognition (different angles, lighting, etc.)
                    """)
                    
                    with gr.Row():
                        with gr.Column():
                            add_face_username = gr.Textbox(
                                label="Username",
                                placeholder="Enter username",
                                max_lines=1
                            )
                            add_face_password = gr.Textbox(
                                label="Password",
                                placeholder="Enter password",
                                type="password",
                                max_lines=1
                            )
                        
                        with gr.Column():
                            add_face_image = gr.Image(
                                label="Upload Additional Face Image",
                                type="pil",
                                height=300
                            )
                    
                    add_face_button = gr.Button("Add Face Image", variant="primary", size="lg")
                    add_face_status = gr.Markdown()
                    
                    add_face_button.click(
                        fn=self.add_face_image,
                        inputs=[add_face_username, add_face_password, add_face_image],
                        outputs=[add_face_status]
                    )
                
                # About Tab
                with gr.Tab("ℹ️ About"):
                    gr.Markdown("""
                    ## 🔐 Secure Two-Factor Facial Authentication System
                    
                    ### Features:
                    
                    #### 🎯 Multi-Layer Security
                    - **Password Authentication**: Traditional first layer of security
                    - **Facial Recognition**: Advanced face detection using MediaPipe
                    - **Two-Factor Authentication (2FA)**: TOTP-based verification
                    
                    #### 🛡️ Deepfake Detection
                    Our system employs multiple techniques to detect deepfakes:
                    
                    1. **Image Quality Analysis**: Detects compression artifacts and blur
                    2. **Face Consistency Check**: Verifies facial landmark symmetry
                    3. **Color Distribution Analysis**: Checks for natural skin tones
                    4. **Eye Region Analysis**: Examines eye aspect ratios for abnormalities
                    
                    #### 🔒 How It Works
                    
                    **Registration:**
                    1. Create account with username, email, and password
                    2. Upload clear face image (system checks for deepfakes)
                    3. Scan QR code with authenticator app (Google Authenticator, Authy, etc.)
                    
                    **Login:**
                    1. Enter username and password
                    2. Upload face image (verified against stored encodings + deepfake check)
                    3. Enter 6-digit code from authenticator app
                    
                    #### 🔧 Technology Stack
                    - **Face Detection**: MediaPipe Face Detection & Face Mesh
                    - **UI Framework**: Gradio
                    - **2FA**: TOTP (Time-based One-Time Password)
                    - **Database**: SQLite
                    - **ML Libraries**: OpenCV, NumPy, scikit-learn
                    
                    #### 📊 Security Metrics
                    The system provides detailed analysis for each authentication attempt:
                    - Deepfake detection confidence score
                    - Face match similarity percentage
                    - Specific security indicators found
                    
                    #### ⚠️ Important Notes
                    - Keep your authenticator app safe
                    - Use high-quality, well-lit face images
                    - Store your password securely
                    - The system logs all authentication attempts
                    
                    ---
                    
                    **Built with UV (Python Package Manager)**
                    
                    Version 0.1.0
                    """)
        
        return demo


def launch_ui():
    """Launch the Gradio interface."""
    ui = AuthenticationUI()
    demo = ui.create_interface()
    server_port = int(os.getenv("GRADIO_SERVER_PORT", "7861"))
    demo.launch(
        server_name="0.0.0.0",
        server_port=server_port,
        share=False,
        show_error=True
    )


if __name__ == "__main__":
    launch_ui()
