"""WebSocket router — real-time price and log streaming."""
import asyncio, json, random
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger
from datetime import datetime

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        for ws in list(self.active):
            try:
                await ws.send_json(data)
            except Exception:
                self.active.remove(ws)

manager = ConnectionManager()

@router.websocket("/prices")
async def prices_ws(ws: WebSocket):
    await manager.connect(ws)
    logger.info(f"WebSocket client connected ({len(manager.active)} total)")
    prices = {
        "AAPL":213.47,"NVDA":875.60,"MSFT":419.10,"TSLA":178.32,
        "GOOGL":172.45,"SPY":524.18,"BTC":85420,"ETH":3248,
    }
    try:
        while True:
            for sym, px in prices.items():
                noise = random.gauss(0, px * 0.0007)
                prices[sym] = round(max(px + noise, 0.01), 2)
            await ws.send_json({
                "type":      "prices",
                "data":      prices,
                "timestamp": datetime.utcnow().isoformat(),
            })
            await asyncio.sleep(1.5)
    except WebSocketDisconnect:
        manager.disconnect(ws)
        logger.info("WebSocket client disconnected")

@router.websocket("/logs")
async def logs_ws(ws: WebSocket):
    await ws.accept()
    log_msgs = [
        ("info",    "RSI(14) signal computed — neutral-bullish"),
        ("success", "MACD crossover detected on AAPL 1h"),
        ("info",    "Sentiment refresh: composite +0.72"),
        ("warning", "TSLA approaching stop-loss threshold"),
        ("success", "Risk check passed — order approved"),
        ("info",    "RL policy updated — episode reward +2.41"),
        ("success", "All circuit breakers nominal"),
        ("info",    "Model retrain scheduled in 4h"),
    ]
    try:
        while True:
            level, msg = random.choice(log_msgs)
            await ws.send_json({
                "type":      "log",
                "level":     level,
                "message":   msg,
                "timestamp": datetime.utcnow().strftime("%H:%M:%S"),
            })
            await asyncio.sleep(random.uniform(3, 7))
    except WebSocketDisconnect:
        pass
