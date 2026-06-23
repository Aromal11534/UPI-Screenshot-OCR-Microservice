"""
UPI Screenshot OCR Pipeline
============================
Main module: ties together preprocessing, OCR, and parsing.

Usage:
    python pipeline.py screenshot.png
    python pipeline.py ./screenshots/       (processes all images in folder)
    python pipeline.py screenshot.png -o results.json
"""

import os
import sys
import json
import argparse
from pathlib import Path

# Force UTF-8 output on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import pytesseract
from PIL import Image

from config import TESSERACT_CMD, TESSERACT_LANG, TESSERACT_CONFIG, OUTPUT_DIR
from preprocessor import preprocess_image, preprocess_for_amount
from parser import parse_upi_text, UPITransaction


# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".tif"}


def ocr_image(image_path: str) -> str:
    """
    Run Tesseract OCR on a UPI screenshot.
    Uses two passes for better coverage:
      1. General preprocessing for all text
      2. Amount-tuned preprocessing for currency values
    Merges both results.
    """
    # Pass 1: General text extraction
    preprocessed = preprocess_image(image_path)
    general_text = pytesseract.image_to_string(
        preprocessed,
        lang=TESSERACT_LANG,
        config=TESSERACT_CONFIG
    )

    # Pass 2: Amount-focused extraction
    amount_preprocessed = preprocess_for_amount(image_path)
    amount_text = pytesseract.image_to_string(
        amount_preprocessed,
        lang=TESSERACT_LANG,
        config=TESSERACT_CONFIG
    )

    # Merge: use general text as primary, append amount text for extra coverage
    combined = general_text.strip() + "\n" + amount_text.strip()
    return combined


def process_single(image_path: str, verbose: bool = False) -> UPITransaction:
    """Process a single screenshot and return parsed transaction."""
    print(f"\n{'-' * 50}")
    print(f"[IMG] Processing: {os.path.basename(image_path)}")
    print(f"{'-' * 50}")

    raw_text = ocr_image(image_path)

    if verbose:
        print(f"\n[OCR] Raw OCR Text:\n{raw_text}\n")

    txn = parse_upi_text(raw_text)
    print(txn.summary())

    return txn


def process_batch(input_path: str, output_path: str = None, verbose: bool = False) -> list[dict]:
    """
    Process one image or all images in a directory.
    Returns a list of transaction dicts.
    """
    path = Path(input_path)
    results = []

    if path.is_file():
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            txn = process_single(str(path), verbose)
            results.append(txn.to_dict())
        else:
            print(f"[WARN] Unsupported file format: {path.suffix}")
    elif path.is_dir():
        image_files = sorted([
            f for f in path.iterdir()
            if f.suffix.lower() in SUPPORTED_EXTENSIONS
        ])
        if not image_files:
            print(f"[WARN] No supported images found in {path}")
            return results

        print(f"[SCAN] Found {len(image_files)} image(s) in {path}\n")
        for img_file in image_files:
            try:
                txn = process_single(str(img_file), verbose)
                results.append(txn.to_dict())
            except Exception as e:
                print(f"[ERROR] Error processing {img_file.name}: {e}")
                results.append({"file": img_file.name, "error": str(e)})
    else:
        print(f"[ERROR] Path not found: {input_path}")

    # Save results
    if output_path:
        out = Path(output_path)
    else:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        out = Path(OUTPUT_DIR) / "results.json"

    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[DONE] Results saved to: {out}")

    return results


def main():
    arg_parser = argparse.ArgumentParser(
        description="UPI Screenshot OCR Pipeline — Extract payment details from GPay, PhonePe, Paytm screenshots"
    )
    arg_parser.add_argument(
        "input",
        help="Path to a screenshot image or a directory of images"
    )
    arg_parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: ./results/results.json)",
        default=None
    )
    arg_parser.add_argument(
        "-v", "--verbose",
        help="Print raw OCR text for debugging",
        action="store_true"
    )

    args = arg_parser.parse_args()
    process_batch(args.input, args.output, args.verbose)


if __name__ == "__main__":
    main()
