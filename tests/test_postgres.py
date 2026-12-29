"""The same ledger code against a real PostgreSQL, when one is configured."""
import os
import uuid

import pytest

DATABASE_URL = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL or not DATABASE_URL.startswith(("postgres://", "postgresql://")),
    reason="no PostgreSQL configured (set TEST_DATABASE_URL to run this)",
)


def test_schema_and_posting_on_postgres():
    import app.db as db_module
    from app import service

    os.environ["DATABASE_URL"] = DATABASE_URL
    db_module.reset_cache()
    db_module.init_db(force=True)
    service.seed_vendors()
    text = ("Vendor: Gulf Paper\nInvoice No: PG-%s\nInvoice Date: 2026-12-29\n"
            "Subtotal: 1,000.00\nVAT 14%%: 140.00\nTotal: 1,140.00" % uuid.uuid4().hex[:8])
    result = service.ingest_text(text)
    assert result["status"] == "posted"
    balance = service.trial_balance()
    assert balance["balanced"] is True
