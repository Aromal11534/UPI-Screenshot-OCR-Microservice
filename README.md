# UPI Screenshot OCR Pipeline

Extract structured payment data from UPI app screenshots (Google Pay, PhonePe, Paytm, BHIM, etc.) using Tesseract OCR.

## Extracted Fields

| Field          | Example                        |
|----------------|--------------------------------|
| Amount         | ₹1,500.00                     |
| UPI ID         | user@okaxis                    |
| Transaction ID | T2406241234567890              |
| UTR Number     | 123456789012                   |
| Date           | 24 Jun 2026                    |
| Time           | 2:30 PM                        |
| Status         | Success / Failed / Pending     |
| Sender         | John Doe                       |
| Receiver       | Jane Smith                     |
| Bank Reference | ABCD1234567                    |
| App Source      | Google Pay / PhonePe / Paytm   |

## Setup

### 1. Install Tesseract OCR Engine

**Windows:**
Download and install from: https://github.com/UB-Mannheim/tesseract/wiki

Default install path: `C:\Program Files\Tesseract-OCR\tesseract.exe`

**Linux:**
```bash
sudo apt install tesseract-ocr
```

**Mac:**
```bash
brew install tesseract
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure (Optional)

Edit `config.py` to update:
- `TESSERACT_CMD` — path to Tesseract binary (if not default)
- `INPUT_DIR` — default screenshot directory
- `OUTPUT_DIR` — where results are saved

Or set environment variables:
```bash
set TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
set INPUT_DIR=./screenshots
set OUTPUT_DIR=./results
```

## Usage

### Single Screenshot
```bash
python pipeline.py screenshot.png
```

### Batch (All Images in a Folder)
```bash
python pipeline.py ./screenshots/
```

### With Verbose OCR Output (for debugging)
```bash
python pipeline.py screenshot.png -v
```

### Custom Output Path
```bash
python pipeline.py ./screenshots/ -o my_results.json
```

## Output

Results are saved as JSON:

```json
[
  {
    "amount": "₹1500.00",
    "upi_id": "user@okaxis",
    "transaction_id": "T2406241234567890",
    "utr_number": "123456789012",
    "date": "24 Jun 2026",
    "time": "2:30 PM",
    "status": "Success",
    "sender": null,
    "receiver": "Jane Smith",
    "bank_ref": null,
    "app_source": "Google Pay",
    "raw_text": "..."
  }
]
```

## Project Structure

```
ocr-pipeline/
├── config.py          # Configuration (Tesseract path, dirs)
├── preprocessor.py    # Image preprocessing for OCR
├── parser.py          # Regex parser for UPI fields
├── pipeline.py        # Main CLI entry point
├── requirements.txt   # Python dependencies
├── screenshots/       # Drop your screenshots here
└── results/           # JSON output goes here
```

## Tips for Best Results

1. **Use full screenshots** — don't crop too tightly, include the full payment confirmation screen
2. **Avoid blurry images** — clear, sharp screenshots give much better OCR
3. **Dark mode works fine** — the preprocessor handles both light and dark themes
4. **Use `-v` flag** to see raw OCR text when debugging extraction issues
