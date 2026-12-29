# Fatoura — an invoice inbox that posts itself

A supplier invoice arrives by email. It is parsed, checked, written to a sheet,
and posted to a double-entry ledger — and everything the pipeline could not
accept is written down with its reason instead of being skipped.

- **Live app:** https://fatoura-invoices.vercel.app
- **Case study:** https://fatoura-invoices.vercel.app/case-study
- **API docs:** https://fatoura-invoices.vercel.app/docs
- **Status:** https://fatoura-invoices.vercel.app/api/status

## What it does

| Step | Detail |
| --- | --- |
| Read | Splits the `.eml`, reads the body and every PDF/text attachment |
| Parse | Vendor, tax id, invoice number, date, currency, line items, subtotal, VAT rate, total |
| Check | Fields present, arithmetic, line items vs net, VAT rate, known vendor, duplicate, date not in the future |
| Sheet | One row per invoice, CSV download that opens in Excel or Google Sheets |
| Post | One journal entry: expense debit, VAT input debit, accounts payable credit |

A document that does not add up is **held**: the sheet row exists, the reason is
stored, and no journal entry is written. A duplicate is refused by a fingerprint
of the vendor and invoice number, not by somebody noticing.

## The chart of accounts

| Code | Account |
| --- | --- |
| 5000 | Purchases — general |
| 5100 | IT equipment |
| 5200 | Packaging |
| 5300 | Paper and printing |
| 5400 | Freight in |
| 1300 | VAT input (recoverable) |
| 2000 | Accounts payable |

Money is stored as an integer number of piastres. No floats touch an amount.

## Run it locally

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/build_samples.py     # writes the 8 sample .eml files and their PDFs
uvicorn app.main:app --reload        # http://127.0.0.1:8000
```

Without `DATABASE_URL` the app uses SQLite in `/tmp/fatoura.db`, so it runs with
nothing installed but Python.

## Tests

```bash
pytest -q                       # 39 tests on SQLite
TEST_DATABASE_URL=postgresql://... pytest -q   # also runs the PostgreSQL test
```

CI runs both: the SQLite suite on every push, and the same posting code against a
real PostgreSQL service container.

## Deploy

Vercel, with `DATABASE_URL` pointing at a hosted PostgreSQL. The function entry
point is `api/index.py`; the app lives in `app/`.

## Data

The eight invoices, the vendors and the amounts are invented. They are built by
`scripts/build_samples.py`, which renders a real PDF and wraps it in a real
`.eml` for each one. Four of the eight carry a problem on purpose: a duplicate, an
unknown vendor, arithmetic that does not add up, and a VAT rate that is not 14%.

## What it is not

- Not a full accounting system: no period close, no bank reconciliation, no
  multi-currency, no tax filing.
- The inbox side is an adapter: an IMAP poller or any provider's inbound webhook
  posting to `/api/ingest/upload`. The live demo replays stored `.eml` files.
- Text-based PDFs only; a scanned invoice would need OCR.

## API

See [`docs/API.md`](docs/API.md) or the OpenAPI page at `/docs`.
