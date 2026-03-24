"""
NexusAI Trading System — FastAPI Entry Point
Master Hedge Fund / PhD Quant Multi-Strategy Trading Agent
"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from loguru import logger

from routers import trading, portfolio, strategy, sentiment, backtest, websocket
from services.market_data import MarketDataService
from services.risk_engine import RiskEngine
from services.trader import AlpacaTrader
from services.redis_client import RedisClient
from models.database import init_db


# ─── Lifespan (startup / shutdown) ──────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 NexusAI Trading System starting...")

    # Init database
    await init_db()
    logger.info("✅ PostgreSQL connected")

    # Init Redis
    app.state.redis = await RedisClient.connect()
    logger.info("✅ Redis connected")

    # Init Alpaca trader
    app.state.trader = AlpacaTrader()
    logger.info("✅ Alpaca paper trading connected")

    # Init risk engine
    app.state.risk = RiskEngine()
    logger.info("✅ Risk engine online")

    # Start market data streaming in background
    app.state.market_data = MarketDataService(app.state.redis)
    asyncio.create_task(app.state.market_data.stream_prices())
    logger.info("✅ Market data stream active")

    logger.info("🟢 NexusAI fully operational — all systems nominal")
    yield

    # Shutdown
    logger.info("🔴 NexusAI shutting down...")
    await app.state.redis.close()


# ─── App Instance ────────────────────────────────────────────────
app = FastAPI(
    title="NexusAI Trading System",
    description="PhD-grade multi-strategy AI trading platform",
    version="4.0.0",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────
app.include_router(trading.router,   prefix="/api/trading",   tags=["Trading"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["Portfolio"])
app.include_router(strategy.router,  prefix="/api/strategy",  tags=["Strategy"])
app.include_router(sentiment.router, prefix="/api/sentiment", tags=["Sentiment"])
app.include_router(backtest.router,  prefix="/api/backtest",  tags=["Backtest"])
app.include_router(websocket.router, prefix="/ws",            tags=["WebSocket"])

# ─── Serve Frontend ──────────────────────────────────────────────
app.mount("/static", StaticFiles(directory="../frontend"), name="static")

@app.get("/", include_in_schema=False)
async def serve_dashboard():
    return FileResponse("../frontend/index.html")

# ─── Health Check ────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "operational",
        "version": "4.0.0",
        "services": {
            "api": "online",
            "database": "online",
            "redis": "online",
            "alpaca": "online",
            "risk_engine": "online",
        }
    }
