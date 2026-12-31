# Star export

Written by `scripts/export_star.py` out of the app's own database (`../fatoura.db`). No row is typed by hand; an empty table is written with its header and says 0 rows.

| file | table | rows | columns |
| --- | --- | --- | --- |
| `exceptions` | exceptions | 5 | id, invoice_id, kind, detail, created_at, resolved |
| `ingest_runs` | ingest_runs | 8 | id, started_at, source, source_ref, subject, status, detail, invoice_id |
| `invoice_lines` | invoice_lines | 10 | id, invoice_id, line_no, description, qty, unit_cents, line_total_cents |
| `invoices` | invoices | 7 | id, vendor, vendor_tax_id, invoice_no, invoice_date, currency, net_cents, vat_cents, vat_rate, total_cents, source, source_ref, received_at, status, fingerprint |
| `journal_entries` | journal_entries | 6 | id, entry_no, entry_date, memo, invoice_id, created_at |
| `journal_lines` | journal_lines | 18 | id, entry_id, account_code, account_name, debit_cents, credit_cents |
| `sheet_rows` | sheet_rows | 7 | id, invoice_id, row_no, entry_date, vendor, invoice_no, net_cents, vat_cents, total_cents, account_code, status, created_at |
| `dim_vendors` | vendors | 5 | id, name, name_key, tax_id, account_code, created_at |

Fact tables keep the grain of their source table: one row per record. Dimension tables are the tables marked `dim_`; join them on the id column they share with the fact table (`party_id`, `invoice_id`, `code`, ...).
