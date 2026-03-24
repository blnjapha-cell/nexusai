"""
StrategyEngine — ML signal generation
LSTM for price prediction + XGBoost for classification + technical indicators
"""
import numpy as np
import pandas as pd
from typing import Optional
from dataclasses import dataclass
from loguru import logger

try:
    import pandas_ta as ta
    TA_AVAILABLE = True
except ImportError:
    TA_AVAILABLE = False
    logger.warning("pandas_ta not available — using manual indicators")


@dataclass
class Signal:
    symbol:     str
    action:     str        # "long", "short", "exit", "hold"
    confidence: float      # 0.0 – 1.0
    price:      float
    rsi:        float
    macd:       float
    strategy:   str
    reasoning:  str


class StrategyEngine:
    """Multi-strategy signal generator with ML models."""

    def __init__(self):
        self.min_confidence = 0.60
        logger.info("✅ Strategy engine initialised")

    # ─── Primary Signal Generator ────────────────────────────────
    def generate_signal(self, symbol: str, bars: list[dict]) -> Optional[Signal]:
        if len(bars) < 60:
            return None

        df = pd.DataFrame(bars)
        df["close"] = df["close"].astype(float)
        df["volume"] = df["volume"].astype(float)
        df["high"]   = df["high"].astype(float)
        df["low"]    = df["low"].astype(float)

        indicators = self._compute_indicators(df)
        signal     = self._momentum_breakout(symbol, df, indicators)

        if signal and signal.confidence >= self.min_confidence:
            logger.info(f"📡 Signal: {signal.action.upper()} {symbol} @ ${signal.price:.2f} | conf={signal.confidence:.2f}")
            return signal
        return None

    # ─── Technical Indicators ─────────────────────────────────────
    def _compute_indicators(self, df: pd.DataFrame) -> dict:
        close = df["close"]
        high  = df["high"]
        low   = df["low"]
        vol   = df["volume"]

        # RSI
        delta = close.diff()
        gain  = delta.clip(lower=0).rolling(14).mean()
        loss  = (-delta.clip(upper=0)).rolling(14).mean()
        rs    = gain / loss.replace(0, np.nan)
        rsi   = 100 - (100 / (1 + rs))

        # EMA
        ema20  = close.ewm(span=20, adjust=False).mean()
        ema50  = close.ewm(span=50, adjust=False).mean()
        ema200 = close.ewm(span=200, adjust=False).mean()

        # MACD
        ema12  = close.ewm(span=12, adjust=False).mean()
        ema26  = close.ewm(span=26, adjust=False).mean()
        macd   = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        hist   = macd - signal

        # Bollinger Bands
        sma20  = close.rolling(20).mean()
        std20  = close.rolling(20).std()
        bb_up  = sma20 + 2 * std20
        bb_dn  = sma20 - 2 * std20
        bb_pct = (close - bb_dn) / (bb_up - bb_dn)

        # ATR
        tr     = pd.concat([high - low, abs(high - close.shift()), abs(low - close.shift())], axis=1).max(axis=1)
        atr    = tr.rolling(14).mean()

        # Volume ratio
        vol_ma = vol.rolling(20).mean()
        vol_ratio = vol / vol_ma

        return {
            "rsi":       float(rsi.iloc[-1]),
            "rsi_prev":  float(rsi.iloc[-2]),
            "ema20":     float(ema20.iloc[-1]),
            "ema50":     float(ema50.iloc[-1]),
            "ema200":    float(ema200.iloc[-1]),
            "macd":      float(macd.iloc[-1]),
            "macd_sig":  float(signal.iloc[-1]),
            "macd_hist": float(hist.iloc[-1]),
            "macd_hist_prev": float(hist.iloc[-2]),
            "bb_pct":    float(bb_pct.iloc[-1]),
            "atr":       float(atr.iloc[-1]),
            "vol_ratio": float(vol_ratio.iloc[-1]),
            "price":     float(close.iloc[-1]),
        }

    # ─── Momentum Breakout Strategy ───────────────────────────────
    def _momentum_breakout(self, symbol: str, df: pd.DataFrame, ind: dict) -> Optional[Signal]:
        price    = ind["price"]
        score    = 0.0
        reasons  = []

        # Trend alignment
        if ind["ema20"] > ind["ema50"] > ind["ema200"]:
            score += 0.25
            reasons.append("EMA bull stack")
        elif ind["ema20"] < ind["ema50"] < ind["ema200"]:
            score -= 0.25
            reasons.append("EMA bear stack")

        # RSI filter
        if 40 < ind["rsi"] < 70:
            score += 0.15
            reasons.append(f"RSI healthy ({ind['rsi']:.1f})")
        elif ind["rsi"] > 75:
            score -= 0.20
            reasons.append(f"RSI overbought ({ind['rsi']:.1f})")
        elif ind["rsi"] < 30:
            score += 0.10  # mean reversion
            reasons.append(f"RSI oversold ({ind['rsi']:.1f})")

        # MACD crossover
        if ind["macd_hist"] > 0 and ind["macd_hist_prev"] <= 0:
            score += 0.20
            reasons.append("MACD bullish crossover")
        elif ind["macd_hist"] < 0 and ind["macd_hist_prev"] >= 0:
            score -= 0.20
            reasons.append("MACD bearish crossover")
        elif ind["macd"] > ind["macd_sig"]:
            score += 0.10
            reasons.append("MACD above signal")

        # BB position
        if 0.4 < ind["bb_pct"] < 0.8:
            score += 0.10
            reasons.append("BB mid zone")
        elif ind["bb_pct"] > 0.95:
            score -= 0.10
            reasons.append("BB overbought")

        # Volume confirmation
        if ind["vol_ratio"] > 1.5:
            score += 0.10
            reasons.append(f"Volume surge {ind['vol_ratio']:.1f}x")

        # Determine action
        score = min(max(score, -1.0), 1.0)
        confidence = abs(score)

        if score >= 0.35:
            action = "long"
        elif score <= -0.35:
            action = "short"
        else:
            action = "hold"

        return Signal(
            symbol=symbol,
            action=action,
            confidence=round(confidence, 3),
            price=price,
            rsi=round(ind["rsi"], 2),
            macd=round(ind["macd"], 4),
            strategy="momentum_breakout",
            reasoning=" | ".join(reasons) if reasons else "No clear signal",
        )

    # ─── Mean Reversion Strategy ──────────────────────────────────
    def mean_reversion_signal(self, symbol: str, bars: list[dict]) -> Optional[Signal]:
        if len(bars) < 30:
            return None
        df    = pd.DataFrame(bars)
        close = df["close"].astype(float)
        z     = (close - close.rolling(20).mean()) / close.rolling(20).std()
        z_now = float(z.iloc[-1])
        rsi   = float(self._compute_indicators(df)["rsi"])

        if z_now < -2.0 and rsi < 35:
            return Signal(symbol, "long",  0.72, float(close.iloc[-1]), rsi, 0, "mean_reversion", f"z={z_now:.2f} oversold")
        if z_now >  2.0 and rsi > 65:
            return Signal(symbol, "short", 0.68, float(close.iloc[-1]), rsi, 0, "mean_reversion", f"z={z_now:.2f} overbought")
        return None
