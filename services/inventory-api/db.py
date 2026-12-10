import os
import time
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./local.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {"connect_timeout": 5}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class InventoryItemRow(Base):
    __tablename__ = "inventory_items"

    item_id = Column(String(64), primary_key=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    updated_at = Column(DateTime, nullable=False, default=utc_now)


class StockAuditRow(Base):
    __tablename__ = "stock_audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(String(64), nullable=False, index=True)
    action = Column(String(16), nullable=False)
    previous_qty = Column(Integer, nullable=True)
    new_qty = Column(Integer, nullable=True)
    changed_at = Column(DateTime, nullable=False, default=utc_now)


_schema_ready = False


def ensure_schema(retries: int = 1, delay: float = 3.0) -> bool:
    global _schema_ready
    if _schema_ready:
        return True
    for attempt in range(retries):
        try:
            Base.metadata.create_all(engine)
            _seed()
            _schema_ready = True
            return True
        except OperationalError:
            if attempt < retries - 1:
                time.sleep(delay)
    return False


def _seed() -> None:
    with SessionLocal() as session:
        if session.query(InventoryItemRow).count() == 0:
            now = utc_now()
            session.add(InventoryItemRow(
                item_id="INV-001",
                name="HDMI Cable 2m",
                category="Accessories",
                quantity=25,
                unit_price=75000.0,
                updated_at=now,
            ))
            session.add(StockAuditRow(item_id="INV-001", action="CREATE", previous_qty=None, new_qty=25, changed_at=now))
            session.commit()


def database_alive() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False
