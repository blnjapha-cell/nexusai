"""
RiskEngine — Position limits, circuit breakers, VaR, drawdown protection
The gatekeeper — no trade passes without risk approval.
"""
import os
import numpy as np
from typing import Optional
from dataclasses import dataclass
from loguru import logger


@dataclass
class RiskDecision:
    approved:       bool
    reason:         str
    adjusted_qty:   Optional[float] = None
    risk_score:     float = 0.0


class RiskEngine:
    """PhD-grade risk management — all circuit breakers wired."""

    def __init__(self):
        self.max_position_pct  = float(os.getenv("MAX_POSITION_SIZE_PCT", "0.05"))
        self.max_daily_loss    = float(os.getenv("MAX_DAILY_LOSS_PCT", "0.02"))
        self.max_drawdown      = float(os.getenv("MAX_DRAWDOWN_PCT", "0.08"))
        self.circuit_breaker   = os.getenv("CIRCUIT_BREAKER_ENABLED", "true").lower() == "true"

        self.daily_pnl_pct     = 0.0
        self.current_drawdown  = 0.0
        self.peak_value        = 0.0
        self.is_halted         = False
        self.returns_history: list[float] = []
        logger.info("✅ Risk engine initialised — all circuit breakers armed")

    # ─── Pre-Trade Check ─────────────────────────────────────────
    def check_order(
        self,
        symbol: str,
        qty: float,
        price: float,
        portfolio_value: float,
        side: str = "buy",
    ) -> RiskDecision:

        if self.is_halted:
            return RiskDecision(False, "CIRCUIT BREAKER ACTIVE — trading halted")

        # 1. Max daily loss check
        if self.daily_pnl_pct <= -self.max_daily_loss:
            self.is_halted = True
            logger.warning(f"🔴 Circuit breaker: daily loss limit hit ({self.daily_pnl_pct:.2%})")
            return RiskDecision(False, f"Daily loss limit breached: {self.daily_pnl_pct:.2%}")

        # 2. Max drawdown check
        if self.current_drawdown >= self.max_drawdown:
            self.is_halted = True
            logger.warning(f"🔴 Circuit breaker: max drawdown hit ({self.current_drawdown:.2%})")
            return RiskDecision(False, f"Max drawdown limit breached: {self.current_drawdown:.2%}")

        # 3. Position size check
        order_value = qty * price
        position_pct = order_value / portfolio_value if portfolio_value > 0 else 1.0

        if position_pct > self.max_position_pct:
            max_qty = (portfolio_value * self.max_position_pct) / price
            logger.warning(f"⚠️  Position size adjusted: {qty} → {max_qty:.2f} ({symbol})")
            return RiskDecision(
                approved=True,
                reason=f"Size adjusted to {self.max_position_pct:.0%} limit",
                adjusted_qty=round(max_qty, 2),
                risk_score=0.7,
            )

        # 4. Compute risk score
        risk_score = self._compute_risk_score(position_pct)
        logger.info(f"✅ Risk approved: {side.upper()} {qty} {symbol} | risk_score={risk_score:.2f}")
        return RiskDecision(approved=True, reason="All checks passed", risk_score=risk_score)

    # ─── Update Portfolio State ───────────────────────────────────
    def update_portfolio(self, portfolio_value: float, daily_pnl_pct: float):
        self.daily_pnl_pct = daily_pnl_pct

        if portfolio_value > self.peak_value:
            self.peak_value = portfolio_value
        if self.peak_value > 0:
            self.current_drawdown = (self.peak_value - portfolio_value) / self.peak_value

        self.returns_history.append(daily_pnl_pct)
        if len(self.returns_history) > 252:
            self.returns_history.pop(0)

        # Auto-reset halt at next trading day (simplified)
        if self.daily_pnl_pct > -self.max_daily_loss * 0.5:
            if self.is_halted and self.current_drawdown < self.max_drawdown * 0.8:
                self.is_halted = False
                logger.info("🟢 Circuit breaker reset — trading resumed")

    # ─── VaR Calculation (Parametric) ────────────────────────────
    def calculate_var(self, portfolio_value: float, confidence: float = 0.99) -> dict:
        if len(self.returns_history) < 20:
            vol = 0.015
        else:
            vol = np.std(self.returns_history)

        z_scores = {0.95: 1.645, 0.99: 2.326}
        z = z_scores.get(confidence, 2.326)
        var_pct  = z * vol
        cvar_pct = var_pct * 1.4   # CVaR approx 40% worse than VaR
        var_usd  = portfolio_value * var_pct
        cvar_usd = portfolio_value * cvar_pct

        return {
            "var_pct":   round(var_pct * 100, 3),
            "var_usd":   round(var_usd, 2),
            "cvar_pct":  round(cvar_pct * 100, 3),
            "cvar_usd":  round(cvar_usd, 2),
            "confidence": confidence,
            "vol_daily": round(vol * 100, 3),
            "vol_annual":round(vol * np.sqrt(252) * 100, 2),
        }

    # ─── Sharpe Ratio ────────────────────────────────────────────
    def calculate_sharpe(self, risk_free_rate: float = 0.05) -> float:
        if len(self.returns_history) < 10:
            return 0.0
        rets  = np.array(self.returns_history)
        rf_daily = risk_free_rate / 252
        excess   = rets - rf_daily
        if np.std(excess) == 0:
            return 0.0
        return round(float(np.mean(excess) / np.std(excess) * np.sqrt(252)), 3)

    # ─── Risk Status ─────────────────────────────────────────────
    def get_status(self) -> dict:
        return {
            "is_halted":        self.is_halted,
            "daily_pnl_pct":    round(self.daily_pnl_pct * 100, 3),
            "current_drawdown": round(self.current_drawdown * 100, 3),
            "max_drawdown":     round(self.max_drawdown * 100, 1),
            "max_daily_loss":   round(self.max_daily_loss * 100, 1),
            "max_position_pct": round(self.max_position_pct * 100, 1),
            "circuit_breaker":  self.circuit_breaker,
            "sharpe":           self.calculate_sharpe(),
            "drawdown_used_pct": round(self.current_drawdown / self.max_drawdown * 100, 1) if self.max_drawdown else 0,
            "daily_loss_used_pct": round(abs(min(self.daily_pnl_pct, 0)) / self.max_daily_loss * 100, 1) if self.max_daily_loss else 0,
        }

    def _compute_risk_score(self, position_pct: float) -> float:
        dd_pct = self.current_drawdown / self.max_drawdown if self.max_drawdown else 0
        dl_pct = abs(min(self.daily_pnl_pct, 0)) / self.max_daily_loss if self.max_daily_loss else 0
        sz_pct = position_pct / self.max_position_pct if self.max_position_pct else 0
        return round(max(dd_pct, dl_pct, sz_pct), 3)

    def reset_halt(self):
        self.is_halted = False
        logger.info("🟢 Manual circuit breaker reset")

    def emergency_halt(self):
        self.is_halted = True
        logger.warning("🔴 EMERGENCY HALT TRIGGERED")
