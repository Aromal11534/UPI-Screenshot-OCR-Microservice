"""
Regex-based parser to extract structured UPI fields from raw OCR text.
Handles GPay, PhonePe, Paytm, and other common UPI app formats.
"""

import re
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class UPITransaction:
    """Structured representation of a UPI payment."""
    amount: Optional[str] = None
    upi_id: Optional[str] = None
    transaction_id: Optional[str] = None
    utr_number: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    status: Optional[str] = None
    sender: Optional[str] = None
    receiver: Optional[str] = None
    bank_ref: Optional[str] = None
    app_source: Optional[str] = None
    raw_text: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def summary(self) -> str:
        lines = ["=== UPI Transaction ==="]
        if self.app_source:
            lines.append(f"  App:            {self.app_source}")
        if self.status:
            lines.append(f"  Status:         {self.status}")
        if self.amount:
            lines.append(f"  Amount:         {self.amount}")
        if self.sender:
            lines.append(f"  Sender:         {self.sender}")
        if self.receiver:
            lines.append(f"  Receiver:       {self.receiver}")
        if self.upi_id:
            lines.append(f"  UPI ID:         {self.upi_id}")
        if self.transaction_id:
            lines.append(f"  Transaction ID: {self.transaction_id}")
        if self.utr_number:
            lines.append(f"  UTR Number:     {self.utr_number}")
        if self.bank_ref:
            lines.append(f"  Bank Ref:       {self.bank_ref}")
        if self.date:
            lines.append(f"  Date:           {self.date}")
        if self.time:
            lines.append(f"  Time:           {self.time}")
        return "\n".join(lines)


def detect_app(text: str) -> Optional[str]:
    """Try to identify which UPI app the screenshot is from."""
    text_lower = text.lower()
    if "google pay" in text_lower or "gpay" in text_lower or "tez" in text_lower:
        return "Google Pay"
    if "phonepe" in text_lower or "phone pe" in text_lower:
        return "PhonePe"
    if "paytm" in text_lower:
        return "Paytm"
    if "bhim" in text_lower:
        return "BHIM"
    if "amazon pay" in text_lower:
        return "Amazon Pay"
    if "cred" in text_lower:
        return "CRED"
    if "whatsapp" in text_lower:
        return "WhatsApp Pay"
    # Heuristic: PhonePe shows "Payment Successful" + "UPI Ref No"
    if "payment successful" in text_lower and "upi ref" in text_lower:
        return "PhonePe (detected)"
    # Heuristic: PhonePe shows "Money Sent" + "UPI Ref"
    if "money sent" in text_lower and "upi ref" in text_lower:
        return "PhonePe (detected)"
    # Heuristic: Paytm shows "Paid Successfully" + "Ref. No"
    if "paid successfully" in text_lower and "ref. no" in text_lower:
        return "Paytm (detected)"
    return None


# Word-to-number map for amounts written as words (e.g., "One Rupee")
_WORD_NUMBERS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
    'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'twenty': 20,
    'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70,
    'eighty': 80, 'ninety': 90, 'hundred': 100, 'thousand': 1000, 'lakh': 100000,
}


def _word_to_number(word: str) -> Optional[float]:
    """Convert a simple word amount like 'one' to a number."""
    return _WORD_NUMBERS.get(word.lower().strip())


