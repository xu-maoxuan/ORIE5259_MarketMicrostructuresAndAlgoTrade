"""Metrics and summary tables for execution backtests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import pandas as pd

from .backtest import SideBacktestResult


@dataclass
class FullBacktestResult:
    buy: SideBacktestResult
    sell: SideBacktestResult
    twap_spread: pd.Series
    adaptive_spread: pd.Series
    spread_improvement: pd.Series
    summary_table: pd.DataFrame


def build_full_backtest_result(
    buy_result: SideBacktestResult,
    sell_result: SideBacktestResult,
) -> FullBacktestResult:
    """Build cross-side summary (BUY, SELL, and BUY-SELL spread).

    Improvement direction is unified as "higher is better":
    - BUY: TWAP - Adaptive (buy cheaper is better)
    - SELL: Adaptive - TWAP (sell higher is better)
    - SPREAD: TWAP spread - Adaptive spread (narrower spread is better)
    """
    twap_buy = buy_result.twap_prices.reset_index(drop=True)
    adaptive_buy = buy_result.adaptive_prices.reset_index(drop=True)

    twap_sell = sell_result.twap_prices.reset_index(drop=True)
    adaptive_sell = sell_result.adaptive_prices.reset_index(drop=True)

    if len(twap_buy) != len(twap_sell):
        raise ValueError("BUY and SELL results must have same number of trades/minutes")

    twap_spread = twap_buy - twap_sell
    adaptive_spread = adaptive_buy - adaptive_sell
    spread_improvement = twap_spread - adaptive_spread

    summary_table = pd.DataFrame(
        {
            "Metric": [
                "Average Buy Price",
                "Average Sell Price",
                "Average BUY-SELL Spread",
            ],
            "TWAP": [
                twap_buy.mean(),
                twap_sell.mean(),
                twap_spread.mean(),
            ],
            "Adaptive": [
                adaptive_buy.mean(),
                adaptive_sell.mean(),
                adaptive_spread.mean(),
            ],
        }
    )
    summary_table["Improvement"] = [
        twap_buy.mean() - adaptive_buy.mean(),
        adaptive_sell.mean() - twap_sell.mean(),
        twap_spread.mean() - adaptive_spread.mean(),
    ]

    return FullBacktestResult(
        buy=buy_result,
        sell=sell_result,
        twap_spread=twap_spread,
        adaptive_spread=adaptive_spread,
        spread_improvement=spread_improvement,
        summary_table=summary_table,
    )


def describe_series(series: pd.Series) -> pd.Series:
    """Wrapper for describe() to keep API explicit."""
    return series.describe()


def describe_full_backtest(result: FullBacktestResult) -> Dict[str, pd.Series]:
    """Return describe() stats for buy/sell/spread improvements."""
    return {
        "buy_improvement": result.buy.improvement.describe(),
        "sell_improvement": result.sell.improvement.describe(),
        "spread_improvement": result.spread_improvement.describe(),
    }
