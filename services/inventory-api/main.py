from datetime import datetime, timezone
from typing import Dict

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(
    title="Inventory Management API",
    version="1.0.0",
    description="Track B (Containers) Starter Service — Week 12 AWS Cloud Computing",
)


class InventoryItemCreate(BaseModel):
    item_id: str = Field(..., min_length=1, examples=["INV-002"])
    name: str = Field(..., min_length=1, examples=["USB-C Hub 7-in-1"])
    category: str = Field(..., min_length=1, examples=["Accessories"])
    quantity: int = Field(..., ge=0, examples=[15])
    unit_price: float = Field(..., ge=0, examples=[185000.0])


class InventoryItemUpdate(BaseModel):
    name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=0)
    unit_price: float = Field(..., ge=0)


class InventoryItem(InventoryItemCreate):
    updated_at: str


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

inventory_db: Dict[str, InventoryItem] = {
    "INV-001": InventoryItem(
        item_id="INV-001",
        name="HDMI Cable 2m",
        category="Accessories",
        quantity=25,
        unit_price=75000.0,
        updated_at=utc_now_iso(),
    )
}


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "service": "inventory-api",
        "items_count": len(inventory_db),
        "timestamp": utc_now_iso(),
    }


@app.post("/items", response_model=InventoryItem, status_code=status.HTTP_201_CREATED, tags=["Inventory"])
def create_item(payload: InventoryItemCreate):
    if payload.item_id in inventory_db:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Item '{payload.item_id}' already exists.",
        )
    item = InventoryItem(**payload.model_dump(), updated_at=utc_now_iso())
    inventory_db[payload.item_id] = item
    return item


@app.get("/items/{item_id}", response_model=InventoryItem, tags=["Inventory"])
def get_item(item_id: str):
    item = inventory_db.get(item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item '{item_id}' not found.",
        )
    return item


@app.put("/items/{item_id}", response_model=InventoryItem, tags=["Inventory"])
def update_item(item_id: str, payload: InventoryItemUpdate):
    if item_id not in inventory_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item '{item_id}' not found.",
        )
    updated = InventoryItem(
        item_id=item_id,
        **payload.model_dump(),
        updated_at=utc_now_iso(),
    )
    inventory_db[item_id] = updated
    return updated


@app.delete("/items/{item_id}", tags=["Inventory"])
def delete_item(item_id: str):
    if item_id not in inventory_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item '{item_id}' not found.",
        )
    del inventory_db[item_id]
    return {"message": f"Item '{item_id}' deleted successfully."}