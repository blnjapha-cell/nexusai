"""
Database models and async session management
"""
import os
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, Text, Enum
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from loguru import logger
import enum


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://nexusai:nexusai_secret@localhost:5432/nexusai"
)

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# ─── Enums ───────────────────────────────────────────────────────
class OrderSide(str, enum.Enum):
    buy  = "buy"
    sell = "sell"

class OrderStatus(str, enum.Enum):
    pending  = "pending"
    filled   = "filled"
    cancelled= "cancelled"
    rejected = "rejected"

class SignalType(str, enum.Enum):
    long   = "long"
    short  = "short"
    exit   = "exit"
    hold   = "hold"


# ─── Trade Model ─────────────────────────────────────────────────
class Trade(Base):
    __tablename__ = "trades"

    id            = Column(String, primary_key=True)
    symbol        = Column(String(20), nullable=False, index=True)
    side          = Column(Enum(OrderSide), nullable=False)
    quantity      = Column(Float, nullable=False)
    entry_price   = Column(Float, nullable=False)
    exit_price    = Column(Float, nullable=True)
    pnl           = Column(Float, nullable=True)
    pnl_pct       = Column(Float, nullable=True)
    strategy      = Column(String(50), nullable=True)
    status        = Column(Enum(OrderStatus), default=OrderStatus.pending)
    alpaca_id     = Column(String, nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)
    closed_at     = Column(DateTime, nullable=True)


# ─── Signal Model ────────────────────────────────────────────────
class Signal(Base):
    __tablename__ = "signals"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    symbol        = Column(String(20), nullable=False, index=True)
    signal_type   = Column(Enum(SignalType), nullable=False)
    confidence    = Column(Float, nullable=False)
    strategy      = Column(String(50), nullable=False)
    price         = Column(Float, nullable=False)
    rsi           = Column(Float, nullable=True)
    macd          = Column(Float, nullable=True)
    sentiment     = Column(Float, nullable=True)
    rl_action     = Column(Integer, nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)


# ─── Portfolio Snapshot ──────────────────────────────────────────
class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    total_value   = Column(Float, nullable=False)
    cash          = Column(Float, nullable=False)
    positions_json= Column(Text, nullable=True)   # JSON string
    daily_pnl     = Column(Float, nullable=True)
    total_pnl     = Column(Float, nullable=True)
    drawdown      = Column(Float, nullable=True)
    sharpe        = Column(Float, nullable=True)
    recorded_at   = Column(DateTime, default=datetime.utcnow, index=True)


# ─── System Log ──────────────────────────────────────────────────
class SystemLog(Base):
    __tablename__ = "system_logs"

    id            = Column(Integer, primary_key=True, autoincrement=True)
    level         = Column(String(10), nullable=False)
    module        = Column(String(50), nullable=False)
    message       = Column(Text, nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow, index=True)


# ─── Session Dependency ──────────────────────────────────────────
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# ─── Init DB ─────────────────────────────────────────────────────
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database tables created / verified")
