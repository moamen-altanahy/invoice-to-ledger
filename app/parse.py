"""From a raw email to invoice fields, without trusting the invoice.

Two separate jobs:
  * email_parts()  splits an .eml into headers, body text and attachments
  * parse_invoice() reads the fields and line items out of the text

The parser never decides whether an invoice is acceptable; it reports what it
found and what it could not find, and service.py makes the accounting decision.
"""
import email
import io
import re
from email import policy
from datetime import datetime

from .money import MoneyError, to_cents

INVOICE_NO = re.compile(r"(?im)^\s*invoice\s*(?:no\.?|number|#)\s*[:\-]\s*([A-Za-z0-9][A-Za-z0-9\-/_]*)")
VENDOR = re.compile(r"(?im)^\s*(?:vendor|seller|supplier|from)\s*[:\-]\s*(.+?)\s*$")
VENDOR_TAX = re.compile(r"(?im)^\s*(?:vendor\s*)?tax\s*(?:id|no\.?|number)\s*[:\-]\s*([0-9\-]{5,})")
DATE = re.compile(r"(?im)^\s*(?:invoice\s*)?date\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})")
CURRENCY = re.compile(r"(?im)^\s*currency\s*[:\-]\s*([A-Z]{3})\b")
SUBTOTAL = re.compile(r"(?im)^\s*(?:subtotal|sub-total|net\s*(?:amount|total))\s*[:\-]?\s*([\d,]+(?:\.\d{1,2})?)")
VAT = re.compile(r"(?im)^\s*(?:vat|tax|sales\s*tax)\s*(?:(\d{1,2}(?:\.\d+)?)\s*%)?\s*[:\-]?\s*([\d,]+(?:\.\d{1,2})?)")
TOTAL = re.compile(r"(?im)^\s*(?:grand\s*total|total\s*(?:due|amount)?|amount\s*due)\s*[:\-]?\s*([\d,]+(?:\.\d{1,2})?)\s*$")
ITEM_ROW = re.compile(
    r"(?m)^\s*(?P<desc>[A-Za-z\u0600-\u06FF][^|\t]{2,60}?)\s*[|\t]\s*"
    r"(?P<qty>\d+(?:\.\d+)?)\s*[|\t]\s*(?P<unit>[\d,]+(?:\.\d{1,2})?)\s*[|\t]\s*"
    r"(?P<total>[\d,]+(?:\.\d{1,2})?)\s*$"
)


def pdf_text(raw: bytes) -> str:
    """Text of a PDF, or '' when the file cannot be read."""
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - pypdf is in requirements
        return ""
    try:
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""


def email_parts(raw: bytes) -> dict:
    """Split an .eml file into the pieces the invoice parser needs."""
    msg = email.message_from_bytes(raw, policy=policy.default)
    body_parts, attachments = [], []
    for part in msg.walk():
        ctype = part.get_content_type()
        disposition = (part.get("Content-Disposition") or "").lower()
        if part.is_multipart():
            continue
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename or "attachment" in disposition:
            attachments.append({"filename": filename or "attachment", "content_type": ctype, "bytes": payload})
        elif ctype == "text/plain":
            body_parts.append(payload.decode(part.get_content_charset() or "utf-8", "replace"))
    text = "\n".join(body_parts)
    for att in attachments:
        if att["content_type"] == "application/pdf" or att["filename"].lower().endswith(".pdf"):
            att["text"] = pdf_text(att["bytes"])
            text = text + "\n" + att["text"]
        elif att["filename"].lower().endswith((".txt", ".csv")):
            att["text"] = att["bytes"].decode("utf-8", "replace")
            text = text + "\n" + att["text"]
    return {
        "subject": str(msg.get("Subject") or ""),
        "from": str(msg.get("From") or ""),
        "date": str(msg.get("Date") or ""),
        "text": text,
        "attachments": attachments,
    }


def _date(value: str):
    value = value.strip()
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            continue
    return None


def parse_invoice(text: str) -> dict:
    """Read the fields a purchase invoice has to carry. Missing is None, not zero."""
    result = {
        "vendor": None, "vendor_tax_id": None, "invoice_no": None, "invoice_date": None,
        "currency": "EGP", "net_cents": None, "vat_cents": None, "vat_rate": None,
        "total_cents": None, "lines": [], "issues": [],
    }
    if not text or not text.strip():
        result["issues"].append({"kind": "unreadable", "detail": "no text could be read from the email or its attachments"})
        return result

    if m := VENDOR.search(text):
        result["vendor"] = re.sub(r"\s+", " ", m.group(1)).strip(" .-")
    if m := VENDOR_TAX.search(text):
        result["vendor_tax_id"] = m.group(1).strip()
    if m := INVOICE_NO.search(text):
        result["invoice_no"] = m.group(1).strip()
    if m := DATE.search(text):
        result["invoice_date"] = _date(m.group(1))
        if result["invoice_date"] is None:
            result["issues"].append({"kind": "date_unreadable", "detail": f"could not read the invoice date {m.group(1)!r}"})
    if m := CURRENCY.search(text):
        result["currency"] = m.group(1).upper()

    for field, pattern in (("net_cents", SUBTOTAL), ("total_cents", TOTAL)):
        if m := pattern.search(text):
            try:
                result[field] = to_cents(m.group(1))
            except MoneyError:
                pass
    if m := VAT.search(text):
        if m.group(1):
            result["vat_rate"] = float(m.group(1))
        try:
            result["vat_cents"] = to_cents(m.group(2))
        except MoneyError:
            pass

    for m in ITEM_ROW.finditer(text):
        try:
            unit = to_cents(m.group("unit"))
            line_total = to_cents(m.group("total"))
        except MoneyError:
            continue
        result["lines"].append({
            "description": re.sub(r"\s+", " ", m.group("desc")).strip(),
            "qty": float(m.group("qty")),
            "unit_cents": unit,
            "line_total_cents": line_total,
        })

    # Fill what can be derived, and say so instead of guessing silently.
    if result["net_cents"] is None and result["total_cents"] is not None and result["vat_cents"] is not None:
        result["net_cents"] = result["total_cents"] - result["vat_cents"]
    if result["vat_cents"] is None and result["total_cents"] is not None and result["net_cents"] is not None:
        result["vat_cents"] = result["total_cents"] - result["net_cents"]
    if result["total_cents"] is None and result["net_cents"] is not None and result["vat_cents"] is not None:
        result["total_cents"] = result["net_cents"] + result["vat_cents"]

    for field, label in (("vendor", "vendor name"), ("invoice_no", "invoice number"),
                         ("invoice_date", "invoice date"), ("total_cents", "invoice total")):
        if result[field] is None:
            result["issues"].append({"kind": "missing_field", "detail": f"the {label} is not on the invoice"})
    return result
