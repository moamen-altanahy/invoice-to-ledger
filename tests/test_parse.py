import os

from app.parse import email_parts, parse_invoice

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "data", "emails")


def read(name):
    with open(os.path.join(SAMPLES, name), "rb") as fh:
        return fh.read()


def test_email_parts_reads_the_pdf_attachment():
    parts = email_parts(read("01-nile-office-clean.eml"))
    assert "Invoice NOS-2026-0142" in parts["subject"]
    assert parts["attachments"][0]["content_type"] == "application/pdf"
    assert "Nile Office Supplies" in parts["text"]


def test_clean_invoice_parses_completely():
    inv = parse_invoice(email_parts(read("01-nile-office-clean.eml"))["text"])
    assert inv["vendor"] == "Nile Office Supplies"
    assert inv["invoice_no"] == "NOS-2026-0142"
    assert inv["invoice_date"] == "2026-12-18"
    assert (inv["net_cents"], inv["vat_cents"], inv["total_cents"]) == (910000, 127400, 1037400)
    assert inv["vat_rate"] == 14.0
    assert len(inv["lines"]) == 2
    assert inv["lines"][0]["description"] == "A4 paper ream"
    assert inv["issues"] == []


def test_wrong_vat_rate_is_reported_as_stated():
    inv = parse_invoice(email_parts(read("07-cairo-tech-wrong-vat.eml"))["text"])
    assert inv["vat_rate"] == 10.0
    assert inv["vat_cents"] == 50000


def test_derives_total_when_the_invoice_leaves_it_out():
    text = "Vendor: Delta Packaging\nInvoice No: DP-1\nDate: 2026-12-21\nSubtotal: 100.00\nVAT 14%: 14.00"
    inv = parse_invoice(text)
    assert inv["total_cents"] == 11400


def test_missing_fields_are_reported_not_invented():
    inv = parse_invoice("Vendor: Delta Packaging\nSubtotal: 100.00\nVAT 14%: 14.00")
    assert inv["invoice_no"] is None
    kinds = {i["kind"] for i in inv["issues"]}
    assert "missing_field" in kinds


def test_empty_document_is_unreadable():
    inv = parse_invoice("   ")
    assert inv["issues"][0]["kind"] == "unreadable"


def test_line_items_are_read_from_the_pipe_table():
    inv = parse_invoice(email_parts(read("02-cairo-tech-clean.eml"))["text"])
    assert [l["description"] for l in inv["lines"]] == ["Dell 24in monitor", "USB-C dock"]
    assert inv["lines"][0]["line_total_cents"] == 3750000
