"""The pipeline: email in, parsed invoice, checked, written to the sheet, posted to the books.

One function does the work (ingest_email) and everything else reads what it left
behind. Nothing here trusts the invoice: a document that does not add up is held,
not posted, and the reason is stored with it.
"""
import hashlib
import os
import uuid
from datetime import date, datetime, timezone

from . import accounts
from .db import connection, init_db
from .money import fmt, rate_of
from .parse import email_parts, parse_invoice

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def fingerprint(vendor: str, invoice_no: str) -> str:
    raw = f"{(vendor or '').strip().lower()}|{(invoice_no or '').strip().lower()}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- vendors

DEFAULT_VENDORS = [
    {"name": "Nile Office Supplies", "tax_id": "234-567-890", "account_code": "5300"},
    {"name": "Cairo Tech Distribution", "tax_id": "311-204-778", "account_code": "5100"},
    {"name": "Delta Packaging", "tax_id": "455-901-233", "account_code": "5200"},
    {"name": "Gulf Paper", "tax_id": "509-118-402", "account_code": "5300"},
    {"name": "Sinai Logistics", "tax_id": "620-773-115", "account_code": "5400"},
]


def seed_vendors(vendors=None) -> int:
    vendors = vendors or DEFAULT_VENDORS
    added = 0
    with connection() as cur:
        for v in vendors:
            key = v["name"].strip().lower()
            if cur.execute("SELECT id FROM vendors WHERE name_key = %s", (key,)).fetchone():
                continue
            cur.execute(
                "INSERT INTO vendors (id, name, name_key, tax_id, account_code, created_at) VALUES (%s,%s,%s,%s,%s,%s)",
                (new_id("ven"), v["name"], key, v.get("tax_id"), v["account_code"], now()),
            )
            added += 1
    return added


def find_vendor(name: str):
    if not name:
        return None
    with connection() as cur:
        return cur.execute("SELECT * FROM vendors WHERE name_key = %s", (name.strip().lower(),)).fetchone()


def list_vendors():
    with connection() as cur:
        return cur.execute("SELECT name, tax_id, account_code FROM vendors ORDER BY name").fetchall()


# ---------------------------------------------------------------- checks

def run_checks(parsed: dict, vendor_row, existing_invoice) -> list:
    """Every check returns a finding whether it passed or failed, so the UI can show both."""
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    has_fields = all(parsed.get(f) is not None for f in ("vendor", "invoice_no", "invoice_date", "total_cents"))
    add("fields_present", has_fields,
        "vendor, invoice number, date and total are all readable" if has_fields
        else "one of vendor, invoice number, date or total is missing")

    net, vat, total = parsed.get("net_cents"), parsed.get("vat_cents"), parsed.get("total_cents")
    if net is not None and vat is not None and total is not None:
        ok = net + vat == total
        add("arithmetic", ok, f"net {fmt(net)} + VAT {fmt(vat)} = {fmt(net + vat)}, invoice states {fmt(total)}")
    else:
        add("arithmetic", False, "cannot be checked: a component amount is missing")

    if parsed.get("lines"):
        line_sum = sum(l["line_total_cents"] for l in parsed["lines"])
        ok = net is not None and line_sum == net
        add("lines_add_up", ok, f"the {len(parsed['lines'])} lines total {fmt(line_sum)}, the invoice states a net of {fmt(net)}")
    else:
        add("lines_add_up", True, "no line items on the document, nothing to add up")

    rate = parsed.get("vat_rate")
    if rate is None and net and vat is not None:
        rate = rate_of(vat, net)
    ok = rate is not None and abs(rate - accounts.STANDARD_VAT_RATE) <= accounts.VAT_RATE_TOLERANCE
    add("vat_rate", ok, f"VAT is {rate if rate is not None else 'not stated'}%, the standard rate is 14%")

    add("vendor_known", vendor_row is not None,
        f"{parsed.get('vendor')} is in the vendor list" if vendor_row else
        f"{parsed.get('vendor')} is not in the vendor list, so it posts to general purchases and needs a decision")

    add("not_duplicate", existing_invoice is None,
        "this vendor and invoice number have not been seen before" if existing_invoice is None
        else f"already received on {existing_invoice['received_at'][:10]}")

    inv_date = parsed.get("invoice_date")
    future = bool(inv_date and inv_date > date.today().isoformat())
    add("date_not_future", not future, f"invoice date {inv_date}" + (" is in the future" if future else " is on or before today"))
    return checks


