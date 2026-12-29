"""Build the sample invoices the demo replays: real PDFs inside real .eml files.

Every invoice here is invented, but every one is a document a parser has to deal
with, and four of the eight carry a problem on purpose (a duplicate, an unknown
vendor, arithmetic that does not add up, a VAT rate that is not 14%).
Run: python scripts/build_samples.py
"""
import json
import os
from email.message import EmailMessage
from email.utils import format_datetime
from datetime import datetime, timezone

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PDF = os.path.join(HERE, "data", "invoices")
OUT_EML = os.path.join(HERE, "data", "emails")

VENDORS = [
    {"name": "Nile Office Supplies", "tax_id": "234-567-890", "account_code": "5300"},
    {"name": "Cairo Tech Distribution", "tax_id": "311-204-778", "account_code": "5100"},
    {"name": "Delta Packaging", "tax_id": "455-901-233", "account_code": "5200"},
    {"name": "Gulf Paper", "tax_id": "509-118-402", "account_code": "5300"},
    {"name": "Sinai Logistics", "tax_id": "620-773-115", "account_code": "5400"},
]

INVOICES = [
    {
        "key": "01-nile-office-clean", "vendor": "Nile Office Supplies", "tax_id": "234-567-890",
        "invoice_no": "NOS-2026-0142", "date": "2026-12-18", "sent": "2026-12-18T09:12:00+02:00",
        "lines": [("A4 paper ream", 40, "85.00", "3,400.00"), ("Toner cartridge HP 26A", 6, "950.00", "5,700.00")],
        "subtotal": "9,100.00", "vat_rate": 14, "vat": "1,274.00", "total": "10,374.00",
        "expect": "posted",
    },
    {
        "key": "02-cairo-tech-clean", "vendor": "Cairo Tech Distribution", "tax_id": "311-204-778",
        "invoice_no": "CTD-4471", "date": "2026-12-20", "sent": "2026-12-20T11:40:00+02:00",
        "lines": [("Dell 24in monitor", 3, "12,500.00", "37,500.00"), ("USB-C dock", 2, "4,300.00", "8,600.00")],
        "subtotal": "46,100.00", "vat_rate": 14, "vat": "6,454.00", "total": "52,554.00",
        "expect": "posted",
    },
    {
        "key": "03-delta-packaging-clean", "vendor": "Delta Packaging", "tax_id": "455-901-233",
        "invoice_no": "DP-881", "date": "2026-12-21", "sent": "2026-12-21T08:05:00+02:00",
        "lines": [("Carton 40x30x30", 1200, "12.50", "15,000.00")],
        "subtotal": "15,000.00", "vat_rate": 14, "vat": "2,100.00", "total": "17,100.00",
        "expect": "posted",
    },
    {
        "key": "04-nile-office-duplicate", "vendor": "Nile Office Supplies", "tax_id": "234-567-890",
        "invoice_no": "NOS-2026-0142", "date": "2026-12-18", "sent": "2026-12-22T10:30:00+02:00",
        "lines": [("A4 paper ream", 40, "85.00", "3,400.00"), ("Toner cartridge HP 26A", 6, "950.00", "5,700.00")],
        "subtotal": "9,100.00", "vat_rate": 14, "vat": "1,274.00", "total": "10,374.00",
        "expect": "duplicate",
    },
    {
        "key": "05-alnour-unknown-vendor", "vendor": "Al Nour Trading", "tax_id": "771-330-088",
        "invoice_no": "ANT-2026-77", "date": "2026-12-23", "sent": "2026-12-23T14:22:00+02:00",
        "lines": [("Cleaning supplies (bulk)", 1, "22,000.00", "22,000.00")],
        "subtotal": "22,000.00", "vat_rate": 14, "vat": "3,080.00", "total": "25,080.00",
        "expect": "posted_with_exception",
    },
    {
        "key": "06-sinai-arithmetic", "vendor": "Sinai Logistics", "tax_id": "620-773-115",
        "invoice_no": "SL-5590", "date": "2026-12-24", "sent": "2026-12-24T16:48:00+02:00",
        "lines": [("Freight Cairo to Alexandria", 1, "18,000.00", "18,000.00")],
        "subtotal": "18,000.00", "vat_rate": 14, "vat": "2,520.00", "total": "20,700.00",
        "expect": "held_arithmetic",
    },
    {
        "key": "07-cairo-tech-wrong-vat", "vendor": "Cairo Tech Distribution", "tax_id": "311-204-778",
        "invoice_no": "CTD-4500", "date": "2026-12-26", "sent": "2026-12-26T09:55:00+02:00",
        "lines": [("Network switch 24 port", 1, "5,000.00", "5,000.00")],
        "subtotal": "5,000.00", "vat_rate": 10, "vat": "500.00", "total": "5,500.00",
        "expect": "posted_with_exception",
    },
    {
        "key": "08-gulf-paper-lines-mismatch", "vendor": "Gulf Paper", "tax_id": "509-118-402",
        "invoice_no": "GP-300", "date": "2026-12-27", "sent": "2026-12-27T12:10:00+02:00",
        "lines": [("Roll paper 80cm", 10, "600.00", "6,000.00"), ("Roll paper 120cm", 5, "600.00", "3,000.00")],
        "subtotal": "9,500.00", "vat_rate": 14, "vat": "1,330.00", "total": "10,830.00",
        "expect": "posted_with_exception",
    },
]


