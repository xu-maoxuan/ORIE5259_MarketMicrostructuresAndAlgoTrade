"""Backtest engines for TWAP-vs-signal execution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import pandas as pd


_PRICE_COL_MAP = {
    "BUY": "AskPrice_1",
    "SELL": "BidPrice_1",
}


def normalize_side(side: str) -> str:
    side_u = side.upper()
    if side_u not in _PRICE_COL_MAP:
        raise ValueError("side must be 'BUY' or 'SELL'")
    return side_u


def execution_price_col(side: str) -> str:
    return _PRICE_COL_MAP[normalize_side(side)]


def _extract_exec_time(row: pd.Series):
    if "Time_dt" in row.index:
        return row["Time_dt"]
    return row.name


@dataclass
class SideBacktestResult:
    side: str
    twap_exec: pd.DataFrame
    adaptive_exec: pd.DataFrame
    improvement: pd.Series

    @property
    def twap_prices(self) -> pd.Series:
        return self.twap_exec["exec_price"]

    @property
    def adaptive_prices(self) -> pd.Series:
        return self.adaptive_exec["exec_price"]


def execute_twap(
    df: pd.DataFrame,
    side: str,
    minute_col: str = "Minute",
) -> pd.DataFrame:
    """Execute at first row of each minute (TWAP baseline)."""
    side_u = normalize_side(side)
    px_col = execution_price_col(side_u)

    records = []
    for minute, group in df.groupby(minute_col, sort=True):
        row = group.iloc[0]
        records.append(
            {
                "minute": minute,
                "exec_time": _extract_exec_time(row),
                "exec_price": float(row[px_col]),
                "row_index": row.name,
            }
        )

    return pd.DataFrame(records)


def execute_threshold_strategy(
    df: pd.DataFrame,
    side: str,
    signal_col: str,
    threshold_col: str,
    op: str = "<=",
    minute_col: str = "Minute",
    fallback: str = "last",
) -> pd.DataFrame:
    """Execute at first row where signal op threshold within each minute.

    If no row triggers in a minute:
    - fallback='last': execute on last row of the minute
    - fallback='first': execute on first row of the minute
    """
    side_u = normalize_side(side)
    px_col = execution_price_col(side_u)

    if signal_col not in df.columns:
        raise KeyError(f"signal_col '{signal_col}' not in DataFrame")
    if threshold_col not in df.columns:
        raise KeyError(f"threshold_col '{threshold_col}' not in DataFrame")
    if op not in {"<=", "<", ">=", ">"}:
        raise ValueError("op must be one of: <=, <, >=, >")
    if fallback not in {"last", "first"}:
        raise ValueError("fallback must be 'last' or 'first'")

    records = []

    for minute, group in df.groupby(minute_col, sort=True):
        if op == "<=":
            mask = group[signal_col] <= group[threshold_col]
        elif op == "<":
            mask = group[signal_col] < group[threshold_col]
        elif op == ">=":
            mask = group[signal_col] >= group[threshold_col]
        else:
            mask = group[signal_col] > group[threshold_col]

        if mask.any():
            row = group.loc[mask].iloc[0]
            trigger_hit = True
            trigger_type = "signal"
        else:
            row = group.iloc[-1] if fallback == "last" else group.iloc[0]
            trigger_hit = False
            trigger_type = f"fallback_{fallback}"

        records.append(
            {
                "minute": minute,
                "exec_time": _extract_exec_time(row),
                "exec_price": float(row[px_col]),
                "signal_value": float(row[signal_col]),
                "threshold_value": float(row[threshold_col]),
                "trigger_hit": trigger_hit,
                "trigger_type": trigger_type,
                "row_index": row.name,
            }
        )

    return pd.DataFrame(records)


def compute_improvement(
    twap_prices: pd.Series,
    adaptive_prices: pd.Series,
    side: str,
) -> pd.Series:
    """Return price improvement series.

    BUY:  TWAP - Adaptive (positive = adaptive buys cheaper)
    SELL: Adaptive - TWAP (positive = adaptive sells higher)
    """
    side_u = normalize_side(side)

    twap = twap_prices.reset_index(drop=True)
    adaptive = adaptive_prices.reset_index(drop=True)

    if len(twap) != len(adaptive):
        raise ValueError("twap_prices and adaptive_prices must have same length")

    if side_u == "BUY":
        return twap - adaptive
    return adaptive - twap


def run_side_backtest_threshold(
    df: pd.DataFrame,
    side: str,
    signal_col: str,
    threshold_col: str,
    op: str,
    minute_col: str = "Minute",
    fallback: str = "last",
) -> SideBacktestResult:
    """Run TWAP-vs-threshold strategy for one side."""
    side_u = normalize_side(side)

    twap_exec = execute_twap(df, side=side_u, minute_col=minute_col)
    adaptive_exec = execute_threshold_strategy(
        df,
        side=side_u,
        signal_col=signal_col,
        threshold_col=threshold_col,
        op=op,
        minute_col=minute_col,
        fallback=fallback,
    )

    improvement = compute_improvement(
        twap_prices=twap_exec["exec_price"],
        adaptive_prices=adaptive_exec["exec_price"],
        side=side_u,
    )

    return SideBacktestResult(
        side=side_u,
        twap_exec=twap_exec,
        adaptive_exec=adaptive_exec,
        improvement=improvement,
    )


def side_performance_table(result: SideBacktestResult) -> pd.DataFrame:
    """Return simple side-level performance table."""
    return pd.DataFrame(
        {
            "metric": [
                "n_trades",
                "twap_mean",
                "adaptive_mean",
                "improvement_mean",
                "improvement_std",
                "improvement_min",
                "improvement_max",
                "trigger_hit_ratio",
            ],
            "value": [
                len(result.twap_prices),
                result.twap_prices.mean(),
                result.adaptive_prices.mean(),
                result.improvement.mean(),
                result.improvement.std(),
                result.improvement.min(),
                result.improvement.max(),
                result.adaptive_exec["trigger_hit"].mean() if "trigger_hit" in result.adaptive_exec else None,
            ],
        }
    )


def as_dict(result: SideBacktestResult) -> Dict[str, pd.Series]:
    """Export a side result to dictionary of key objects."""
    return {
        "twap_prices": result.twap_prices,
        "adaptive_prices": result.adaptive_prices,
        "improvement": result.improvement,
    }
