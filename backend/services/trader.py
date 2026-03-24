"""
AlpacaTrader — Order execution, position management, account info
Paper trading by default. Switch ALPACA_PAPER=false for live.
"""
import os
import uuid
from typing import Optional
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import (
    MarketOrderRequest, LimitOrderRequest,
    StopLossRequest, TakeProfitRequest,
    TrailingStopOrderRequest,
)
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockLatestQuoteRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from loguru import logger
from datetime import datetime, timedelta


class AlpacaTrader:
    """Full Alpaca trading engine — paper & live."""

    def __init__(self):
        self.api_key    = os.getenv("ALPACA_API_KEY", "")
        self.secret_key = os.getenv("ALPACA_SECRET_KEY", "")
        self.paper      = os.getenv("ALPACA_PAPER", "true").lower() == "true"

        self.client = TradingClient(
            api_key=self.api_key,
            secret_key=self.secret_key,
            paper=self.paper,
        )
        self.data_client = StockHistoricalDataClient(
            api_key=self.api_key,
            secret_key=self.secret_key,
        )
        mode = "PAPER" if self.paper else "LIVE"
        logger.info(f"✅ Alpaca Trader initialised — {mode} mode")

    # ─── Account Info ─────────────────────────────────────────────
    def get_account(self) -> dict:
        acc = self.client.get_account()
        return {
            "portfolio_value":  float(acc.portfolio_value),
            "cash":             float(acc.cash),
            "buying_power":     float(acc.buying_power),
            "equity":           float(acc.equity),
            "last_equity":      float(acc.last_equity),
            "day_pnl":          float(acc.equity) - float(acc.last_equity),
            "day_pnl_pct":      (float(acc.equity) - float(acc.last_equity)) / float(acc.last_equity) * 100,
            "status":           acc.status.value,
            "pattern_day_trader": acc.pattern_day_trader,
        }

    # ─── Positions ────────────────────────────────────────────────
    def get_positions(self) -> list[dict]:
        positions = self.client.get_all_positions()
        return [
            {
                "symbol":       p.symbol,
                "qty":          float(p.qty),
                "side":         p.side.value,
                "avg_entry":    float(p.avg_entry_price),
                "current_price":float(p.current_price),
                "market_value": float(p.market_value),
                "unrealized_pl":float(p.unrealized_pl),
                "unrealized_plpc": float(p.unrealized_plpc) * 100,
                "change_today": float(p.change_today) * 100,
            }
            for p in positions
        ]

    # ─── Market Order ────────────────────────────────────────────
    def market_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        stop_loss_pct: float = 0.02,
        take_profit_pct: float = 0.04,
    ) -> dict:
        order_side = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL

        req = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
        )
        order = self.client.submit_order(req)
        logger.info(f"📈 Market order: {side.upper()} {qty} {symbol} | ID: {order.id}")
        return {"order_id": str(order.id), "status": order.status.value, "symbol": symbol, "qty": qty, "side": side}

    # ─── Limit Order ─────────────────────────────────────────────
    def limit_order(self, symbol: str, qty: float, side: str, limit_price: float) -> dict:
        order_side = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL
        req = LimitOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
            limit_price=limit_price,
        )
        order = self.client.submit_order(req)
        logger.info(f"📋 Limit order: {side.upper()} {qty} {symbol} @ ${limit_price}")
        return {"order_id": str(order.id), "status": order.status.value}

    # ─── Close Position ──────────────────────────────────────────
    def close_position(self, symbol: str) -> dict:
        try:
            self.client.close_position(symbol)
            logger.info(f"🔴 Closed position: {symbol}")
            return {"status": "closed", "symbol": symbol}
        except Exception as e:
            logger.error(f"Close position error {symbol}: {e}")
            return {"status": "error", "error": str(e)}

    # ─── Close All ───────────────────────────────────────────────
    def close_all_positions(self) -> dict:
        self.client.close_all_positions(cancel_orders=True)
        logger.warning("⚠️  ALL positions closed — circuit breaker triggered")
        return {"status": "all_closed"}

    # ─── Latest Quote ────────────────────────────────────────────
    def get_quote(self, symbol: str) -> dict:
        req = StockLatestQuoteRequest(symbol_or_symbols=[symbol])
        quote = self.data_client.get_stock_latest_quote(req)[symbol]
        return {
            "symbol":   symbol,
            "bid":      float(quote.bid_price),
            "ask":      float(quote.ask_price),
            "mid":      (float(quote.bid_price) + float(quote.ask_price)) / 2,
            "bid_size": quote.bid_size,
            "ask_size": quote.ask_size,
        }

    # ─── Historical Bars ─────────────────────────────────────────
    def get_bars(self, symbol: str, days: int = 60, timeframe: str = "1Day") -> list[dict]:
        tf_map = {
            "1Min":  TimeFrame.Minute,
            "5Min":  TimeFrame.Minute,
            "1Hour": TimeFrame.Hour,
            "1Day":  TimeFrame.Day,
        }
        req = StockBarsRequest(
            symbol_or_symbols=[symbol],
            timeframe=tf_map.get(timeframe, TimeFrame.Day),
            start=datetime.now() - timedelta(days=days),
        )
        bars = self.data_client.get_stock_bars(req)[symbol]
        return [
            {
                "timestamp": b.timestamp.isoformat(),
                "open":      float(b.open),
                "high":      float(b.high),
                "low":       float(b.low),
                "close":     float(b.close),
                "volume":    float(b.volume),
                "vwap":      float(b.vwap) if b.vwap else None,
            }
            for b in bars
        ]

    # ─── Orders ──────────────────────────────────────────────────
    def get_orders(self, status: str = "all") -> list[dict]:
        from alpaca.trading.requests import GetOrdersRequest
        from alpaca.trading.enums import QueryOrderStatus
        status_map = {
            "open":   QueryOrderStatus.OPEN,
            "closed": QueryOrderStatus.CLOSED,
            "all":    QueryOrderStatus.ALL,
        }
        req = GetOrdersRequest(status=status_map.get(status, QueryOrderStatus.ALL))
        orders = self.client.get_orders(filter=req)
        return [
            {
                "id":       str(o.id),
                "symbol":   o.symbol,
                "side":     o.side.value,
                "qty":      float(o.qty),
                "type":     o.type.value,
                "status":   o.status.value,
                "filled_price": float(o.filled_avg_price) if o.filled_avg_price else None,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            }
            for o in orders
        ]
