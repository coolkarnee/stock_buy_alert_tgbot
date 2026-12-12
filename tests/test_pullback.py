import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import pandas as pd

from scanner import pullback_engine


def _history(rows=252, close=100.0, volume=2_000_000.0):
    start = datetime.now() - timedelta(days=rows + 10)
    timestamps = pd.date_range(start=start, periods=rows, freq="D")
    return pd.DataFrame({
        "timestamp": timestamps,
        "open": close,
        "high": close + 2,
        "low": close - 2,
        "close": close,
        "volume": volume,
    })


def _quality_state(**overrides):
    state = {
        "history_days": 63,
        "momentum_gains": {"1M": 20.0, "3M": None, "6M": None, "1Y": None},
        "year_high": 120.0,
        "daily_close": 100.0,
        "prior_tr13": 49.0,
    }
    state.update(overrides)
    return state


class PullbackDailyQualityTests(unittest.TestCase):
    def test_50_sessions_and_ema9_above_ema21_are_sufficient(self):
        frame = _history(rows=50)
        with patch.object(
            pullback_engine,
            "ema",
            side_effect=[pd.Series([90.0]), pd.Series([80.0])],
        ):
            state = pullback_engine.build_daily_state("TEST", frame)

        self.assertIsNotNone(state)
        self.assertTrue(state["daily_stage2"])
        self.assertNotIn("daily_ema50", state)

    def test_each_configured_momentum_window_can_qualify(self):
        for label, _, threshold in pullback_engine.PULLBACK_MOMENTUM_RULES:
            with self.subTest(label=label):
                gains = {name: None for name, _, _ in pullback_engine.PULLBACK_MOMENTUM_RULES}
                gains[label] = threshold + 0.01
                state = _quality_state(momentum_gains=gains)
                self.assertTrue(
                    pullback_engine._passes_daily_quality(state, 110.0, 112.0, 108.0)
                )

    def test_price_floor_is_strict(self):
        state = _quality_state(year_high=20.5)
        self.assertFalse(pullback_engine._passes_daily_quality(state, 20.0, 22.0, 19.0))
        self.assertTrue(pullback_engine._passes_daily_quality(state, 20.01, 22.0, 19.0))

    def test_proximity_uses_15_percent_early_and_20_percent_after_strength_warmup(self):
        early = _quality_state(history_days=50)
        mature = _quality_state(history_days=63)
        self.assertFalse(pullback_engine._passes_daily_quality(early, 100.0, 102.0, 98.0))
        self.assertTrue(pullback_engine._passes_daily_quality(mature, 100.0, 102.0, 98.0))

    def test_atr_gate_is_strictly_above_configured_threshold(self):
        state = _quality_state(prior_tr13=0.0)
        self.assertFalse(pullback_engine._passes_daily_quality(state, 100.0, 101.0, 99.0))
        state["prior_tr13"] = 49.0
        self.assertTrue(pullback_engine._passes_daily_quality(state, 100.0, 105.0, 100.0))


class PullbackTriggerTests(unittest.TestCase):
    def test_support_retest_and_break_above_previous_candle_alerts(self):
        state = _quality_state(
            symbol="TEST",
            daily_stage2=True,
            daily_turnover_cr=25.0,
            daily_ema9=100.0,
            support_levels={"daily EMA9": 100.0},
            hourly_support_levels={},
            anchored_vwap=None,
            minute_buckets={
                pd.Timestamp("2026-01-01 09:15", tz=pullback_engine.IST): {
                    "timestamp": pd.Timestamp("2026-01-01 09:15", tz=pullback_engine.IST),
                    "open": 104.0, "high": 105.0, "low": 103.0, "close": 104.0, "volume": 100,
                },
                pd.Timestamp("2026-01-01 09:20", tz=pullback_engine.IST): {
                    "timestamp": pd.Timestamp("2026-01-01 09:20", tz=pullback_engine.IST),
                    "open": 104.0, "high": 106.0, "low": 99.5, "close": 105.5, "volume": 100,
                },
                pd.Timestamp("2026-01-01 09:25", tz=pullback_engine.IST): {
                    "timestamp": pd.Timestamp("2026-01-01 09:25", tz=pullback_engine.IST),
                    "open": 105.5, "high": 108.0, "low": 105.0, "close": 107.0, "volume": 100,
                },
            },
            bars={5: pd.DataFrame(), 15: pd.DataFrame()},
            # The prior evaluation would have recorded the 09:20 support touch.
            support_touched={5: True, 15: False},
            last_quote_volume=300.0,
            last_trade_date=datetime(2026, 1, 1).date(),
        )
        result = pullback_engine.evaluate(
            state,
            {"last_price": 107.0, "volume": 300.0, "ohlc": {"high": 108.0, "low": 99.0}},
            now=datetime(2026, 1, 1, 9, 30, tzinfo=pullback_engine.IST),
        )

        self.assertIsNotNone(result)
        self.assertEqual(result["timeframe"], 5)
        self.assertEqual(result["symbol"], "TEST")


if __name__ == "__main__":
    unittest.main()
