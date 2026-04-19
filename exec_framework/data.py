"""Data utilities for execution backtests."""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd


def load_lob_data(
    csv_path: str,
    time_col: str = "Time",
    time_format: str = "%H:%M:%S.%f",
    sort_by_time: bool = True,
) -> pd.DataFrame:
    """Load limit-order-book CSV and parse event timestamp."""
    df = pd.read_csv(csv_path)

    if time_col in df.columns:
        df["Time_dt"] = pd.to_datetime(df[time_col], format=time_format, errors="coerce")
        df = df.loc[df["Time_dt"].notna()].copy()

        if sort_by_time:
            # stable sort preserves original event order for identical timestamps
            df = df.sort_values("Time_dt", kind="stable").reset_index(drop=True)

        df = df.set_index("Time_dt", drop=False)

    return df


def add_minute_bucket(
    df: pd.DataFrame,
    minute_col: str = "Minute",
    freq: str = "min",
) -> pd.DataFrame:
    """Add minute bucket column based on datetime index."""
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("DataFrame index must be DatetimeIndex. Call load_lob_data first.")

    out = df.copy()
    out[minute_col] = out.index.floor(freq)
    return out


def add_obi(
    df: pd.DataFrame,
    levels: int = 5,
    bid_size_prefix: str = "BidSize_",
    ask_size_prefix: str = "AskSize_",
    out_col: str = "OBI",
) -> pd.DataFrame:
    """Add Order Book Imbalance (OBI) feature.

    OBI = (sum_bid_sizes - sum_ask_sizes) / (sum_bid_sizes + sum_ask_sizes)
    """
    out = df.copy()

    bid_cols = [f"{bid_size_prefix}{i}" for i in range(1, levels + 1)]
    ask_cols = [f"{ask_size_prefix}{i}" for i in range(1, levels + 1)]

    missing = [c for c in bid_cols + ask_cols if c not in out.columns]
    if missing:
        raise KeyError(f"Missing OBI columns: {missing}")

    bid_sum = out[bid_cols].sum(axis=1)
    ask_sum = out[ask_cols].sum(axis=1)

    denom = (bid_sum + ask_sum).replace(0, np.nan)
    out[out_col] = ((bid_sum - ask_sum) / denom).fillna(0.0)

    return out


def add_rolling_quantile_threshold(
    df: pd.DataFrame,
    signal_col: str,
    window: int,
    quantile: float,
    out_col: Optional[str] = None,
    min_periods: Optional[int] = None,
    fillna_method: str = "global_quantile",
) -> pd.DataFrame:
    """Add rolling quantile threshold for a signal column."""
    if signal_col not in df.columns:
        raise KeyError(f"signal_col '{signal_col}' not in DataFrame")

    if out_col is None:
        out_col = f"{signal_col}_q{quantile:.2f}_w{window}"

    if min_periods is None:
        min_periods = window

    out = df.copy()
    threshold = out[signal_col].rolling(window=window, min_periods=min_periods).quantile(quantile)

    if fillna_method == "global_quantile":
        threshold = threshold.fillna(out[signal_col].quantile(quantile))
    elif fillna_method == "ffill_bfill":
        threshold = threshold.ffill().bfill()
    elif fillna_method == "none":
        pass
    else:
        raise ValueError("fillna_method must be one of: global_quantile, ffill_bfill, none")

    out[out_col] = threshold
    return out
