"""HTTP surface: the app, the API, and the honest status page."""
import csv
import io
import os
from pathlib import Path
import time

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import service
from .db import using_postgres

PUBLIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")

app = FastAPI(title="Fatoura - invoice inbox to the books", version="1.0.0",
              description="An invoice arrives by email, is parsed, checked, written to a sheet and posted as a double-entry journal.")

_seeded_checked = False
_hits: dict = {}
LIMIT_PER_MINUTE = 60


def _rate_limit(request: Request, bucket: str = "write") -> None:
    key = f"{bucket}:{request.client.host if request.client else 'anon'}"
    now = time.time()
    window = _hits.setdefault(key, [])
    window[:] = [t for t in window if now - t < 60]
    if len(window) >= LIMIT_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many requests, try again in a minute")
    window.append(now)


def ensure_seeded() -> None:
    """The live app opens with the sample inbox already processed."""
    global _seeded_checked
    if _seeded_checked:
        return
    try:
        service.seed_demo()
    finally:
        _seeded_checked = True


@app.get("/api/health")
def health():
    return {"status": "ok", "database": "postgres" if using_postgres() else "sqlite"}


@app.get("/api/status")
def status():
    ensure_seeded()
    summary = service.summary()
    balance = service.trial_balance()
    return {
        "service": "fatoura",
        "version": app.version,
        "database": "postgres" if using_postgres() else "sqlite",
        "checks": [
            {"name": "database", "ok": True, "detail": "connected"},
            {"name": "sample inbox", "ok": summary["invoices"] > 0, "detail": f"{summary['invoices']} invoices processed"},
            {"name": "ledger balances", "ok": balance["balanced"],
             "detail": f"debits {balance['total_debit_cents']} = credits {balance['total_credit_cents']}"},
            {"name": "open exceptions", "ok": True, "detail": f"{summary['open_exceptions']} open, each one listed with its reason"},
        ],
        "summary": summary,
    }


@app.post("/api/seed")
def seed(request: Request):
    _rate_limit(request)
    return service.seed_demo(force=False)


def _manifest() -> dict:
    import json
    path = os.path.join(service.DATA_DIR, "manifest.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    from . import sample_data
    return json.loads(sample_data.MANIFEST_JSON)


@app.get("/api/samples")
def samples():
    manifest = _manifest()
    done = {r["source_ref"] for r in service.runs(limit=500) if r.get("source_ref")}
    for inv in manifest["invoices"]:
        inv["already_ran"] = f"{inv['key']}.eml" in done
    return manifest


@app.post("/api/ingest/sample/{key}")
def ingest_sample(key: str, request: Request):
    _rate_limit(request)
    name = os.path.basename(key if key.endswith(".eml") else f"{key}.eml")
    if name not in service.sample_files():
        raise HTTPException(status_code=404, detail="no such sample email")
    result = service.ingest_email(service.sample_bytes(name), source="sample-inbox", source_ref=name)
    return {**result, "detail_view": service.invoice_detail(result["invoice_id"]) if result["invoice_id"] else None}


@app.post("/api/ingest/upload")
async def ingest_upload(request: Request, file: UploadFile = File(...)):
    _rate_limit(request)
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="empty file")
    if file.filename and file.filename.lower().endswith(".eml"):
        result = service.ingest_email(raw, source="upload", source_ref=file.filename)
    else:
        text = raw.decode("utf-8", "replace")
        if raw[:4] == b"%PDF":
            from .parse import pdf_text
            text = pdf_text(raw)
        result = service.ingest_text(text, source="upload", source_ref=file.filename or "upload")
    return {**result, "detail_view": service.invoice_detail(result["invoice_id"]) if result["invoice_id"] else None}


@app.post("/api/ingest/text")
async def ingest_text(request: Request):
    _rate_limit(request)
    payload = await request.json()
    text = (payload or {}).get("text") or ""
    if not text.strip():
        raise HTTPException(status_code=400, detail='send {"text": "..."} with the invoice text')
    result = service.ingest_text(text, source="api", source_ref=(payload or {}).get("reference", "api"))
    return {**result, "detail_view": service.invoice_detail(result["invoice_id"]) if result["invoice_id"] else None}


@app.get("/api/summary")
def summary():
    ensure_seeded()
    return service.summary()


@app.get("/api/sheet")
def sheet(format: str = "json", limit: int = 200):
    ensure_seeded()
    rows = service.sheet_rows(limit=limit)
    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["row", "date", "vendor", "invoice_no", "net_egp", "vat_egp", "total_egp", "account", "status"])
        for r in rows:
            writer.writerow([r["row_no"], r["entry_date"], r["vendor"], r["invoice_no"],
                             f"{(r['net_cents'] or 0)/100:.2f}", f"{(r['vat_cents'] or 0)/100:.2f}",
                             f"{(r['total_cents'] or 0)/100:.2f}", r["account_code"], r["status"]])
        return Response(content=buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=fatoura-sheet.csv"})
    return {"count": len(rows), "rows": rows}


@app.get("/api/ledger")
def ledger():
    ensure_seeded()
    return service.trial_balance()


@app.get("/api/exceptions")
def exceptions():
    ensure_seeded()
    return {"count": len(service.exceptions()), "exceptions": service.exceptions()}


@app.post("/api/exceptions/{exception_id}/resolve")
def resolve(exception_id: str, request: Request):
    _rate_limit(request)
    from .db import connection
    with connection() as cur:
        if not cur.execute("SELECT id FROM exceptions WHERE id = %s", (exception_id,)).fetchone():
            raise HTTPException(status_code=404, detail="no such exception")
        cur.execute("UPDATE exceptions SET resolved = 1 WHERE id = %s", (exception_id,))
    return {"resolved": exception_id}


@app.get("/api/runs")
def runs(limit: int = 30):
    ensure_seeded()
    return {"count": len(service.runs(limit=limit)), "runs": service.runs(limit=limit)}


@app.get("/api/invoices/{invoice_id}")
def invoice(invoice_id: str):
    detail = service.invoice_detail(invoice_id)
    if not detail:
        raise HTTPException(status_code=404, detail="no such invoice")
    return detail


@app.get("/api/vendors")
def vendors():
    ensure_seeded()
    return {"vendors": service.list_vendors()}


app.mount("/static", StaticFiles(directory=os.path.join(PUBLIC, "static")), name="static")


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    """The dashboard built from the star export: one self-contained file, no CDN."""
    return (Path(__file__).resolve().parent.parent / "dashboard" / "dashboard.html").read_text(encoding="utf-8")


@app.get("/")
def index():
    return FileResponse(os.path.join(PUBLIC, "index.html"))


@app.get("/case-study")
def case_study():
    return FileResponse(os.path.join(PUBLIC, "case-study.html"))


@app.get("/robots.txt")
def robots():
    return PlainTextResponse("User-agent: *\nAllow: /\n")


@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
