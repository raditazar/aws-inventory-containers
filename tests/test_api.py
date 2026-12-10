import importlib.util
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DB_FILE = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{DB_FILE.as_posix()}"

sys.path.insert(0, str(ROOT / "services" / "inventory-api"))

from fastapi.testclient import TestClient  # noqa: E402


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inventory = load("inventory_main", ROOT / "services" / "inventory-api" / "main.py")
audit = load("audit_main", ROOT / "services" / "stock-audit-service" / "main.py")


@pytest.fixture(scope="module")
def api():
    with TestClient(inventory.app) as client:
        yield client


@pytest.fixture(scope="module")
def audit_api():
    with TestClient(audit.app) as client:
        yield client


NEW_ITEM = {"item_id": "INV-T01", "name": "Test Keyboard", "category": "Peripherals", "quantity": 12, "unit_price": 250000.0}


def test_health(api):
    res = api.get("/health")
    assert res.status_code == 200
    assert res.json()["database"] == "connected"


def test_seed_item_exists(api):
    assert api.get("/items/INV-001").status_code == 200


def test_crud_flow(api):
    assert api.post("/items", json=NEW_ITEM).status_code == 201
    assert api.post("/items", json=NEW_ITEM).status_code == 409
    assert api.get("/items/INV-T01").json()["quantity"] == 12
    assert any(i["item_id"] == "INV-T01" for i in api.get("/items").json())

    update = {k: v for k, v in NEW_ITEM.items() if k != "item_id"} | {"quantity": 3}
    res = api.put("/items/INV-T01", json=update)
    assert res.status_code == 200
    assert res.json()["quantity"] == 3


def test_validation_rejects_bad_input(api):
    bad = NEW_ITEM | {"item_id": "INV-BAD", "quantity": -5}
    assert api.post("/items", json=bad).status_code == 422
    assert api.post("/items", json={"item_id": "INV-X"}).status_code == 422


def test_not_found(api):
    assert api.get("/items/NOPE").status_code == 404
    assert api.delete("/items/NOPE").status_code == 404


def test_audit_and_low_stock(api, audit_api):
    entries = audit_api.get("/audit", params={"item_id": "INV-T01"}).json()
    assert [e["action"] for e in entries] == ["UPDATE", "CREATE"]
    assert entries[0]["previous_qty"] == 12 and entries[0]["new_qty"] == 3

    low = audit_api.get("/alerts/low-stock", params={"threshold": 10}).json()
    assert [i["item_id"] for i in low] == ["INV-T01"]


def test_delete_is_audited(api, audit_api):
    assert api.delete("/items/INV-T01").status_code == 200
    assert api.get("/items/INV-T01").status_code == 404
    assert audit_api.get("/audit", params={"item_id": "INV-T01", "limit": 1}).json()[0]["action"] == "DELETE"


def test_data_survives_new_engine():
    from sqlalchemy import create_engine, text

    fresh = create_engine(os.environ["DATABASE_URL"])
    with fresh.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM stock_audit_log")).scalar()
    assert count >= 4
