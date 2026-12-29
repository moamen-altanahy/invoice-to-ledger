import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DB_FILE = os.path.join(tempfile.gettempdir(), "fatoura_test.db")


def _fresh():
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(DB_FILE + suffix)
        except FileNotFoundError:
            pass


@pytest.fixture()
def db():
    _fresh()
    os.environ["SQLITE_PATH"] = DB_FILE
    os.environ.pop("DATABASE_URL", None)
    import app.db as db_module
    from app import service
    db_module.reset_cache()
    db_module.init_db(force=True)
    service.seed_vendors()
    yield db_module
    _fresh()


@pytest.fixture()
def client(db):
    from fastapi.testclient import TestClient
    from app.main import app
    import app.main as main_module
    main_module._seeded_checked = False
    main_module._hits.clear()
    return TestClient(app)
