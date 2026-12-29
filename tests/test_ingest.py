import os

from app import service

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "data", "emails")


def run_sample(name, db):
    with open(os.path.join(SAMPLES, name), "rb") as fh:
        return service.ingest_email(fh.read(), source="test", source_ref=name)


def test_clean_invoice_posts_a_balanced_entry(db):
    result = run_sample("01-nile-office-clean.eml", db)
    assert result["status"] == "posted"
    balance = service.trial_balance()
    assert balance["balanced"] is True
    assert balance["total_debit_cents"] == balance["total_credit_cents"] == 1037400
    detail = service.invoice_detail(result["invoice_id"])
    assert detail["journal"][0]["entry_no"].startswith("JE-2026-")
    codes = {l["account_code"]: (l["debit_cents"], l["credit_cents"]) for l in detail["journal"][0]["lines"]}
    assert codes["5300"] == (910000, 0)
    assert codes["1300"] == (127400, 0)
    assert codes["2000"] == (0, 1037400)


def test_sheet_row_carries_the_vendor_account(db):
    run_sample("02-cairo-tech-clean.eml", db)
    row = service.sheet_rows()[0]
    assert row["account_code"] == "5100"
    assert row["total_cents"] == 5255400


def test_duplicate_is_refused_and_not_posted_twice(db):
    first = run_sample("01-nile-office-clean.eml", db)
    second = run_sample("04-nile-office-duplicate.eml", db)
    assert first["status"] == "posted"
    assert second["status"] == "duplicate"
    assert second["invoice_id"] == first["invoice_id"]
    assert service.summary()["invoices"] == 1
    kinds = [e["kind"] for e in service.exceptions()]
    assert "duplicate" in kinds


def test_invoice_that_does_not_add_up_is_held_not_posted(db):
    result = run_sample("06-sinai-arithmetic.eml", db)
    assert result["status"] == "held"
    detail = service.invoice_detail(result["invoice_id"])
    assert detail["journal"] == []
    assert service.trial_balance()["total_debit_cents"] == 0
    assert any(e["kind"] == "arithmetic" for e in detail["exceptions"])


def test_unknown_vendor_posts_but_is_flagged(db):
    result = run_sample("05-alnour-unknown-vendor.eml", db)
    assert result["status"] == "posted"
    detail = service.invoice_detail(result["invoice_id"])
    assert any(e["kind"] == "vendor_known" for e in detail["exceptions"])
    assert service.sheet_rows()[0]["account_code"] == "5000"


def test_wrong_vat_rate_posts_but_is_flagged(db):
    result = run_sample("07-cairo-tech-wrong-vat.eml", db)
    assert result["status"] == "posted"
    detail = service.invoice_detail(result["invoice_id"])
    assert any(e["kind"] == "vat_rate" for e in detail["exceptions"])


def test_lines_that_do_not_add_up_are_flagged(db):
    result = run_sample("08-gulf-paper-lines-mismatch.eml", db)
    assert result["status"] == "posted"
    detail = service.invoice_detail(result["invoice_id"])
    assert any(e["kind"] == "lines_add_up" for e in detail["exceptions"])


def test_seed_replays_the_whole_inbox_once(db):
    first = service.seed_demo()
    assert first["seeded"] is True
    assert first["count"] == 8
    second = service.seed_demo()
    assert second["seeded"] is False
    summary = service.summary()
    assert summary["invoices"] == 7
    assert summary["by_status"]["held"] == 1
    assert summary["open_exceptions"] == 5


def test_text_without_an_amount_is_refused(db):
    result = service.ingest_text("Hello, please find our invoice attached.")
    assert result["status"] == "failed"
    assert result["invoice_id"] is None
