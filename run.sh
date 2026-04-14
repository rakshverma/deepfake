#!/bin/bash
# Run script for the Secure Two-Factor Facial Authentication System

echo "🔐 Secure Two-Factor Facial Authentication System"
echo "=================================================="
echo ""
echo "Starting application..."
echo ""

# Check if uv is installed
if ! command -v uv &> /dev/null
then
    echo "❌ Error: UV is not installed"
    echo "Please install UV: https://github.com/astral-sh/uv"
    exit 1
fi

# Sync dependencies if needed
if [ ! -d ".venv" ]; then
    echo "📦 Installing dependencies..."
    uv sync
    echo ""
fi

# Run the application
echo "🚀 Launching web interface..."
echo "Access at: http://localhost:7860"
echo ""
echo "Press Ctrl+C to stop"
echo ""

uv run main.py
