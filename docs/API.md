# API

Base URL: `https://fatoura-invoices.vercel.app`

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/health` | liveness, and which database is in use |
| GET | `/api/status` | the checks a visitor can see: database, sample inbox, ledger balances, open exceptions |
| GET | `/api/summary` | counts by status, posted value, VAT recorded, open exceptions |
| GET | `/api/samples` | the eight sample emails, and whether each one has already run |
| POST | `/api/ingest/sample/{key}` | replay one sample email through the pipeline |
| POST | `/api/ingest/upload` | multipart `file`: `.eml`, `.pdf` or `.txt` |
| POST | `/api/ingest/text` | `{"text": "...", "reference": "optional"}` |
| GET | `/api/sheet?format=json\|csv` | the sheet rows |
| GET | `/api/ledger` | trial balance and whether it balances |
| GET | `/api/exceptions` | every exception with its reason |
| POST | `/api/exceptions/{id}/resolve` | mark one resolved |
| GET | `/api/runs` | every email that came in, with what happened |
| GET | `/api/invoices/{id}` | one invoice with its lines, journal entry and exceptions |
| GET | `/api/vendors` | the vendor list and the account each one posts to |

## Example

```bash
curl -s -X POST https://fatoura-invoices.vercel.app/api/ingest/text \
  -H 'Content-Type: application/json' \
  -d '{"text":"Vendor: Delta Packaging\nInvoice No: DP-1001\nInvoice Date: 2026-12-29\nSubtotal: 500.00\nVAT 14%: 70.00\nTotal: 570.00"}' | jq
```

```json
{
  "status": "posted",
  "detail": "posted to the sheet and the ledger",
  "checks": [{"check": "arithmetic", "ok": true, "detail": "net 500.00 + VAT 70.00 = 570.00, invoice states 570.00"}]
}
```

## Wiring a real inbox

An IMAP poller or an inbound-email webhook posts the raw message to
`/api/ingest/upload` as `file`. Nothing else changes: the same parser, the same
checks, the same ledger.
