"""
Configuration for the UPI OCR pipeline.
Update TESSERACT_CMD to match your Tesseract installation path.
"""

import os
import shutil
import sys


def _find_tesseract() -> str:
    """Auto-detect Tesseract path based on OS."""
    # Check env var first
    env_path = os.environ.get("TESSERACT_CMD")
    if env_path:
        return env_path

    # Check if tesseract is on PATH (Linux/Mac/Docker)
    found = shutil.which("tesseract")
    if found:
        return found

    # Windows default install locations
    if sys.platform == "win32":
        for path in [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]:
            if os.path.isfile(path):
                return path

    # Fallback
    return "tesseract"


TESSERACT_CMD = _find_tesseract()

# Directory to scan for screenshots
INPUT_DIR = os.environ.get("INPUT_DIR", "./screenshots")

# Directory to save results
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "./results")

# Tesseract config for English text
TESSERACT_LANG = "eng"
TESSERACT_CONFIG = "--oem 3 --psm 6"  # LSTM engine, assume uniform block of text
