import re
import io
from datetime import datetime
from pathlib import Path
import fitz
from PIL import Image
import pytesseract

DATE_RE = r"(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"

def _date(value):
    if not value: return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m-%d-%Y", "%d-%m-%Y", "%m/%d/%y"):
        try: return datetime.strptime(value.strip(), fmt).date()
        except ValueError: pass
    return None

def _money(text, labels):
    for label in labels:
        match = re.search(rf"{label}\s*[:\-]?\s*(?:USD|INR|EUR|GBP|\$|₹|€|£)?\s*([\d,]+(?:\.\d{{2}})?)", text, re.I)
        if match:
            try: return float(match.group(1).replace(",", ""))
            except ValueError: pass
    return None

def extract_text(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        doc = fitz.open(stream=content, filetype="pdf")
        text = "\n".join(page.get_text("text") for page in doc).strip()
        if text: return text
        pages = []
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            pages.append(pytesseract.image_to_string(image))
        return "\n".join(pages)
    image = Image.open(io.BytesIO(content))
    return pytesseract.image_to_string(image)

def extract_invoice_fields(text: str) -> dict:
    def find(pattern):
        m = re.search(pattern, text, re.I | re.M)
        return m.group(1).strip() if m else None

    vendor = find(r"^\s*(?:From:\s*)?([A-Z][A-Za-z0-9&.,' -]{2,})\s*$")
    number = find(r"(?:Invoice\s*(?:No\.?|Number|#))\s*[:#\-]?\s*([A-Z0-9][A-Z0-9\-\/]+)")
    inv_date = find(r"(?:Invoice\s*Date|Date)\s*[:\-]?\s*(" + DATE_RE + r")")
    due_date = find(r"(?:Due\s*Date|Payment\s*Due)\s*[:\-]?\s*(" + DATE_RE + r")")
    subtotal = _money(text, [r"Subtotal"])
    tax = _money(text, [r"Tax", r"VAT", r"GST"])
    total = _money(text, [r"Grand\s*Total", r"Amount\s*Due", r"Total"])
    currency = "INR" if ("₹" in text or re.search(r"\bINR\b", text)) else "EUR" if ("€" in text or re.search(r"\bEUR\b", text)) else "GBP" if ("£" in text or re.search(r"\bGBP\b", text)) else "USD"
    return {
        "vendor": vendor, "invoice_number": number, "invoice_date": _date(inv_date),
        "due_date": _date(due_date), "subtotal": subtotal, "tax": tax,
        "total": total, "currency": currency, "raw_text": text
    }
