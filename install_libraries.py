#!/usr/bin/env python3
"""
Installation script for Football Simulation Application
This script helps install the required libraries for the application.
"""

import subprocess
import sys
import os

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 7):
        print("❌ Error: Python 3.7 or higher is required!")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version}")
    return True

def check_pip():
    """Check if pip is available"""
    try:
        import pip
        print("✅ pip is available")
        return True
    except ImportError:
        print("❌ pip is not available")
        return False

def install_pip():
    """Try to install pip"""
    print("🔧 Attempting to install pip...")
    try:
        subprocess.check_call([sys.executable, "-m", "ensurepip", "--upgrade"])
        print("✅ pip installed successfully")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install pip automatically")
        print("Please install pip manually:")
        print("1. Download get-pip.py from https://bootstrap.pypa.io/get-pip.py")
        print("2. Run: python get-pip.py")
        return False

def install_library(library):
    """Install a single library"""
    print(f"📦 Installing {library}...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", library])
        print(f"✅ {library} installed successfully")
        return True
    except subprocess.CalledProcessError:
        print(f"❌ Failed to install {library}")
        return False

def main():
    """Main installation function"""
    print("🚀 Football Simulation Application - Library Installer")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        return
    
    # Check pip
    if not check_pip():
        if not install_pip():
            return
    
    # Required libraries
    libraries = [
        "numpy>=1.21.0",
        "matplotlib>=3.5.0",
        "PySide6>=6.5.0",
    ]
    
    print("\n📋 Installing required libraries...")
    print("=" * 30)
    
    success_count = 0
    for library in libraries:
        if install_library(library):
            success_count += 1
    
    print("\n" + "=" * 50)
    if success_count == len(libraries):
        print("🎉 All libraries installed successfully!")
        print("You can now run the application with: python app_qt.py")
    else:
        print(f"⚠️  {len(libraries) - success_count} libraries failed to install")
        print("Please try installing them manually:")
        print("pip install numpy matplotlib PySide6")

    print("\n📝 Alternative installation methods:")
    print("1. Using conda: conda install numpy matplotlib")
    print("2. Using python -m pip: python -m pip install numpy matplotlib PySide6")
    print("3. Download from: https://pypi.org/")

if __name__ == "__main__":
    main() 