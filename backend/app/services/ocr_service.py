"""Receipt OCR service using Tesseract (with graceful fallback)."""

import io
import re
from typing import Any

from PIL import Image


def extract_receipt_fields(image_bytes: bytes) -> dict[str, Any]:
    """Extract merchant, amount, and date from a receipt image."""
    try:
        import pytesseract

        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
    except Exception:
        return {
            "ocr_available": False,
            "raw_text": "",
            "suggested_title": "Receipt Expense",
            "suggested_amount": None,
            "suggested_date": None,
            "message": "Tesseract OCR binary not available on host; please enter fields manually.",
        }

    amount_match = re.search(r"(?:INR|Rs\.?|₹)?\s*(\d+(?:\.\d{1,2})?)", text, re.IGNORECASE)
    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    return {
        "ocr_available": True,
        "raw_text": text[:500],
        "suggested_title": lines[0][:80] if lines else "Receipt Expense",
        "suggested_amount": amount_match.group(1) if amount_match else None,
        "suggested_date": date_match.group(1) if date_match else None,
        "message": "Receipt scanned successfully.",
    }

