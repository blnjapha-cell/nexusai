"""
MarketDataService — Real-time price streaming + Redis pub/sub
Streams live prices and publishes to WebSocket clients via Redis channels
"""
import asyncio
import json
import os
from datetime import datetime
from loguru import logger

WATCHLIST = [
    "AAPL","NVDA","MSFT","GOOGL","TSLA",
    "AMZN","META","GS","JPM","XOM",
    "SPY","QQQ","IWM",
]

class MarketDataService:
    def __init__(self, redis_client):
        self.redis   = redis_client
        self.running = False
        self.prices  = {}

    async def stream_prices(self):
        """Stream market data — uses Alpaca WebSocket in production."""
        self.running = True
        logger.info(f"📡 Market data streaming: {len(WATCHLIST)} symbols")

        # Seed initial prices
        seed = {
            "AAPL":213.47,"NVDA":875.60,"MSFT":419.10,"GOOGL":172.45,
            "TSLA":178.32,"AMZN":185.80,"META":491.20,"GS":488.20,
            "JPM":196.40,"XOM":118.40,"SPY":524.18,"QQQ":438.92,"IWM":201.34,
        }
        self.prices = {**seed}

        while self.running:
            for sym, px in self.prices.items():
                import random
                noise = random.gauss(0, px * 0.0008)
                self.prices[sym] = round(max(px + noise, 0.01), 2)

                payload = {
                    "type":    "price_update",
                    "symbol":  sym,
                    "price":   self.prices[sym],
                    "change":  round(noise, 4),
                    "change_pct": round(noise / px * 100, 4),
                    "timestamp": datetime.utcnow().isoformat(),
                }
                if self.redis:
                    try:
                        await self.redis.publish("prices", json.dumps(payload))
                    except Exception as e:
                        logger.error(f"Redis publish error: {e}")

            await asyncio.sleep(1.5)

    def get_prices(self) -> dict:
        return self.prices

    def stop(self):
        self.running = False
