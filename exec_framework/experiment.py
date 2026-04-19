"""Factor-first multi-asset execution backtest workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Mapping, Optional

import pandas as pd

from .backtest import SideBacktestResult, run_side_backtest_threshold
from .metrics import FullBacktestResult, build_full_backtest_result


@dataclass(frozen=True)
class FactorSpec:
    """Strategy specification using precomputed factor columns."""

    name: str
    buy_signal_col: str
    buy_threshold_col: str
    buy_op: str = "<="
    sell_signal_col: Optional[str] = None
    sell_threshold_col: Optional[str] = None
    sell_op: str = ">="
    fallback: str = "last"

    def resolved_sell_signal_col(self) -> str:
        return self.sell_signal_col if self.sell_signal_col is not None else self.buy_signal_col

    def resolved_sell_threshold_col(self) -> str:
        if self.sell_threshold_col is None:
            raise ValueError("sell_threshold_col must be provided")
        return self.sell_threshold_col


@dataclass
class AssetBacktestResult:
    """Backtest result bundle for one asset."""

    asset: str
    buy: SideBacktestResult
    sell: SideBacktestResult
    full: FullBacktestResult


@dataclass
class MultiAssetBacktestResult:
    """Backtest result bundle for multiple assets."""

    factor_name: str
    spec: FactorSpec
    by_asset: Dict[str, AssetBacktestResult]
    per_asset_table: pd.DataFrame
    overall_trigger_table: pd.DataFrame
    overall_table: pd.DataFrame
    overall_describe: pd.DataFrame
    overall_buy_improvement: pd.Series
    overall_sell_improvement: pd.Series
    overall_spread_improvement: pd.Series


def _ensure_minute_col(df: pd.DataFrame, minute_col: str, asset: str) -> None:
    if minute_col in df.columns:
        return

    if isinstance(df.index, pd.DatetimeIndex):
        return

    raise ValueError(
        f"Asset '{asset}' is missing minute column '{minute_col}' and index is not DatetimeIndex. "
        "Please precompute minute buckets first."
    )


def _with_minute_col(df: pd.DataFrame, minute_col: str) -> pd.DataFrame:
    if minute_col in df.columns:
        return df

    out = df.copy()
    out[minute_col] = out.index.floor("min")
    return out


def _validate_required_columns(df: pd.DataFrame, cols: Mapping[str, str], asset: str) -> None:
    missing = [col for col in cols.values() if col not in df.columns]
    if missing:
        raise KeyError(f"Asset '{asset}' missing required factor columns: {missing}")


def _asset_row(asset_result: AssetBacktestResult) -> Dict[str, float]:
    buy = asset_result.buy
    sell = asset_result.sell
    full = asset_result.full
    n = int(len(buy.twap_prices))
    buy_hit = int(buy.adaptive_exec["trigger_hit"].sum())
    sell_hit = int(sell.adaptive_exec["trigger_hit"].sum())
    buy_fallback = n - buy_hit
    sell_fallback = n - sell_hit

    return {
        "Asset": asset_result.asset,
        "NTrades": n,
        "Buy_TWAP": float(buy.twap_prices.mean()),
        "Buy_Adaptive": float(buy.adaptive_prices.mean()),
        "Buy_ImproveMean": float(buy.improvement.mean()),
        "Sell_TWAP": float(sell.twap_prices.mean()),
        "Sell_Adaptive": float(sell.adaptive_prices.mean()),
        "Sell_ImproveMean": float(sell.improvement.mean()),
        "Spread_TWAP": float(full.twap_spread.mean()),
        "Spread_Adaptive": float(full.adaptive_spread.mean()),
        "Spread_ImproveMean": float(full.spread_improvement.mean()),
        "Buy_TriggerHitCount": buy_hit,
        "Buy_FallbackCount": buy_fallback,
        "Buy_TriggerHit": float(buy_hit / n),
        "Buy_FallbackRate": float(buy_fallback / n),
        "Sell_TriggerHitCount": sell_hit,
        "Sell_FallbackCount": sell_fallback,
        "Sell_TriggerHit": float(sell_hit / n),
        "Sell_FallbackRate": float(sell_fallback / n),
    }


def _build_overall_summary(by_asset: Mapping[str, AssetBacktestResult]) -> Dict[str, pd.DataFrame]:
    buy_twap = pd.concat([r.buy.twap_prices.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)
    buy_adaptive = pd.concat([r.buy.adaptive_prices.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)
    buy_improve = pd.concat([r.buy.improvement.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)

    sell_twap = pd.concat([r.sell.twap_prices.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)
    sell_adaptive = pd.concat([r.sell.adaptive_prices.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)
    sell_improve = pd.concat([r.sell.improvement.reset_index(drop=True) for r in by_asset.values()], ignore_index=True)

    twap_spread = buy_twap - sell_twap
    adaptive_spread = buy_adaptive - sell_adaptive
    spread_improve = twap_spread - adaptive_spread

    overall_table = pd.DataFrame(
        {
            "Metric": [
                "Average Buy Price",
                "Average Sell Price",
                "Average BUY-SELL Spread",
            ],
            "TWAP": [buy_twap.mean(), sell_twap.mean(), twap_spread.mean()],
            "Adaptive": [buy_adaptive.mean(), sell_adaptive.mean(), adaptive_spread.mean()],
        }
    )
    # Unify score direction: larger improvement is always better.
    overall_table["Improvement"] = [
        buy_twap.mean() - buy_adaptive.mean(),
        sell_adaptive.mean() - sell_twap.mean(),
        twap_spread.mean() - adaptive_spread.mean(),
    ]

    overall_describe = pd.DataFrame(
        {
            "BUY": buy_improve.describe(),
            "SELL": sell_improve.describe(),
            "SPREAD": spread_improve.describe(),
        }
    )

    per_asset_tmp = pd.DataFrame([_asset_row(r) for r in by_asset.values()])
    buy_hit_count = int(per_asset_tmp["Buy_TriggerHitCount"].sum())
    buy_fallback_count = int(per_asset_tmp["Buy_FallbackCount"].sum())
    sell_hit_count = int(per_asset_tmp["Sell_TriggerHitCount"].sum())
    sell_fallback_count = int(per_asset_tmp["Sell_FallbackCount"].sum())

    overall_trigger_table = pd.DataFrame(
        {
            "Side": ["BUY", "SELL"],
            "TriggerCount": [buy_hit_count, sell_hit_count],
            "FallbackCount": [buy_fallback_count, sell_fallback_count],
        }
    )
    totals = overall_trigger_table["TriggerCount"] + overall_trigger_table["FallbackCount"]
    overall_trigger_table["TriggerRate"] = overall_trigger_table["TriggerCount"] / totals
    overall_trigger_table["FallbackRate"] = overall_trigger_table["FallbackCount"] / totals

    return {
        "overall_trigger_table": overall_trigger_table,
        "overall_table": overall_table,
        "overall_describe": overall_describe,
        "overall_buy_improvement": buy_improve,
        "overall_sell_improvement": sell_improve,
        "overall_spread_improvement": spread_improve,
    }


def run_multi_asset_backtest(
    asset_frames: Mapping[str, pd.DataFrame],
    spec: FactorSpec,
    minute_col: str = "Minute",
) -> MultiAssetBacktestResult:
    """Run one factor spec over multiple assets with TWAP comparison.

    Parameters
    ----------
    asset_frames
        Dict-like mapping: ticker -> DataFrame.
        DataFrame must already contain signal/threshold columns (factor values).
    spec
        Buy/sell trigger specification referencing existing columns.
    minute_col
        Minute grouping column. If absent and index is DatetimeIndex, it is auto-created.
    """
    if not asset_frames:
        raise ValueError("asset_frames is empty")

    by_asset: Dict[str, AssetBacktestResult] = {}

    for asset, raw_df in asset_frames.items():
        _ensure_minute_col(raw_df, minute_col=minute_col, asset=asset)
        df = _with_minute_col(raw_df, minute_col=minute_col)

        required = {
            "buy_signal": spec.buy_signal_col,
            "buy_threshold": spec.buy_threshold_col,
            "sell_signal": spec.resolved_sell_signal_col(),
            "sell_threshold": spec.resolved_sell_threshold_col(),
        }
        _validate_required_columns(df, required, asset=asset)

        buy_result = run_side_backtest_threshold(
            df,
            side="BUY",
            signal_col=spec.buy_signal_col,
            threshold_col=spec.buy_threshold_col,
            op=spec.buy_op,
            minute_col=minute_col,
            fallback=spec.fallback,
        )

        sell_result = run_side_backtest_threshold(
            df,
            side="SELL",
            signal_col=spec.resolved_sell_signal_col(),
            threshold_col=spec.resolved_sell_threshold_col(),
            op=spec.sell_op,
            minute_col=minute_col,
            fallback=spec.fallback,
        )

        full_result = build_full_backtest_result(buy_result, sell_result)

        by_asset[asset] = AssetBacktestResult(
            asset=asset,
            buy=buy_result,
            sell=sell_result,
            full=full_result,
        )

    per_asset_table = pd.DataFrame([_asset_row(r) for r in by_asset.values()]).sort_values("Asset").reset_index(drop=True)

    overall = _build_overall_summary(by_asset)

    return MultiAssetBacktestResult(
        factor_name=spec.name,
        spec=spec,
        by_asset=by_asset,
        per_asset_table=per_asset_table,
        overall_trigger_table=overall["overall_trigger_table"],
        overall_table=overall["overall_table"],
        overall_describe=overall["overall_describe"],
        overall_buy_improvement=overall["overall_buy_improvement"],
        overall_sell_improvement=overall["overall_sell_improvement"],
        overall_spread_improvement=overall["overall_spread_improvement"],
    )


def run_factor_experiment(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_name: str,
    buy_signal_col: str,
    buy_threshold_col: str,
    buy_op: str = "<=",
    sell_signal_col: Optional[str] = None,
    sell_threshold_col: Optional[str] = None,
    sell_op: str = ">=",
    fallback: str = "last",
    minute_col: str = "Minute",
) -> MultiAssetBacktestResult:
    """Convenience one-call wrapper for multi-asset factor backtest."""
    spec = FactorSpec(
        name=factor_name,
        buy_signal_col=buy_signal_col,
        buy_threshold_col=buy_threshold_col,
        buy_op=buy_op,
        sell_signal_col=sell_signal_col,
        sell_threshold_col=sell_threshold_col,
        sell_op=sell_op,
        fallback=fallback,
    )
    return run_multi_asset_backtest(asset_frames=asset_frames, spec=spec, minute_col=minute_col)


def run_and_plot_factor_experiment(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_name: str,
    buy_signal_col: str,
    buy_threshold_col: str,
    buy_op: str = "<=",
    sell_signal_col: Optional[str] = None,
    sell_threshold_col: Optional[str] = None,
    sell_op: str = ">=",
    fallback: str = "last",
    minute_col: str = "Minute",
    plot_title: Optional[str] = None,
) -> MultiAssetBacktestResult:
    """One-click run + compact plot wrapper."""
    result = run_factor_experiment(
        asset_frames=asset_frames,
        factor_name=factor_name,
        buy_signal_col=buy_signal_col,
        buy_threshold_col=buy_threshold_col,
        buy_op=buy_op,
        sell_signal_col=sell_signal_col,
        sell_threshold_col=sell_threshold_col,
        sell_op=sell_op,
        fallback=fallback,
        minute_col=minute_col,
    )

    # Local import avoids import cycle.
    from .plotting import plot_compact_dashboard

    plot_compact_dashboard(result, title=plot_title)
    return result


def compare_experiments_overall(results: Mapping[str, MultiAssetBacktestResult]) -> pd.DataFrame:
    """Compare multiple experiments on overall metrics."""
    rows = []

    for name, res in results.items():
        metric_to_row = {m: r for m, r in res.overall_table.set_index("Metric").iterrows()}
        rows.append(
            {
                "Experiment": name,
                "Buy_Adaptive": float(metric_to_row["Average Buy Price"]["Adaptive"]),
                "Sell_Adaptive": float(metric_to_row["Average Sell Price"]["Adaptive"]),
                "Spread_Adaptive": float(metric_to_row["Average BUY-SELL Spread"]["Adaptive"]),
                "Buy_Improve": float(metric_to_row["Average Buy Price"]["Improvement"]),
                "Sell_Improve": float(metric_to_row["Average Sell Price"]["Improvement"]),
                "Spread_Improve": float(metric_to_row["Average BUY-SELL Spread"]["Improvement"]),
            }
        )

    return pd.DataFrame(rows)


def compare_experiments_per_asset(results: Mapping[str, MultiAssetBacktestResult]) -> pd.DataFrame:
    """Compare multiple experiments on each asset's mean improvements."""
    frames = []

    for name, res in results.items():
        tmp = res.per_asset_table[["Asset", "Buy_ImproveMean", "Sell_ImproveMean", "Spread_ImproveMean"]].copy()
        tmp.insert(0, "Experiment", name)
        frames.append(tmp)

    return pd.concat(frames, ignore_index=True)


def trigger_rate_table(result: MultiAssetBacktestResult) -> pd.DataFrame:
    """Return trigger/fallback rates by asset and side."""
    tbl = result.per_asset_table

    buy_tbl = tbl[
        ["Asset", "NTrades", "Buy_TriggerHitCount", "Buy_FallbackCount", "Buy_TriggerHit", "Buy_FallbackRate"]
    ].copy()
    buy_tbl.columns = ["Asset", "NTrades", "TriggerCount", "FallbackCount", "TriggerRate", "FallbackRate"]
    buy_tbl.insert(0, "Side", "BUY")

    sell_tbl = tbl[
        ["Asset", "NTrades", "Sell_TriggerHitCount", "Sell_FallbackCount", "Sell_TriggerHit", "Sell_FallbackRate"]
    ].copy()
    sell_tbl.columns = ["Asset", "NTrades", "TriggerCount", "FallbackCount", "TriggerRate", "FallbackRate"]
    sell_tbl.insert(0, "Side", "SELL")

    return pd.concat([buy_tbl, sell_tbl], ignore_index=True).sort_values(["Asset", "Side"]).reset_index(drop=True)
