import os
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./local.db")
DEFAULT_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "10"))

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {"connect_timeout": 5}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280, connect_args=connect_args)

app = FastAPI(
    title="Stock Audit Service",
    version="1.0.0",
    description="Read-only audit trail and low-stock alerts for the inventory system",
)


class AuditEntry(BaseModel):
    id: int
    item_id: str
    action: str
    previous_qty: Optional[int]
    new_qty: Optional[int]
    changed_at: str


class LowStockItem(BaseModel):
    item_id: str
    name: str
    category: str
    quantity: int
    threshold: int


def iso(value) -> str:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


@app.exception_handler(OperationalError)
@app.exception_handler(ProgrammingError)
def db_error_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": "Database unavailable."})


@app.get("/health", tags=["System"])
def health_check():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except OperationalError:
        db_ok = False
    body = {
        "status": "ok" if db_ok else "degraded",
        "service": "stock-audit-service",
        "database": "connected" if db_ok else "unreachable",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return JSONResponse(status_code=200 if db_ok else 503, content=body)


@app.get("/audit", response_model=List[AuditEntry], tags=["Audit"])
def list_audit(item_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    sql = "SELECT id, item_id, action, previous_qty, new_qty, changed_at FROM stock_audit_log"
    params = {"limit": limit}
    if item_id:
        sql += " WHERE item_id = :item_id"
        params["item_id"] = item_id
    sql += " ORDER BY id DESC LIMIT :limit"
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [AuditEntry(**{**r, "changed_at": iso(r["changed_at"])}) for r in rows]


@app.get("/alerts/low-stock", response_model=List[LowStockItem], tags=["Alerts"])
def low_stock(threshold: int = Query(DEFAULT_THRESHOLD, ge=0)):
    sql = text(
        "SELECT item_id, name, category, quantity FROM inventory_items "
        "WHERE quantity < :threshold ORDER BY quantity ASC"
    )
    with engine.connect() as conn:
        rows = conn.execute(sql, {"threshold": threshold}).mappings().all()
    return [LowStockItem(**r, threshold=threshold) for r in rows]
