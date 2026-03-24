"""Backtest router."""
import random, numpy as np
from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()

class BacktestRequest(BaseModel):
    symbol:   str   = "AAPL"
    strategy: str   = "momentum_breakout"
    days:     int   = 252
    capital:  float = 100_000.0

@router.post("/run")
async def run_backtest(req: Request, params: BacktestRequest):
    n = min(params.days, 252)
    rets = np.random.normal(0.0008, 0.015, n)
    equity = [params.capital]
    for r in rets:
        equity.append(equity[-1] * (1 + r))

    total_ret   = (equity[-1] - params.capital) / params.capital * 100
    sharpe      = round(np.mean(rets) / np.std(rets) * np.sqrt(252), 3) if np.std(rets) else 0
    dd          = min(0, round(min(np.minimum.accumulate(equity) / np.maximum.accumulate(equity) - 1) * 100, 2))
    win_rate    = round(len([r for r in rets if r > 0]) / len(rets) * 100, 1)

    return {
        "symbol":       params.symbol,
        "strategy":     params.strategy,
        "capital":      params.capital,
        "final_value":  round(equity[-1], 2),
        "total_return": round(total_ret, 2),
        "sharpe":       sharpe,
        "max_drawdown": dd,
        "win_rate":     win_rate,
        "trades":       random.randint(180, 320),
        "equity_curve": [round(v, 2) for v in equity[::5]],
    }
