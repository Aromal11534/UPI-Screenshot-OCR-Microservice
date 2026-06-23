"""Quick test script for the OCR microservice API."""
import json
import sys
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError
import uuid

API_URL = "http://localhost:8000"


def test_health():
    print("=== Health Check ===")
    r = urlopen(f"{API_URL}/health")
    data = json.loads(r.read())
    print(json.dumps(data, indent=2))
    print()


def test_scan(image_path: str):
    print(f"=== Scan: {Path(image_path).name} ===")

    # Build multipart form data manually
    boundary = uuid.uuid4().hex
    filename = Path(image_path).name

    with open(image_path, "rb") as f:
        file_data = f.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: image/jpeg\r\n"
        f"\r\n"
    ).encode() + file_data + f"\r\n--{boundary}--\r\n".encode()

    req = Request(
        f"{API_URL}/scan",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    r = urlopen(req)
    data = json.loads(r.read())
    print(json.dumps(data, indent=2))
    print()


if __name__ == "__main__":
    test_health()

    # Test with all images in screenshots/
    screenshots = Path("screenshots")
    for img in sorted(screenshots.iterdir()):
        if img.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
            test_scan(str(img))
