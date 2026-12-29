"""One tiny database layer that speaks PostgreSQL in production and SQLite in tests.

Every statement is written once with %s placeholders; the SQLite path rewrites
them to ? so the same SQL runs in both engines. Money is stored as integer
piastres, never as a float.
"""
import contextlib
import os
import sqlite3
import threading

def database_url() -> str:
    return os.environ.get("DATABASE_URL", "").strip()


def sqlite_path() -> str:
    return os.environ.get("SQLITE_PATH", "/tmp/fatoura.db")

_lock = threading.Lock()
_initialized = False


def using_postgres() -> bool:
    return database_url().startswith(("postgres://", "postgresql://"))


class Cursor:
    """A cursor that returns dicts and hides the placeholder difference."""

    def __init__(self, cur, pg: bool):
        self._cur = cur
        self._pg = pg

    def execute(self, sql: str, params=()):
        if not self._pg:
            sql = sql.replace("%s", "?")
        self._cur.execute(sql, params)
        return self

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]

    def fetchone(self):
        row = self._cur.fetchone()
        return dict(row) if row else None

    def scalar(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return list(row.values())[0] if isinstance(row, dict) else row[0]


@contextlib.contextmanager
def connection():
    if using_postgres():
        import psycopg2
        import psycopg2.extras

        conn = psycopg2.connect(database_url(), connect_timeout=10,
                                cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            yield Cursor(conn.cursor(), True)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        conn = sqlite3.connect(sqlite_path(), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        try:
            yield Cursor(conn.cursor(), False)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS vendors (
        id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, name_key TEXT UNIQUE NOT NULL,
        tax_id TEXT, account_code TEXT NOT NULL, created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS invoices (
        id TEXT PRIMARY KEY, vendor TEXT, vendor_tax_id TEXT, invoice_no TEXT,
        invoice_date TEXT, currency TEXT, net_cents INTEGER, vat_cents INTEGER,
        vat_rate REAL, total_cents INTEGER, source TEXT, source_ref TEXT,
        received_at TEXT, status TEXT NOT NULL, fingerprint TEXT NOT NULL)""",
    "CREATE UNIQUE INDEX IF NOT EXISTS invoices_fingerprint ON invoices(fingerprint)",
    """CREATE TABLE IF NOT EXISTS invoice_lines (
        id TEXT PRIMARY KEY, invoice_id TEXT NOT NULL, line_no INTEGER,
        description TEXT, qty REAL, unit_cents INTEGER, line_total_cents INTEGER)""",
    """CREATE TABLE IF NOT EXISTS sheet_rows (
        id TEXT PRIMARY KEY, invoice_id TEXT NOT NULL, row_no INTEGER NOT NULL,
        entry_date TEXT, vendor TEXT, invoice_no TEXT, net_cents INTEGER,
        vat_cents INTEGER, total_cents INTEGER, account_code TEXT,
        status TEXT, created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS journal_entries (
        id TEXT PRIMARY KEY, entry_no TEXT NOT NULL, entry_date TEXT NOT NULL,
        memo TEXT, invoice_id TEXT, created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS journal_lines (
        id TEXT PRIMARY KEY, entry_id TEXT NOT NULL, account_code TEXT NOT NULL,
        account_name TEXT NOT NULL, debit_cents INTEGER NOT NULL DEFAULT 0,
        credit_cents INTEGER NOT NULL DEFAULT 0)""",
    """CREATE TABLE IF NOT EXISTS exceptions (
        id TEXT PRIMARY KEY, invoice_id TEXT, kind TEXT NOT NULL, detail TEXT,
        created_at TEXT NOT NULL, resolved INTEGER NOT NULL DEFAULT 0)""",
    """CREATE TABLE IF NOT EXISTS ingest_runs (
        id TEXT PRIMARY KEY, started_at TEXT NOT NULL, source TEXT, source_ref TEXT,
        subject TEXT, status TEXT NOT NULL, detail TEXT, invoice_id TEXT)""",
    """CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)""",
]


def init_db(force: bool = False) -> None:
    global _initialized
    with _lock:
        if _initialized and not force:
            return
        with connection() as cur:
            for stmt in SCHEMA:
                cur.execute(stmt)
        _initialized = True


def reset_cache() -> None:
    """Tests switch databases between cases; forget the initialised flag."""
    global _initialized
    _initialized = False
