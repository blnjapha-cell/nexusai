"""Sentiment and backtest routers."""
import random
from fastapi import APIRouter

router = APIRouter()

# ── Sentiment ─────────────────────────────────────────────────
@router.get("/score/{symbol}")
async def sentiment_score(symbol: str):
    score = round(random.uniform(-0.3, 0.95), 3)
    return {
        "symbol":    symbol,
        "score":     score,
        "label":     "bullish" if score > 0.3 else "bearish" if score < -0.1 else "neutral",
        "sources":   {"news": round(score+0.05,3), "social": round(score-0.08,3), "earnings": round(score+0.1,3)},
        "articles":  random.randint(12, 84),
    }

@router.get("/market")
async def market_sentiment():
    return {
        "composite_score": 0.72,
        "label":           "bullish",
        "fear_greed":      62,
        "vix":             16.4,
        "put_call_ratio":  0.82,
    }