def render_pdf(inv: dict, path: str) -> None:
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4
    y = height - 60
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "INVOICE")
    y -= 30
    c.setFont("Helvetica", 10)
    for line in (
        f"Vendor: {inv['vendor']}",
        f"Vendor Tax ID: {inv['tax_id']}",
        f"Invoice No: {inv['invoice_no']}",
        f"Invoice Date: {inv['date']}",
        "Currency: EGP",
    ):
        c.drawString(50, y, line)
        y -= 16
    y -= 10
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Description | Qty | Unit price | Line total")
    y -= 16
    c.setFont("Helvetica", 10)
    for desc, qty, unit, total in inv["lines"]:
        c.drawString(50, y, f"{desc} | {qty} | {unit} | {total}")
        y -= 16
    y -= 12
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Subtotal: {inv['subtotal']}")
    y -= 16
    c.drawString(50, y, f"VAT {inv['vat_rate']}%: {inv['vat']}")
    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, f"Total: {inv['total']}")
    y -= 30
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(50, y, "Sample document generated for a portfolio demonstration. Not a real tax invoice.")
    c.showPage()
    c.save()


def build_eml(inv: dict, pdf_path: str, path: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = f"Invoice {inv['invoice_no']} from {inv['vendor']}"
    msg["From"] = f"{inv['vendor']} <billing@{inv['vendor'].lower().replace(' ', '')}.example>"
    msg["To"] = "accounts@moamen-demo.example"
    msg["Date"] = format_datetime(datetime.fromisoformat(inv["sent"]))
    msg.set_content(
        f"Dear accounts,\n\nPlease find attached invoice {inv['invoice_no']} dated {inv['date']} "
        f"for EGP {inv['total']}.\n\nRegards,\n{inv['vendor']}\n"
    )
    with open(pdf_path, "rb") as fh:
        msg.add_attachment(fh.read(), maintype="application", subtype="pdf",
                           filename=f"{inv['invoice_no']}.pdf")
    with open(path, "wb") as fh:
        fh.write(msg.as_bytes())


def main() -> None:
    os.makedirs(OUT_PDF, exist_ok=True)
    os.makedirs(OUT_EML, exist_ok=True)
    manifest = {"vendors": VENDORS, "invoices": []}
    for inv in INVOICES:
        pdf_path = os.path.join(OUT_PDF, f"{inv['key']}.pdf")
        eml_path = os.path.join(OUT_EML, f"{inv['key']}.eml")
        render_pdf(inv, pdf_path)
        build_eml(inv, pdf_path, eml_path)
        manifest["invoices"].append({
            "key": inv["key"], "vendor": inv["vendor"], "invoice_no": inv["invoice_no"],
            "invoice_date": inv["date"], "total": inv["total"], "vat_rate": inv["vat_rate"],
            "expect": inv["expect"], "subject": f"Invoice {inv['invoice_no']} from {inv['vendor']}",
            "sent": inv["sent"],
        })
    with open(os.path.join(HERE, "data", "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {len(INVOICES)} invoices to data/invoices and data/emails")


if __name__ == "__main__":
    main()