def extract_amount(text: str) -> Optional[str]:
    """
    Extract payment amount. Handles formats:
      ₹1,000.00 | Rs. 500 | Rs 1000 | INR 250.50 | ₹1,00,000
      "One Rupee" | "Sending 1" | "Sending ₹500"
    """
    patterns = [
        # ₹ symbol with optional comma-separated Indian numbering
        r'[₹]\s*([\d,]+(?:\.\d{1,2})?)',
        # Rs. or Rs or INR prefix
        r'(?:Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)',
        # "Sending ₹500" or "Sending 1" (common in Paytm/PhonePe)
        r'(?:sending)\s*[₹]?\s*([\d,]+(?:\.\d{1,2})?)',
        # "Paid" or "Received" followed by amount
        r'(?:paid|received|sent|debited|credited)\s*[₹]?\s*([\d,]+(?:\.\d{1,2})?)',
        # Amount followed by "paid" / "sent"
        r'([\d,]+(?:\.\d{1,2})?)\s*(?:paid|sent|received)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amt = match.group(1).replace(",", "")
            try:
                val = float(amt)
                if 0.01 <= val <= 10_000_000:
                    return f"₹{amt}"
            except ValueError:
                continue

    # Try word-based amounts: "One Rupee", "Five Hundred Rupees"
    word_match = re.search(
        r'(one|two|three|four|five|six|seven|eight|nine|ten|'
        r'eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|'
        r'eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|'
        r'eighty|ninety|hundred|thousand|lakh)\s*(?:rupees?|rs)',
        text, re.IGNORECASE
    )
    if word_match:
        val = _word_to_number(word_match.group(1))
        if val is not None:
            return f"₹{int(val)}" if val == int(val) else f"₹{val}"

    return None


def extract_upi_id(text: str) -> Optional[str]:
    """
    Extract UPI ID (VPA). Format: username@bankhandle
    Examples: user@okaxis, 9876543210@ybl, merchant@paytm
    """
    # Common UPI bank handles
    handles = (
        r'oksbi|okaxis|okicici|okhdfcbank|ybl|ibl|axl|upi|apl|paytm|'
        r'sbi|icici|hdfcbank|axisbank|kotak|indus|federal|rbl|boi|'
        r'pnb|unionbank|canara|idfcfirst|freecharge|amazon|cred|slice|jupiter'
    )
    pattern = rf'([\w.\-]+@(?:{handles}))\b'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    # Fallback: generic pattern
    generic = re.search(r'([\w.\-]+@[a-z]{2,20})\b', text, re.IGNORECASE)
    if generic:
        candidate = generic.group(1).lower()
        # Filter out email addresses
        if not any(ext in candidate for ext in ['gmail', 'yahoo', 'hotmail', 'outlook', 'email', 'mail']):
            return candidate
    return None


def extract_transaction_id(text: str) -> Optional[str]:
    """
    Extract Transaction ID / Reference Number.
    Usually a 12-digit numeric string or alphanumeric code.
    """
    patterns = [
        # Labeled explicitly
        r'(?:transaction\s*(?:id|no|number|ref))[:\s#]*([A-Za-z0-9]{8,35})',
        r'(?:txn\s*(?:id|no|number|ref)?)[:\s#]*([A-Za-z0-9]{8,35})',
        # "UPI Ref No" / "UPI Ref. No" (PhonePe format)
        r'(?:upi\s*ref\.?\s*no\.?)[:\s#]*([A-Za-z0-9]{8,35})',
        # "Ref. No:" or "Ref No:" (Paytm format)
        r'(?:ref\.?\s*no\.?)[:\s#]*([A-Za-z0-9]{8,35})',
        r'(?:ref(?:erence)?\s*(?:id|no\.?|number)?)[:\s#]*([A-Za-z0-9]{8,35})',
        r'(?:order\s*(?:id|no|number)?)[:\s#]*([A-Za-z0-9]{8,35})',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def extract_utr(text: str) -> Optional[str]:
    """Extract UTR (Unique Transaction Reference) — typically 12 digits."""
    patterns = [
        r'(?:UTR)[:\s#]*(\d{12,16})',
        r'(?:bank\s*ref(?:erence)?)[:\s#]*(\d{12,16})',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def extract_date(text: str) -> Optional[str]:
    """
    Extract date. Handles common Indian formats:
      24 Jun 2026 | 24/06/2026 | Jun 24, 2026 | 2026-06-24 | 24-06-2026
      24 Jun, (without year — common in Paytm)
    """
    patterns = [
        # 24 Jun 2026 or 24 June 2026
        r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})',
        # Jun 24, 2026
        r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})',
        # 24/06/2026 or 24-06-2026
        r'(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
        # 2026-06-24 (ISO)
        r'(\d{4}[/\-]\d{1,2}[/\-]\d{1,2})',
        # 24 Jun, or 24 Jun (without year — Paytm style)
        r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*),?',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def extract_time(text: str) -> Optional[str]:
    """Extract time. Handles 12h and 24h formats."""
    patterns = [
        # 12:30 PM, 2:45 am
        r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))',
        # 14:30:00 or 14:30
        r'(\d{1,2}:\d{2}(?::\d{2})?)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None


