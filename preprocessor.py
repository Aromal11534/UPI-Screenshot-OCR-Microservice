"""
Image preprocessing to improve OCR accuracy on UPI screenshots.
"""

import cv2
import numpy as np


def preprocess_image(image_path: str) -> np.ndarray:
    """
    Load and preprocess a UPI screenshot for optimal Tesseract OCR.

    Steps:
      1. Load image
      2. Resize if too small (upscale for better OCR)
      3. Convert to grayscale
      4. Apply adaptive thresholding for clean text
      5. Denoise

    Returns the preprocessed image as a numpy array.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {image_path}")

    # Upscale small images — Tesseract works best at ~300 DPI
    height, width = img.shape[:2]
    if width < 1000:
        scale = 1500 / width
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Adaptive threshold to handle varying backgrounds (dark mode, light mode)
    thresh = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=15,
        C=10
    )

    # Mild denoise to clean up artifacts without losing text edges
    denoised = cv2.medianBlur(thresh, 3)

    return denoised


def preprocess_for_amount(image_path: str) -> np.ndarray:
    """
    Specialized preprocessing tuned for large currency amounts
    (bold text, sometimes colored) on UPI screens.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {image_path}")

    height, width = img.shape[:2]
    if width < 1000:
        scale = 2000 / width
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Otsu's thresholding works well for high-contrast amount text
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    return binary
