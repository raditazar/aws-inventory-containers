import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import OperationalError

from db import InventoryItemRow, SessionLocal, StockAuditRow, database_alive, ensure_schema, utc_now


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_schema(retries=int(os.getenv("DB_STARTUP_RETRIES", "10")))
    yield


app = FastAPI(
    title="Inventory Management API",
    version="2.0.0",
    description="Track B (Containers) inventory-api with Amazon RDS MySQL persistence",
    lifespan=lifespan,
)


class InventoryItemCreate(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=64, examples=["INV-002"])
    name: str = Field(..., min_length=1, max_length=255, examples=["USB-C Hub 7-in-1"])
    category: str = Field(..., min_length=1, max_length=100, examples=["Accessories"])
    quantity: int = Field(..., ge=0, examples=[15])
    unit_price: float = Field(..., ge=0, examples=[185000.0])


class InventoryItemUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=100)
    quantity: int = Field(..., ge=0)
    unit_price: float = Field(..., ge=0)


class InventoryItem(InventoryItemCreate):
    updated_at: str


def iso(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def to_schema(row: InventoryItemRow) -> InventoryItem:
    return InventoryItem(
        item_id=row.item_id,
        name=row.name,
        category=row.category,
        quantity=row.quantity,
        unit_price=row.unit_price,
        updated_at=iso(row.updated_at),
    )


def get_session():
    if not ensure_schema():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable.")
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@app.exception_handler(OperationalError)
def db_error_handler(request: Request, exc: OperationalError):
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": "Database unavailable."})


def not_found(item_id: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Item '{item_id}' not found.")


@app.get("/health", tags=["System"])
def health_check():
    db_ok = database_alive() and ensure_schema()
    body = {
        "status": "ok" if db_ok else "degraded",
        "service": "inventory-api",
        "database": "connected" if db_ok else "unreachable",
        "timestamp": iso(utc_now()),
    }
    if db_ok:
        with SessionLocal() as session:
            body["items_count"] = session.query(InventoryItemRow).count()
    return JSONResponse(status_code=200 if db_ok else 503, content=body)


@app.get("/items", response_model=List[InventoryItem], tags=["Inventory"])
def list_items(session=Depends(get_session)):
    rows = session.query(InventoryItemRow).order_by(InventoryItemRow.item_id).all()
    return [to_schema(r) for r in rows]


@app.post("/items", response_model=InventoryItem, status_code=status.HTTP_201_CREATED, tags=["Inventory"])
def create_item(payload: InventoryItemCreate, session=Depends(get_session)):
    if session.get(InventoryItemRow, payload.item_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Item '{payload.item_id}' already exists.")
    now = utc_now()
    row = InventoryItemRow(**payload.model_dump(), updated_at=now)
    session.add(row)
    session.add(StockAuditRow(item_id=row.item_id, action="CREATE", previous_qty=None, new_qty=row.quantity, changed_at=now))
    session.commit()
    return to_schema(row)


@app.get("/items/{item_id}", response_model=InventoryItem, tags=["Inventory"])
def get_item(item_id: str, session=Depends(get_session)):
    row = session.get(InventoryItemRow, item_id)
    if not row:
        raise not_found(item_id)
    return to_schema(row)


@app.put("/items/{item_id}", response_model=InventoryItem, tags=["Inventory"])
def update_item(item_id: str, payload: InventoryItemUpdate, session=Depends(get_session)):
    row = session.get(InventoryItemRow, item_id)
    if not row:
        raise not_found(item_id)
    previous_qty = row.quantity
    now = utc_now()
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.updated_at = now
    session.add(StockAuditRow(item_id=item_id, action="UPDATE", previous_qty=previous_qty, new_qty=row.quantity, changed_at=now))
    session.commit()
    return to_schema(row)


@app.delete("/items/{item_id}", tags=["Inventory"])
def delete_item(item_id: str, session=Depends(get_session)):
    row = session.get(InventoryItemRow, item_id)
    if not row:
        raise not_found(item_id)
    session.add(StockAuditRow(item_id=item_id, action="DELETE", previous_qty=row.quantity, new_qty=None, changed_at=utc_now()))
    session.delete(row)
    session.commit()
    return {"message": f"Item '{item_id}' deleted successfully."}