def extract_status(text: str) -> Optional[str]:
    """Detect payment status from common keywords."""
    text_lower = text.lower()
    success_keywords = [
        'success', 'successful', 'completed', 'paid', 'done', 'approved',
        'money sent',       # PhonePe
        'payment successful' # PhonePe / generic
    ]
    fail_keywords = ['failed', 'failure', 'declined', 'unsuccessful', 'rejected']
    pending_keywords = ['pending', 'processing', 'in progress']

    for kw in success_keywords:
        if kw in text_lower:
            return "Success"
    for kw in fail_keywords:
        if kw in text_lower:
            return "Failed"
    for kw in pending_keywords:
        if kw in text_lower:
            return "Pending"
    return None


def extract_names(text: str) -> tuple[Optional[str], Optional[str]]:
    """
    Try to extract sender/receiver names.
    Looks for patterns like "Paid to <Name>", "To: Name", "From: Name",
    "Debited from <Bank>" (PhonePe).
    Uses single-line matching to avoid grabbing garbage across newlines.
    """
    sender = None
    receiver = None

    # Process line by line to avoid cross-line noise
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        # "To:" / "Paid to" / "Sent to" (GPay, PhonePe, generic)
        if not receiver:
            to_match = re.match(
                r'(?:paid\s+to|sent\s+to|transferred\s+to|to)[:\s]+([A-Z][a-zA-Z\s]{1,30})',
                line, re.IGNORECASE
            )
            if to_match:
                name = to_match.group(1).strip()
                if len(re.sub(r'[^a-zA-Z]', '', name)) >= 2:
                    receiver = name

        # "From:" / "Received from" / "Debited from" (PhonePe uses "Debited from")
        if not sender:
            from_match = re.match(
                r'(?:received\s+from|debited\s+from|from)[:\s]+([A-Z][a-zA-Z\s]{1,30})',
                line, re.IGNORECASE
            )
            if from_match:
                name = from_match.group(1).strip()
                if len(re.sub(r'[^a-zA-Z]', '', name)) >= 2:
                    sender = name

    return sender, receiver


def extract_bank_ref(text: str) -> Optional[str]:
    """Extract bank reference number."""
    match = re.search(
        r'(?:bank\s*ref(?:erence)?(?:\s*(?:no|number|id))?)[:\s#]*([A-Za-z0-9]{6,25})',
        text, re.IGNORECASE
    )
    return match.group(1) if match else None


def parse_upi_text(raw_text: str) -> UPITransaction:
    """
    Main parser: takes raw OCR text and returns a structured UPITransaction.
    """
    txn = UPITransaction(raw_text=raw_text)

    txn.app_source = detect_app(raw_text)
    txn.amount = extract_amount(raw_text)
    txn.upi_id = extract_upi_id(raw_text)
    txn.transaction_id = extract_transaction_id(raw_text)
    txn.utr_number = extract_utr(raw_text)
    txn.date = extract_date(raw_text)
    txn.time = extract_time(raw_text)
    txn.status = extract_status(raw_text)
    txn.bank_ref = extract_bank_ref(raw_text)

    sender, receiver = extract_names(raw_text)
    txn.sender = sender
    txn.receiver = receiver

    return txn
