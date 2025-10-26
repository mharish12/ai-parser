#!/usr/bin/env python3
"""
Script to install the required spaCy model for product extraction
Run this script after installing the requirements
"""

import subprocess
import sys

def install_spacy_model():
    """Install the English spaCy model"""
    try:
        print("Installing spaCy English model...")
        subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)
        print("✅ spaCy English model installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing spaCy model: {e}")
        print("Please run manually: python -m spacy download en_core_web_sm")
        sys.exit(1)

if __name__ == "__main__":
    install_spacy_model()
