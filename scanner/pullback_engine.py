"""Daily Stage 2 pullback setup and WebSocket candle trigger logic."""

from datetime import datetime, time as dtime
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd

from config import settings
from scanner.indicators import ema
from scanner.upstox import BASE, _request_json

IST = ZoneInfo("Asia/Kolkata")
PULLBACK_TIMEFRAMES = (5, 15)
SUPPORT_TOLERANCE_PCT = 0.35
MAX_STOP_DISTANCE_PCT = 2.0
PULLBACK_RISK_PCT = 0.3
PULLBACK_MOMENTUM_RULES = (
    ("1M", 21, 19.0),
    ("3M", 63, 29.0),
    ("6M", 126, 49.0),
    ("1Y", 252, 99.0),
)


def _completed(frame):
    if frame.empty:
        return frame
    current = frame.copy()
    current["timestamp"] = pd.to_datetime(current["timestamp"], utc=True).dt.tz_convert(IST)
    return current[current["timestamp"].dt.date < datetime.now(IST).date()].sort_values("timestamp")


def build_daily_state(symbol, frame):
    """Return the daily filter state, or None when it is not ready."""
    history = _completed(frame).dropna(subset=["close", "volume"])
    if len(history) < 50:
        return None
    ema9 = float(ema(history["close"], 9).iloc[-1])
    ema21 = float(ema(history["close"], 21).iloc[-1])
    turnover_cr = float((history["close"].iloc[-20:] * history["volume"].iloc[-20:] / 1e7).mean())
    previous_close = history["close"].shift(1)
    true_ranges = pd.concat([
        history["high"] - history["low"],
        (history["high"] - previous_close).abs(),
        (history["low"] - previous_close).abs(),
    ], axis=1).max(axis=1)
    momentum_gains = {
        label: ((float(history["close"].iloc[-1]) / float(history["close"].iloc[-period])) - 1) * 100
        if len(history) >= period else None
        for label, period, _ in PULLBACK_MOMENTUM_RULES
    }
    return {
        "symbol": symbol,
        "history_days": len(history),
        "daily_ema9": ema9,
        "daily_ema21": ema21,
        "daily_close": float(history["close"].iloc[-1]),
        "daily_turnover_cr": turnover_cr,
        "daily_stage2": ema9 > ema21,
        "momentum_gains": momentum_gains,
        "year_high": float(history["high"].iloc[-252:].max()),
        "prior_tr13": float(true_ranges.iloc[-13:].sum()),
        "support_levels": {"daily EMA9": ema9, "daily EMA21": ema21},
        "hourly_support_levels": {},
        "anchored_vwap": None,
        "minute_buckets": {},
        "bars": {timeframe: pd.DataFrame() for timeframe in PULLBACK_TIMEFRAMES},
        "support_touched": {timeframe: False for timeframe in PULLBACK_TIMEFRAMES},
        "last_quote_volume": 0.0,
        "last_trade_date": None,
    }


