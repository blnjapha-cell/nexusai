"""Trading REST API endpoints."""
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class OrderRequest(BaseModel):
    symbol:           str
    qty:              float
    side:             str           # "buy" | "sell"
    order_type:       str = "market"
    limit_price:      Optional[float] = None
    stop_loss_pct:    float = 0.02
    take_profit_pct:  float = 0.04


@router.post("/order")
async def place_order(req: Request, order: OrderRequest):
    trader = req.app.state.trader
    risk   = req.app.state.risk

    account = trader.get_account()
    portfolio_value = account["portfolio_value"]

    # Risk check
    price = order.limit_price or trader.get_quote(order.symbol)["mid"]
    decision = risk.check_order(order.symbol, order.qty, price, portfolio_value, order.side)

    if not decision.approved:
        raise HTTPException(status_code=403, detail=f"Risk rejected: {decision.reason}")

    qty = decision.adjusted_qty or order.qty

    if order.order_type == "market":
        result = trader.market_order(order.symbol, qty, order.side, order.stop_loss_pct, order.take_profit_pct)
    else:
        result = trader.limit_order(order.symbol, qty, order.side, order.limit_price)

    return {**result, "risk_score": decision.risk_score, "reason": decision.reason}


@router.get("/account")
async def get_account(req: Request):
    return req.app.state.trader.get_account()


@router.get("/positions")
async def get_positions(req: Request):
    return req.app.state.trader.get_positions()


@router.get("/orders")
async def get_orders(req: Request, status: str = "all"):
    return req.app.state.trader.get_orders(status)


@router.delete("/positions/{symbol}")
async def close_position(symbol: str, req: Request):
    return req.app.state.trader.close_position(symbol)


@router.delete("/positions")
async def close_all(req: Request):
    req.app.state.risk.emergency_halt()
    return req.app.state.trader.close_all_positions()


@router.get("/quote/{symbol}")
async def get_quote(symbol: str, req: Request):
    return req.app.state.trader.get_quote(symbol)


@router.get("/bars/{symbol}")
async def get_bars(symbol: str, req: Request, days: int = 60):
    return req.app.state.trader.get_bars(symbol, days)
