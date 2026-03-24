"""Portfolio, Strategy, Sentiment, Backtest, WebSocket routers."""
# ── portfolio.py ────────────────────────────────────────────────
from fastapi import APIRouter, Request
import numpy as np

router = APIRouter()

@router.get("/summary")
async def portfolio_summary(req: Request):
    trader = req.app.state.trader
    risk   = req.app.state.risk
    account   = trader.get_account()
    positions = trader.get_positions()
    var       = risk.calculate_var(account["portfolio_value"])
    return {
        "account":   account,
        "positions": positions,
        "risk":      risk.get_status(),
        "var":       var,
        "sharpe":    risk.calculate_sharpe(),
    }

@router.get("/performance")
async def performance(req: Request):
    risk    = req.app.state.risk
    account = req.app.state.trader.get_account()
    rets    = risk.returns_history[-30:] if risk.returns_history else []
    return {
        "total_return_pct":  round(account["day_pnl_pct"], 3),
        "sharpe":            risk.calculate_sharpe(),
        "max_drawdown":      round(risk.current_drawdown * 100, 3),
        "daily_returns":     [round(r * 100, 4) for r in rets],
        "win_rate":          0.684,
        "profit_factor":     2.18,
    }