def hourly_candles(instrument_key, days=90):
    end = datetime.now(IST).date()
    start = end - pd.Timedelta(days=days).to_pytimedelta()
    key = quote(instrument_key, safe="")
    payload = _request_json(f"{BASE}/v3/historical-candle/{key}/hours/1/{end}/{start}")
    candles = payload.get("data", {}).get("candles", [])
    frame = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume", "oi"])
    if frame.empty:
        return frame
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True).dt.tz_convert(IST)
    for column in ("open", "high", "low", "close", "volume"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.dropna(subset=["high", "low", "close", "volume"]).sort_values("timestamp")


def apply_hourly_context(state, frame):
    """Add hourly EMA support and AVWAP anchored at the latest swing high."""
    if frame.empty or len(frame) < 25:
        return state
    hourly = frame.reset_index(drop=True)
    state["hourly_support_levels"] = {
        "hourly EMA9": float(ema(hourly["close"], 9).iloc[-1]),
        "hourly EMA21": float(ema(hourly["close"], 21).iloc[-1]),
    }
    highs = hourly["high"]
    swing_indices = [
        index for index in range(2, len(hourly) - 2)
        if highs.iloc[index] >= highs.iloc[index - 2:index + 3].max()
    ]
    anchor = swing_indices[-1] if swing_indices else max(0, len(hourly) - 20)
    typical = (hourly["high"] + hourly["low"] + hourly["close"]) / 3
    volume = hourly["volume"].iloc[anchor:].sum()
    if volume > 0:
        state["anchored_vwap"] = float((typical.iloc[anchor:] * hourly["volume"].iloc[anchor:]).sum() / volume)
    return state


def _support_levels(state):
    levels = dict(state["support_levels"])
    levels.update(state.get("hourly_support_levels", {}))
    if state.get("anchored_vwap"):
        levels["anchored VWAP"] = state["anchored_vwap"]
    return {name: value for name, value in levels.items() if value and value > 0}


def _touches_support(low, high, levels):
    return [
        name for name, level in levels.items()
        if low <= level * (1 + SUPPORT_TOLERANCE_PCT / 100)
        and high >= level * (1 - SUPPORT_TOLERANCE_PCT / 100)
    ]


def _bucket_quote(state, quote, now):
    if now.date() != state.get("last_trade_date"):
        state["minute_buckets"] = {}
        state["bars"] = {timeframe: pd.DataFrame() for timeframe in PULLBACK_TIMEFRAMES}
        state["support_touched"] = {timeframe: False for timeframe in PULLBACK_TIMEFRAMES}
        state["last_quote_volume"] = 0.0
        state["last_trade_date"] = now.date()
    minute = now.replace(second=0, microsecond=0)
    price = float(quote.get("last_price") or 0)
    if price <= 0:
        return
    cumulative_volume = max(float(quote.get("volume") or 0), state["last_quote_volume"])
    delta_volume = max(0.0, cumulative_volume - state["last_quote_volume"])
    state["last_quote_volume"] = cumulative_volume
    bucket = state["minute_buckets"].setdefault(minute, {
        "timestamp": minute, "open": price, "high": price, "low": price,
        "close": price, "volume": 0.0,
    })
    bucket["high"] = max(bucket["high"], price)
    bucket["low"] = min(bucket["low"], price)
    bucket["close"] = price
    bucket["volume"] += delta_volume


def _resample(state, timeframe):
    rows = list(state["minute_buckets"].values())
    if not rows:
        return pd.DataFrame()
    frame = pd.DataFrame(rows).sort_values("timestamp").set_index("timestamp")
    frame = frame.between_time("09:15", "15:29")
    return frame.resample(
        f"{timeframe}min", origin="start_day", offset="15min", label="left", closed="left"
    ).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna().reset_index()


def _passes_daily_quality(state, price, day_high, day_low):
    """Apply the pullback's price, momentum, strength, high, and ATR gates."""
    if price <= settings.MIN_PRICE:
        return False

    momentum_condition = any(
        state["momentum_gains"].get(label) is not None
        and state["momentum_gains"][label] > threshold
        for label, _, threshold in PULLBACK_MOMENTUM_RULES
    )
    if not momentum_condition:
        return False

    # Match breakout strength and proximity-to-52-week-high semantics.
    strength_ready = state["history_days"] >= settings.MOMENTUM_STRENGTH_START_SESSIONS
    from_high = (state["year_high"] - price) / state["year_high"] * 100
    max_from_high = (
        settings.MAX_FROM_52W_HIGH
        if strength_ready else settings.EARLY_HISTORY_MAX_FROM_52W_HIGH
    )
    if from_high > max_from_high:
        return False

    today_tr = max(
        day_high - day_low,
        abs(day_high - state["daily_close"]),
        abs(day_low - state["daily_close"]),
    )
    atr_pct = (state["prior_tr13"] + today_tr) / 14 / price * 100
    return atr_pct > settings.MIN_ATR_PCT


def evaluate(state, quote, now=None):
    """Return a confirmed pullback trigger, if one has appeared."""
    now = now or datetime.now(IST)
    if not state.get("daily_stage2") or state["daily_turnover_cr"] <= settings.MIN_TURNOVER_CR:
        return None
    if not (dtime(9, 15) <= now.time() < dtime(15, 20)):
        return None
    _bucket_quote(state, quote, now)
    day_low = float((quote.get("ohlc") or {}).get("low") or 0)
    day_high = float((quote.get("ohlc") or {}).get("high") or 0)
    price = float(quote.get("last_price") or 0)
    if day_low <= 0 or day_high <= 0 or price <= 0:
        return None
    if not _passes_daily_quality(state, price, day_high, day_low):
        return None
    levels = _support_levels(state)
    for timeframe in PULLBACK_TIMEFRAMES:
        bars = _resample(state, timeframe)
        state["bars"][timeframe] = bars
        if len(bars) < 3:
            continue
        touched = _touches_support(float(bars.iloc[-2].low), float(bars.iloc[-2].high), levels)
        if touched:
            state["support_touched"][timeframe] = True
        trigger = bars.iloc[-2]
        reference = bars.iloc[-3]
        if not state["support_touched"][timeframe] or float(trigger.close) <= float(reference.high):
            continue
        stop = min(day_low, float(trigger.low))
        stop_distance_pct = (price - stop) / price * 100
        if stop >= price or not 0 < stop_distance_pct <= MAX_STOP_DISTANCE_PCT:
            continue
        equity = float(getattr(settings, "PORTFOLIO_EQUITY", 0.0) or 0.0)
        risk_amount = equity * PULLBACK_RISK_PCT / 100
        quantity = int(risk_amount / (price - stop)) if risk_amount > 0 else None
        return {
            "symbol": state["symbol"], "price": price, "timeframe": timeframe,
            "trigger_high": float(trigger.high), "trigger_low": float(trigger.low),
            "stop": stop, "stop_distance_pct": stop_distance_pct,
            "risk_pct": PULLBACK_RISK_PCT, "risk_amount": risk_amount,
            "quantity": quantity, "support_names": touched,
            "daily_ema9": state["daily_ema9"],
            "candle_time": trigger["timestamp"].isoformat(),
        }
    return None
