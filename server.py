"""
UPI OCR Microservice
=====================
REST API that accepts screenshot uploads and returns parsed UPI transaction data.

Endpoints:
    POST /scan          - Upload a single screenshot, get parsed results
    POST /scan/batch    - Upload multiple screenshots, get all results
    GET  /health        - Health check

Authentication:
    Set OCR_API_KEY env var, then pass it as X-API-Key header.
    If OCR_API_KEY is not set, auth is disabled (dev mode).

Run:
    OCR_API_KEY=your-secret-key-here python -m uvicorn server:app --host 0.0.0.0 --port 8008
"""

import os
import secrets
import sys
import tempfile
import uuid
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()  # Load .env file before reading env vars

from fastapi import FastAPI, File, UploadFile, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import pytesseract

from config import TESSERACT_CMD, TESSERACT_LANG, TESSERACT_CONFIG
from preprocessor import preprocess_image, preprocess_for_amount
from parser import parse_upi_text

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff", ".tif"}

# API key from environment variable
API_KEY = os.environ.get("OCR_API_KEY")
ENFORCE_AUTH = os.environ.get("ENFORCE_AUTH", "false").lower() == "true"

if ENFORCE_AUTH and not API_KEY:
    raise ValueError("CRITICAL: ENFORCE_AUTH is true, but OCR_API_KEY is not set. Refusing to start.")

app = FastAPI(
    title="UPI OCR Microservice",
    description="Extract structured payment data from UPI app screenshots (GPay, PhonePe, Paytm, etc.)",
    version="1.0.0",
)

# CORS configuration
# Comma-separated list of allowed origins, or "*" for all
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
allow_origins_list = [origin.strip() for origin in CORS_ORIGINS.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def verify_api_key(x_api_key: str = Header(None)):
    """
    Dependency: validates X-API-Key header.
    If OCR_API_KEY env var is not set and ENFORCE_AUTH is false, auth is skipped (dev mode).
    """
    if API_KEY is None:
        return  # Dev mode — no auth
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")
    if not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API key")



def ocr_image(image_path: str) -> str:
    """Run dual-pass Tesseract OCR on a UPI screenshot."""
    # Pass 1: General text extraction
    preprocessed = preprocess_image(image_path)
    general_text = pytesseract.image_to_string(
        preprocessed,
        lang=TESSERACT_LANG,
        config=TESSERACT_CONFIG,
    )

    # Pass 2: Amount-focused extraction
    amount_preprocessed = preprocess_for_amount(image_path)
    amount_text = pytesseract.image_to_string(
        amount_preprocessed,
        lang=TESSERACT_LANG,
        config=TESSERACT_CONFIG,
    )

    return general_text.strip() + "\n" + amount_text.strip()


def process_upload(file_path: str, include_raw: bool = False) -> dict:
    """Run OCR + parsing on a saved upload and return structured data."""
    raw_text = ocr_image(file_path)
    txn = parse_upi_text(raw_text)
    result = txn.to_dict()
    if not include_raw:
        result.pop("raw_text", None)
    return result


@app.get("/health")
async def health_check():
    """Health check — verifies Tesseract is available."""
    try:
        version = pytesseract.get_tesseract_version()
        return {"status": "ok", "tesseract_version": str(version)}
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": f"Tesseract not available: {e}"},
        )


@app.post("/scan", dependencies=[Depends(verify_api_key)])
async def scan_screenshot(
    file: UploadFile = File(...),
    include_raw: bool = False,
):
    """
    Upload a single UPI screenshot and get parsed transaction data.

    - **file**: Image file (PNG, JPG, JPEG, WEBP, BMP, TIFF)
    - **include_raw**: If true, include raw OCR text in response (for debugging)
    """
    # Validate file type
    ext = Path(file.filename or "").suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}",
        )

    # Save to temp file
    tmp_dir = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, f"{uuid.uuid4().hex}{ext}")

    try:
        contents = await file.read()
        with open(tmp_path, "wb") as f:
            f.write(contents)

        result = process_upload(tmp_path, include_raw)
        return {"success": True, "data": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {e}")

    finally:
        # Cleanup temp file
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        if os.path.exists(tmp_dir):
            os.rmdir(tmp_dir)


@app.post("/scan/batch", dependencies=[Depends(verify_api_key)])
async def scan_batch(
    files: list[UploadFile] = File(...),
    include_raw: bool = False,
):
    """
    Upload multiple UPI screenshots and get parsed results for all.

    - **files**: List of image files
    - **include_raw**: If true, include raw OCR text in response
    """
    results = []
    tmp_dir = tempfile.mkdtemp()

    try:
        for file in files:
            ext = Path(file.filename or "").suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": f"Unsupported file type: {ext}",
                })
                continue

            tmp_path = os.path.join(tmp_dir, f"{uuid.uuid4().hex}{ext}")

            try:
                contents = await file.read()
                with open(tmp_path, "wb") as f:
                    f.write(contents)

                result = process_upload(tmp_path, include_raw)
                results.append({
                    "filename": file.filename,
                    "success": True,
                    "data": result,
                })

            except Exception as e:
                results.append({
                    "filename": file.filename,
                    "success": False,
                    "error": str(e),
                })

            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

    finally:
        if os.path.exists(tmp_dir):
            os.rmdir(tmp_dir)

    return {"success": True, "count": len(results), "results": results}