def failed(checks, name) -> bool:
    return any(c["check"] == name and not c["ok"] for c in checks)


# ---------------------------------------------------------------- ingest

def ingest_email(raw: bytes, source: str = "email", source_ref: str = "", subject: str = "") -> dict:
    init_db()
    parts = email_parts(raw)
    return ingest_text(parts["text"], source=source, source_ref=source_ref or parts["from"],
                       subject=subject or parts["subject"])


def ingest_text(text: str, source: str = "paste", source_ref: str = "", subject: str = "") -> dict:
    init_db()
    parsed = parse_invoice(text)
    run_id = new_id("run")
    started = now()
    vendor_row = find_vendor(parsed.get("vendor"))
    existing = None
    if parsed.get("vendor") and parsed.get("invoice_no"):
        with connection() as cur:
            existing = cur.execute(
                "SELECT * FROM invoices WHERE fingerprint = %s",
                (fingerprint(parsed["vendor"], parsed["invoice_no"]),),
            ).fetchone()
    checks = run_checks(parsed, vendor_row, existing)

    if parsed["issues"] and (parsed.get("total_cents") is None or parsed.get("vendor") is None
                             or parsed.get("invoice_no") is None or parsed.get("invoice_date") is None):
        detail = "; ".join(i["detail"] for i in parsed["issues"])
        return _finish(run_id, started, source, source_ref, subject, "failed", detail, None, checks)

    if existing is not None:
        with connection() as cur:
            cur.execute(
                "INSERT INTO exceptions (id, invoice_id, kind, detail, created_at, resolved) VALUES (%s,%s,%s,%s,%s,0)",
                (new_id("exc"), existing["id"], "duplicate",
                 f"{parsed['vendor']} invoice {parsed['invoice_no']} was already received on "
                 f"{existing['received_at'][:10]}; this email was not posted again", now()),
            )
        return _finish(run_id, started, source, source_ref, subject, "duplicate",
                       f"duplicate of invoice {parsed['invoice_no']}", existing["id"], checks)

    held = failed(checks, "arithmetic")
    status = "held" if held else "posted"
    account_code = vendor_row["account_code"] if vendor_row else accounts.DEFAULT_EXPENSE
    invoice_id = new_id("inv")
    received = now()
    with connection() as cur:
        cur.execute(
            """INSERT INTO invoices (id, vendor, vendor_tax_id, invoice_no, invoice_date, currency, net_cents,
               vat_cents, vat_rate, total_cents, source, source_ref, received_at, status, fingerprint)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (invoice_id, parsed["vendor"], parsed.get("vendor_tax_id"), parsed["invoice_no"],
             parsed["invoice_date"], parsed.get("currency", "EGP"), parsed.get("net_cents"),
             parsed.get("vat_cents"), parsed.get("vat_rate"), parsed.get("total_cents"),
             source, source_ref, received, status, fingerprint(parsed["vendor"], parsed["invoice_no"])),
        )
        for i, line in enumerate(parsed["lines"], start=1):
            cur.execute(
                "INSERT INTO invoice_lines (id, invoice_id, line_no, description, qty, unit_cents, line_total_cents) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (new_id("line"), invoice_id, i, line["description"], line["qty"], line["unit_cents"], line["line_total_cents"]),
            )
        row_no = cur.execute("SELECT COALESCE(MAX(row_no), 0) + 1 AS n FROM sheet_rows").fetchone()["n"]
        cur.execute(
            """INSERT INTO sheet_rows (id, invoice_id, row_no, entry_date, vendor, invoice_no, net_cents, vat_cents,
               total_cents, account_code, status, created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (new_id("row"), invoice_id, row_no, parsed["invoice_date"], parsed["vendor"], parsed["invoice_no"],
             parsed.get("net_cents"), parsed.get("vat_cents"), parsed.get("total_cents"), account_code, status, received),
        )
        for check in checks:
            if not check["ok"]:
                cur.execute(
                    "INSERT INTO exceptions (id, invoice_id, kind, detail, created_at, resolved) VALUES (%s,%s,%s,%s,%s,0)",
                    (new_id("exc"), invoice_id, check["check"], check["detail"], now()),
                )
        if not held:
            _post_journal(cur, invoice_id, parsed, account_code)

    return _finish(run_id, started, source, source_ref, subject, status,
                   "held: the invoice does not add up" if held else "posted to the sheet and the ledger",
                   invoice_id, checks)


def _post_journal(cur, invoice_id: str, parsed: dict, expense_code: str) -> None:
    entry_no = cur.execute("SELECT COUNT(*) AS n FROM journal_entries").fetchone()["n"] + 1
    entry_id = new_id("je")
    net = parsed.get("net_cents") or 0
    vat = parsed.get("vat_cents") or 0
    total = parsed.get("total_cents") or (net + vat)
    cur.execute(
        "INSERT INTO journal_entries (id, entry_no, entry_date, memo, invoice_id, created_at) VALUES (%s,%s,%s,%s,%s,%s)",
        (entry_id, f"JE-{parsed['invoice_date'][:4]}-{entry_no:04d}", parsed["invoice_date"],
         f"{parsed['vendor']} invoice {parsed['invoice_no']}", invoice_id, now()),
    )
    for code, debit, credit in ((expense_code, net, 0), (accounts.VAT_INPUT, vat, 0), (accounts.PAYABLE, 0, total)):
        if debit == 0 and credit == 0:
            continue
        cur.execute(
            "INSERT INTO journal_lines (id, entry_id, account_code, account_name, debit_cents, credit_cents) VALUES (%s,%s,%s,%s,%s,%s)",
            (new_id("jl"), entry_id, code, accounts.account_name(code), debit, credit),
        )


def _finish(run_id, started, source, source_ref, subject, status, detail, invoice_id, checks) -> dict:
    with connection() as cur:
        cur.execute(
            """INSERT INTO ingest_runs (id, started_at, source, source_ref, subject, status, detail, invoice_id)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (run_id, started, source, source_ref, subject, status, detail, invoice_id),
        )
    return {"run_id": run_id, "status": status, "detail": detail, "invoice_id": invoice_id, "checks": checks}


# ---------------------------------------------------------------- seeding the demo

def sample_files():
    """The sample inbox, from disk when it is there and from the packaged copy otherwise."""
    folder = os.path.join(DATA_DIR, "emails")
    if os.path.isdir(folder):
        found = sorted(f for f in os.listdir(folder) if f.endswith(".eml"))
        if found:
            return found
    from . import sample_data
    return sorted(sample_data.EMAILS_B64)


def sample_bytes(name: str) -> bytes:
    """One sample email as bytes, wherever this deployment keeps it."""
    import base64
    path = os.path.join(DATA_DIR, "emails", os.path.basename(name))
    if os.path.isfile(path):
        with open(path, "rb") as fh:
            return fh.read()
    from . import sample_data
    return base64.b64decode(sample_data.EMAILS_B64[os.path.basename(name)])


def seed_demo(force: bool = False) -> dict:
    """Replay the sample inbox once, so the live app opens with real work already done."""
    init_db()
    seed_vendors()
    with connection() as cur:
        marker = cur.execute("SELECT v FROM meta WHERE k = %s", ("seeded",)).fetchone()
        if marker and not force:
            return {"seeded": False, "reason": "already seeded"}
    results = []
    for name in sample_files():
        results.append({"sample": name, **ingest_email(sample_bytes(name), source="sample-inbox", source_ref=name)})
    with connection() as cur:
        cur.execute("INSERT INTO meta (k, v) VALUES (%s,%s)", ("seeded", now()))
    return {"seeded": True, "count": len(results), "results": results}


# ---------------------------------------------------------------- reads

def sheet_rows(limit: int = 200):
    with connection() as cur:
        return cur.execute(
            """SELECT row_no, entry_date, vendor, invoice_no, net_cents, vat_cents, total_cents, account_code, status
               FROM sheet_rows ORDER BY row_no DESC LIMIT %s""", (limit,)).fetchall()


def runs(limit: int = 30):
    with connection() as cur:
        return cur.execute(
            "SELECT id, started_at, source, source_ref, subject, status, detail, invoice_id FROM ingest_runs ORDER BY started_at DESC LIMIT %s",
            (limit,)).fetchall()


def exceptions(limit: int = 100):
    with connection() as cur:
        return cur.execute(
            "SELECT id, invoice_id, kind, detail, created_at, resolved FROM exceptions ORDER BY created_at DESC LIMIT %s",
            (limit,)).fetchall()


def trial_balance():
    with connection() as cur:
        rows = cur.execute(
            """SELECT account_code, account_name, SUM(debit_cents) AS debit_cents, SUM(credit_cents) AS credit_cents
               FROM journal_lines GROUP BY account_code, account_name ORDER BY account_code""").fetchall()
    total_debit = sum(r["debit_cents"] or 0 for r in rows)
    total_credit = sum(r["credit_cents"] or 0 for r in rows)
    return {"rows": rows, "total_debit_cents": total_debit, "total_credit_cents": total_credit,
            "balanced": total_debit == total_credit}


def invoice_detail(invoice_id: str):
    with connection() as cur:
        invoice = cur.execute("SELECT * FROM invoices WHERE id = %s", (invoice_id,)).fetchone()
        if not invoice:
            return None
        lines = cur.execute("SELECT line_no, description, qty, unit_cents, line_total_cents FROM invoice_lines WHERE invoice_id = %s ORDER BY line_no", (invoice_id,)).fetchall()
        entries = cur.execute("SELECT id, entry_no, entry_date, memo FROM journal_entries WHERE invoice_id = %s", (invoice_id,)).fetchall()
        journal = [{**e, "lines": cur.execute(
            "SELECT account_code, account_name, debit_cents, credit_cents FROM journal_lines WHERE entry_id = %s ORDER BY account_code",
            (e["id"],)).fetchall()} for e in entries]
        exc = cur.execute("SELECT kind, detail, created_at FROM exceptions WHERE invoice_id = %s ORDER BY created_at", (invoice_id,)).fetchall()
    return {"invoice": invoice, "lines": lines, "journal": journal, "exceptions": exc}


def summary():
    with connection() as cur:
        counts = cur.execute("SELECT status, COUNT(*) AS n FROM invoices GROUP BY status").fetchall()
        totals = cur.execute(
            "SELECT COALESCE(SUM(total_cents),0) AS total, COALESCE(SUM(vat_cents),0) AS vat FROM invoices WHERE status = %s",
            ("posted",)).fetchone()
        open_exc = cur.execute("SELECT COUNT(*) AS n FROM exceptions WHERE resolved = 0").fetchone()["n"]
    by_status = {row["status"]: row["n"] for row in counts}
    return {"invoices": sum(by_status.values()), "by_status": by_status,
            "posted_total_cents": totals["total"], "posted_vat_cents": totals["vat"],
            "open_exceptions": open_exc}
