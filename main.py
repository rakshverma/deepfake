"""
Main entry point for the Secure Two-Factor Facial Authentication System.
"""
from src.ui.gradio_app import launch_ui


def main():
    """Launch the authentication system UI."""
    print("🔐 Starting Secure Two-Factor Facial Authentication System...")
    print("=" * 60)
    print("Features:")
    print("  ✓ Password Authentication")
    print("  ✓ Facial Recognition with Deepfake Detection")
    print("  ✓ Two-Factor Authentication (TOTP)")
    print("=" * 60)
    print("\nLaunching web interface...")
    
    launch_ui()


if __name__ == "__main__":
    main()
