"""Strategy signal endpoints."""
from fastapi import APIRouter, Request
from services.strategy import StrategyEngine

router = APIRouter()
engine = StrategyEngine()

@router.get("/signal/{symbol}")
async def get_signal(symbol: str, req: Request):
    bars = req.app.state.trader.get_bars(symbol, days=90)
    signal = engine.generate_signal(symbol, bars)
    if signal:
        return vars(signal)
    return {"symbol": symbol, "action": "hold", "confidence": 0.0, "reasoning": "Insufficient data"}

@router.get("/signals")
async def get_all_signals(req: Request):
    watchlist = ["AAPL","NVDA","MSFT","TSLA","GOOGL","SPY"]
    results   = []
    for sym in watchlist:
        try:
            bars   = req.app.state.trader.get_bars(sym, days=90)
            signal = engine.generate_signal(sym, bars)
            if signal:
                results.append(vars(signal))
        except Exception:
            pass
    return results

@router.get("/indicators/{symbol}")
async def get_indicators(symbol: str, req: Request):
    bars = req.app.state.trader.get_bars(symbol, days=90)
    if len(bars) < 60:
        return {"error": "Insufficient data"}
    ind = engine._compute_indicators(__import__("pandas").DataFrame(bars))
    return ind
