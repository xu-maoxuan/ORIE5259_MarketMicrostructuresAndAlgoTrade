"""Reusable final milestone utilities.

This module converts the notebook-era signal work into reproducible scripts.
All rolling thresholds are past-only and shifted; no raw CSV is modified.
"""

from __future__ import annotations

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from exec_framework import (  # noqa: E402
    add_minute_bucket,
    compare_experiments_overall,
    compare_experiments_per_asset,
    load_lob_data,
    plot_compact_dashboard,
    run_factor_experiment,
    trigger_rate_table,
)
from exec_framework.backtest import (  # noqa: E402
    SideBacktestResult,
    compute_improvement,
    execution_price_col,
    execute_twap,
    run_side_backtest_threshold,
)
from exec_framework.experiment import (  # noqa: E402
    AssetBacktestResult,
    FactorSpec,
    MultiAssetBacktestResult,
    _asset_row,
    _build_overall_summary,
)
from exec_framework.metrics import build_full_backtest_result  # noqa: E402


TICKERS = ["AMZN", "GOOG", "INTC", "MSFT"]
EPS = 1e-12
EVENT_FLAGS = [
    "NewLimitOrder_1=Yes_0=No",
    "PartialCancel_1=Yes_0=No",
    "FullDelete_1=Yes_0=No",
    "VisibleExecution_1=Yes_0=No",
    "HiddenExecution_1=Yes_0=No",
    "TradingHalt_1=Yes_0=No",
]


@dataclass(frozen=True)
class ExperimentSpec:
    name: str
    buy_signal_col: str
    buy_threshold_col: str
    buy_op: str
    sell_signal_col: str
    sell_threshold_col: str
    sell_op: str
    fallback: str = "last"


def ensure_dirs(base_dir: Path) -> dict[str, Path]:
    paths = {
        "base": base_dir,
        "data": base_dir / "data",
        "figures": base_dir / "figures",
        "tables": base_dir / "tables",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def load_assets(data_dir: Path | str = PROJECT_ROOT, tickers: Sequence[str] = TICKERS) -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    data_dir = Path(data_dir)
    for ticker in tickers:
        df = load_lob_data(str(data_dir / f"{ticker}_5levels_train.csv"))
        df = add_minute_bucket(df, minute_col="Minute")
        df = df.sort_index(kind="stable")
        if "Spread" not in df.columns:
            df["Spread"] = df["AskPrice_1"].astype(float) - df["BidPrice_1"].astype(float)
        if "MidPrice" not in df.columns:
            df["MidPrice"] = (df["AskPrice_1"].astype(float) + df["BidPrice_1"].astype(float)) / 2.0
        frames[ticker] = df
    return frames


def stable_minute_sort(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "Time_dt" in out.columns and "Minute" in out.columns:
        out = out.reset_index(drop=True)
        out = out.sort_values(["Minute", "Time_dt"], kind="stable").reset_index(drop=True)
        return out.set_index("Time_dt", drop=False)
    if isinstance(out.index, pd.DatetimeIndex):
        return out.sort_index(kind="stable")
    return out


def causal_rolling_quantile(
    series: pd.Series,
    window: int | str,
    quantile: float,
    min_periods: int,
    expanding_fallback: bool = False,
) -> pd.Series:
    history = series.shift(1)
    rolled = history.rolling(window, min_periods=min_periods).quantile(quantile)
    if expanding_fallback:
        expanded = history.expanding(min_periods=min_periods).quantile(quantile)
        return rolled.fillna(expanded)
    return rolled


def causal_zscore(
    series: pd.Series,
    window: int | str = "30min",
    min_periods: int = 200,
    expanding_fallback: bool = True,
    clip: float | None = 5.0,
) -> pd.Series:
    """Point-in-time z-score using only prior observations for scale."""
    clean = series.replace([np.inf, -np.inf], np.nan).astype(float)
    history = clean.shift(1)
    mean = history.rolling(window, min_periods=min_periods).mean()
    std = history.rolling(window, min_periods=min_periods).std()
    if expanding_fallback:
        exp_mean = history.expanding(min_periods=min_periods).mean()
        exp_std = history.expanding(min_periods=min_periods).std()
        mean = mean.fillna(exp_mean)
        std = std.fillna(exp_std)
    z = (clean - mean) / std.replace(0.0, np.nan)
    z = z.replace([np.inf, -np.inf], np.nan)
    if clip is not None:
        z = z.clip(lower=-clip, upper=clip)
    return z


def add_spread_compression_factor(
    df: pd.DataFrame,
    past_median_window: str = "60s",
    dynamic_window: str = "300s",
    dynamic_quantile: float = 0.90,
    fixed_threshold: float = 0.05,
    dynamic_min_periods: int = 20,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    spread = out["Spread"].astype(float)
    out["PastMedianSpread_60s"] = spread.rolling(past_median_window, min_periods=1).median().shift(1)
    out["SpreadCompression_60s"] = (
        (out["PastMedianSpread_60s"] - spread) / (out["PastMedianSpread_60s"] + EPS)
    ).replace([np.inf, -np.inf], np.nan)
    out["SpreadCompression_60s_BuyFixedThreshold"] = fixed_threshold
    out["SpreadCompression_60s_SellFixedThreshold"] = fixed_threshold
    out["SpreadCompression_60s_BuyDynThreshold"] = causal_rolling_quantile(
        out["SpreadCompression_60s"], dynamic_window, dynamic_quantile, dynamic_min_periods
    )
    out["SpreadCompression_60s_SellDynThreshold"] = out["SpreadCompression_60s_BuyDynThreshold"]
    return out


def add_queue_pressure_factors(
    df: pd.DataFrame,
    queue_window: str = "30s",
    dyn_window: str = "8min",
    buy_q: float = 0.85,
    sell_q: float = 0.15,
    buy_fixed: float = 0.10,
    sell_fixed: float = -0.10,
    min_periods_dyn: int = 30,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    bid_price = out["BidPrice_1"].astype(float)
    ask_price = out["AskPrice_1"].astype(float)
    bid_size = out["BidSize_1"].astype(float)
    ask_size = out["AskSize_1"].astype(float)

    delta_bid = bid_size.diff()
    delta_ask = ask_size.diff()
    bid_reset = bid_price.ne(bid_price.shift(1)) | bid_price.shift(1).isna()
    ask_reset = ask_price.ne(ask_price.shift(1)) | ask_price.shift(1).isna()
    delta_bid = delta_bid.where(~bid_reset, 0.0).fillna(0.0)
    delta_ask = delta_ask.where(~ask_reset, 0.0).fillna(0.0)

    out["DeltaBidSize_1"] = delta_bid
    out["DeltaAskSize_1"] = delta_ask
    out["QueuePressure_Numerator_30s"] = (delta_bid - delta_ask).rolling(queue_window, min_periods=1).sum()
    out["QueuePressure_Denominator_30s"] = (
        delta_bid.abs() + delta_ask.abs()
    ).rolling(queue_window, min_periods=1).sum()
    out["QueuePressure_30s"] = out["QueuePressure_Numerator_30s"] / out[
        "QueuePressure_Denominator_30s"
    ].replace(0.0, np.nan)
    out["QueuePressure_BuyFixedThreshold"] = buy_fixed
    out["QueuePressure_SellFixedThreshold"] = sell_fixed
    out["QueuePressure_BuyDynThreshold"] = causal_rolling_quantile(
        out["QueuePressure_30s"], dyn_window, buy_q, min_periods_dyn
    )
    out["QueuePressure_SellDynThreshold"] = causal_rolling_quantile(
        out["QueuePressure_30s"], dyn_window, sell_q, min_periods_dyn
    )
    return out


def add_microprice_queue_factors(
    df: pd.DataFrame,
    fixed_buy: float = 0.10,
    fixed_sell: float = -0.10,
    buy_q: float = 0.85,
    sell_q: float = 0.15,
    dyn_window: str = "8min",
    dyn_min_periods: int = 300,
) -> pd.DataFrame:
    out = add_queue_pressure_factors(df)
    bid = out["BidPrice_1"].astype(float)
    ask = out["AskPrice_1"].astype(float)
    bid_size = out["BidSize_1"].astype(float)
    ask_size = out["AskSize_1"].astype(float)
    denom = (bid_size + ask_size).replace(0, np.nan)
    out["Microprice_1"] = (ask * bid_size + bid * ask_size) / denom
    out["Spread"] = ask - bid
    out["MidPrice"] = (ask + bid) / 2.0
    out["MicropriceEdge_1"] = (
        (out["Microprice_1"] - out["MidPrice"]) / out["Spread"].replace(0, np.nan)
    ).replace([np.inf, -np.inf], np.nan)
    out["MPQ_BuySignal"] = np.where(out["QueuePressure_30s"] >= 0, out["MicropriceEdge_1"], np.nan)
    out["MPQ_SellSignal"] = np.where(out["QueuePressure_30s"] <= 0, out["MicropriceEdge_1"], np.nan)
    out["MicropriceEdge_1_BuyFixedThreshold"] = fixed_buy
    out["MicropriceEdge_1_SellFixedThreshold"] = fixed_sell
    out["MicropriceEdge_1_BuyDynThreshold"] = causal_rolling_quantile(
        out["MicropriceEdge_1"], dyn_window, buy_q, dyn_min_periods, expanding_fallback=True
    )
    out["MicropriceEdge_1_SellDynThreshold"] = causal_rolling_quantile(
        out["MicropriceEdge_1"], dyn_window, sell_q, dyn_min_periods, expanding_fallback=True
    )
    return out


def add_book_slope_imbalance(
    df: pd.DataFrame,
    levels: int = 5,
    fixed_abs_threshold: float = 0.05,
    dyn_window_ticks: int = 1000,
    dyn_min_periods: int = 200,
    buy_q: float = 0.85,
    sell_q: float = 0.15,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    ask_price_cols = [f"AskPrice_{i}" for i in range(1, levels + 1)]
    bid_price_cols = [f"BidPrice_{i}" for i in range(1, levels + 1)]
    ask_size_cols = [f"AskSize_{i}" for i in range(1, levels + 1)]
    bid_size_cols = [f"BidSize_{i}" for i in range(1, levels + 1)]

    ask_prices = out[ask_price_cols].to_numpy(dtype=float)
    bid_prices = out[bid_price_cols].to_numpy(dtype=float)
    ask_sizes = out[ask_size_cols].to_numpy(dtype=float)
    bid_sizes = out[bid_size_cols].to_numpy(dtype=float)
    ask_dist = ask_prices - ask_prices[:, [0]]
    bid_dist = bid_prices[:, [0]] - bid_prices
    ask_size_sum = ask_sizes.sum(axis=1)
    bid_size_sum = bid_sizes.sum(axis=1)
    out["AskSlope_5"] = np.divide(
        (ask_sizes * ask_dist).sum(axis=1),
        ask_size_sum,
        out=np.full(len(out), np.nan),
        where=ask_size_sum > 0,
    )
    out["BidSlope_5"] = np.divide(
        (bid_sizes * bid_dist).sum(axis=1),
        bid_size_sum,
        out=np.full(len(out), np.nan),
        where=bid_size_sum > 0,
    )
    out["BookSlopeImbalance_5"] = (
        (out["AskSlope_5"] - out["BidSlope_5"]) / (out["AskSlope_5"] + out["BidSlope_5"] + EPS)
    ).replace([np.inf, -np.inf], np.nan)
    out["BookSlopeImbalance_5_BuyFixedThreshold"] = fixed_abs_threshold
    out["BookSlopeImbalance_5_SellFixedThreshold"] = -fixed_abs_threshold
    out["BookSlopeImbalance_5_BuyDynThreshold"] = causal_rolling_quantile(
        out["BookSlopeImbalance_5"], dyn_window_ticks, buy_q, dyn_min_periods
    )
    out["BookSlopeImbalance_5_SellDynThreshold"] = causal_rolling_quantile(
        out["BookSlopeImbalance_5"], dyn_window_ticks, sell_q, dyn_min_periods
    )
    return out


def add_best_so_far_edge_factors(
    df: pd.DataFrame,
    dyn_window_ticks: int = 1000,
    dyn_quantile: float = 0.997,
    dyn_min_periods: int = 200,
) -> pd.DataFrame:
    out = stable_minute_sort(df)
    ask_best = out.groupby("Minute", sort=True)["AskPrice_1"].cummin()
    bid_best = out.groupby("Minute", sort=True)["BidPrice_1"].cummax()
    out["PrevBestAskSoFar"] = ask_best.groupby(out["Minute"]).shift(1)
    out["PrevBestBidSoFar"] = bid_best.groupby(out["Minute"]).shift(1)
    out["BuyBestSoFarEdge"] = out["PrevBestAskSoFar"] - out["AskPrice_1"]
    out["SellBestSoFarEdge"] = out["BidPrice_1"] - out["PrevBestBidSoFar"]
    out["BuyBestSoFarEdge_BuyFixedThreshold"] = 0.0
    out["SellBestSoFarEdge_SellFixedThreshold"] = 0.0
    out["BuyBestSoFarEdge_BuyDynThreshold"] = causal_rolling_quantile(
        out["BuyBestSoFarEdge"], dyn_window_ticks, dyn_quantile, dyn_min_periods
    )
    out["SellBestSoFarEdge_SellDynThreshold"] = causal_rolling_quantile(
        out["SellBestSoFarEdge"], dyn_window_ticks, dyn_quantile, dyn_min_periods
    )
    return out


def add_cancel_depletion_pressure_factors(
    df: pd.DataFrame,
    factor_window: str = "30s",
    dyn_window: str = "30min",
    buy_q: float = 0.85,
    sell_q: float = 0.15,
    buy_fixed: float = 0.10,
    sell_fixed: float = -0.10,
    min_periods_dyn: int = 60,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    direction = out["Direction_1=Buy_-1=Sell"].astype(float)
    size = out["Size"].astype(float)
    partial_cancel = out["PartialCancel_1=Yes_0=No"].astype(float)
    full_delete = out["FullDelete_1=Yes_0=No"].astype(float)
    out["CancelDeleteFlag"] = np.maximum(partial_cancel, full_delete)
    signed = -direction * size * out["CancelDeleteFlag"]
    volume = size * out["CancelDeleteFlag"]
    out["CancelDeleteSignedVol_30s"] = signed.rolling(factor_window, min_periods=1).sum()
    out["CancelDeleteVol_30s"] = volume.rolling(factor_window, min_periods=1).sum()
    out["CancelDeleteEventCount_30s"] = out["CancelDeleteFlag"].rolling(factor_window, min_periods=1).sum()
    out["CancelDepletionPressure_30s"] = (
        out["CancelDeleteSignedVol_30s"] / (out["CancelDeleteVol_30s"] + EPS)
    ).replace([np.inf, -np.inf], np.nan)
    out["CancelDepletionPressure_BuyFixedThreshold"] = buy_fixed
    out["CancelDepletionPressure_SellFixedThreshold"] = sell_fixed
    out["CancelDepletionPressure_BuyDynThreshold"] = causal_rolling_quantile(
        out["CancelDepletionPressure_30s"], dyn_window, buy_q, min_periods_dyn
    )
    out["CancelDepletionPressure_SellDynThreshold"] = causal_rolling_quantile(
        out["CancelDepletionPressure_30s"], dyn_window, sell_q, min_periods_dyn
    )
    return out


def add_event_calm_factor(df: pd.DataFrame, dynamic_q: float = 0.95) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    out["Minute"] = out.index.floor("min")
    flag_any = out[EVENT_FLAGS].fillna(0).max(axis=1).clip(lower=0, upper=1).astype(float)
    out["EventSize"] = out["Size"].astype(float) * flag_any
    out["CurrentEventIntensity_10s"] = out["EventSize"].rolling("10s", min_periods=1).sum()
    out["PastMedianEventIntensity_60s"] = (
        out["CurrentEventIntensity_10s"].rolling("60s", min_periods=2).median().shift(1)
    )
    out["EventCalmScore"] = (
        np.log1p(out["PastMedianEventIntensity_60s"]) - np.log1p(out["CurrentEventIntensity_10s"])
    ).replace([np.inf, -np.inf], np.nan)
    out["EventCalmScore_BuyFixedThreshold"] = 0.0
    out["EventCalmScore_SellFixedThreshold"] = 0.0
    threshold = causal_rolling_quantile(out["EventCalmScore"], "60min", dynamic_q, 200)
    out["EventCalmScore_BuyDynThreshold"] = threshold
    out["EventCalmScore_SellDynThreshold"] = threshold
    return out


def add_minute_progress(df: pd.DataFrame) -> pd.DataFrame:
    out = stable_minute_sort(df)
    if "Time_dt" in out.columns:
        elapsed = (pd.to_datetime(out["Time_dt"]) - pd.to_datetime(out["Minute"])).dt.total_seconds()
    elif isinstance(out.index, pd.DatetimeIndex):
        elapsed = (out.index.to_series(index=out.index) - pd.to_datetime(out["Minute"])).dt.total_seconds()
    else:
        # Last-resort fallback: tick count so far is causal, but not normalized
        # by the unknown final tick count in the minute.
        elapsed = out.groupby("Minute", sort=True).cumcount().astype(float)
    out["MinuteProgress"] = (elapsed / 60.0).clip(lower=0.0, upper=1.0).astype(float)
    return out


def split_asset_frames_by_minutes(
    asset_frames: Mapping[str, pd.DataFrame],
    train_frac: float = 2.0 / 3.0,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    train: dict[str, pd.DataFrame] = {}
    validation: dict[str, pd.DataFrame] = {}
    for ticker, df in asset_frames.items():
        minutes = pd.Index(df["Minute"].drop_duplicates().sort_values())
        split_idx = int(len(minutes) * train_frac)
        train_minutes = set(minutes[:split_idx])
        train[ticker] = df.loc[df["Minute"].isin(train_minutes)].copy()
        validation[ticker] = df.loc[~df["Minute"].isin(train_minutes)].copy()
    return train, validation


def factor_sanity_table(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_cols: Sequence[str],
    threshold_cols: Sequence[str] = (),
) -> pd.DataFrame:
    rows = []
    for ticker, df in asset_frames.items():
        row: dict[str, object] = {
            "Asset": ticker,
            "Rows": len(df),
            "Minutes": df["Minute"].nunique(),
        }
        for col in factor_cols:
            values = df[col].replace([np.inf, -np.inf], np.nan)
            row[f"{col}_NaNRate"] = float(values.isna().mean())
            row[f"{col}_FiniteCount"] = int(values.notna().sum())
            row[f"{col}_Mean"] = float(values.mean())
            row[f"{col}_Std"] = float(values.std())
            row[f"{col}_Min"] = float(values.min())
            row[f"{col}_Max"] = float(values.max())
        for col in threshold_cols:
            values = df[col].replace([np.inf, -np.inf], np.nan)
            row[f"{col}_NaNRate"] = float(values.isna().mean())
        rows.append(row)
    return pd.DataFrame(rows).sort_values("Asset").reset_index(drop=True)


def prepare_quantile_study_frame(df: pd.DataFrame) -> pd.DataFrame:
    out = stable_minute_sort(df)
    out["MinuteFirstBidPrice_1"] = out.groupby("Minute")["BidPrice_1"].transform("first")
    out["MinuteFirstAskPrice_1"] = out.groupby("Minute")["AskPrice_1"].transform("first")
    out["BidPrice_1_DiffFromMinuteFirst"] = out["BidPrice_1"] - out["MinuteFirstBidPrice_1"]
    out["AskPrice_1_DiffFromMinuteFirst"] = out["AskPrice_1"] - out["MinuteFirstAskPrice_1"]
    return out


def _assign_quantile_groups(values: pd.Series, n_quantiles: int) -> pd.Series:
    clean = values.replace([np.inf, -np.inf], np.nan)
    valid = clean.dropna()
    if valid.nunique() < 2:
        return pd.Series(index=values.index, dtype="float64")
    bins = min(n_quantiles, int(valid.nunique()))
    ranked = valid.rank(method="first")
    groups = pd.qcut(ranked, q=bins, labels=False, duplicates="drop") + 1
    out = np.full(len(values), np.nan, dtype="float64")
    valid_positions = np.flatnonzero(clean.notna().to_numpy())
    out[valid_positions] = groups.astype(float).to_numpy()
    return pd.Series(out, index=values.index)


def quantile_validation_table(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_cols: Sequence[str],
    n_quantiles: int = 20,
) -> pd.DataFrame:
    rows = []
    for ticker, df in asset_frames.items():
        qdf = prepare_quantile_study_frame(df)
        for factor_col in factor_cols:
            qdf["_QuantileGroup"] = _assign_quantile_groups(qdf[factor_col], n_quantiles)
            for diff_col, side_label in [
                ("BidPrice_1_DiffFromMinuteFirst", "bid"),
                ("AskPrice_1_DiffFromMinuteFirst", "ask"),
            ]:
                valid = qdf[[factor_col, diff_col, "_QuantileGroup"]].dropna()
                for q, group in valid.groupby("_QuantileGroup", sort=True):
                    diff = group[diff_col]
                    rows.append(
                        {
                            "Asset": ticker,
                            "Factor": factor_col,
                            "Side": side_label,
                            "QuantileGroup": int(q),
                            "FactorMean": float(group[factor_col].mean()),
                            "PriceDiffMean": float(diff.mean()),
                            "PositiveRatio": float((diff > 0).mean()),
                            "NegativeRatio": float((diff < 0).mean()),
                            "ZeroRatio": float((diff == 0).mean()),
                            "Count": int(len(group)),
                        }
                    )
    return pd.DataFrame(rows)


def run_experiment_specs(
    asset_frames: Mapping[str, pd.DataFrame],
    specs: Sequence[ExperimentSpec],
) -> dict[str, MultiAssetBacktestResult]:
    results = {}
    for spec in specs:
        results[spec.name] = run_factor_experiment(
            asset_frames=asset_frames,
            factor_name=spec.name,
            buy_signal_col=spec.buy_signal_col,
            buy_threshold_col=spec.buy_threshold_col,
            buy_op=spec.buy_op,
            sell_signal_col=spec.sell_signal_col,
            sell_threshold_col=spec.sell_threshold_col,
            sell_op=spec.sell_op,
            fallback=spec.fallback,
            minute_col="Minute",
        )
    return results


def make_multi_asset_result(
    factor_name: str,
    by_asset: Mapping[str, AssetBacktestResult],
    spec: FactorSpec | None = None,
) -> MultiAssetBacktestResult:
    if spec is None:
        spec = FactorSpec(
            name=factor_name,
            buy_signal_col="custom",
            buy_threshold_col="custom",
            buy_op=">=",
            sell_signal_col="custom",
            sell_threshold_col="custom",
            sell_op="<=",
            fallback="last",
        )
    by_asset_dict = dict(by_asset)
    per_asset_table = pd.DataFrame([_asset_row(r) for r in by_asset_dict.values()]).sort_values("Asset").reset_index(drop=True)
    overall = _build_overall_summary(by_asset_dict)
    return MultiAssetBacktestResult(
        factor_name=factor_name,
        spec=spec,
        by_asset=by_asset_dict,
        per_asset_table=per_asset_table,
        overall_trigger_table=overall["overall_trigger_table"],
        overall_table=overall["overall_table"],
        overall_describe=overall["overall_describe"],
        overall_buy_improvement=overall["overall_buy_improvement"],
        overall_sell_improvement=overall["overall_sell_improvement"],
        overall_spread_improvement=overall["overall_spread_improvement"],
    )


def run_specs_by_asset(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_name: str,
    specs_by_asset: Mapping[str, ExperimentSpec],
) -> MultiAssetBacktestResult:
    by_asset: dict[str, AssetBacktestResult] = {}
    for asset, df in asset_frames.items():
        spec = specs_by_asset[asset]
        buy = run_side_backtest_threshold(
            df,
            side="BUY",
            signal_col=spec.buy_signal_col,
            threshold_col=spec.buy_threshold_col,
            op=spec.buy_op,
            minute_col="Minute",
            fallback=spec.fallback,
        )
        sell = run_side_backtest_threshold(
            df,
            side="SELL",
            signal_col=spec.sell_signal_col,
            threshold_col=spec.sell_threshold_col,
            op=spec.sell_op,
            minute_col="Minute",
            fallback=spec.fallback,
        )
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    return make_multi_asset_result(factor_name, by_asset)


def execute_upper_line(
    df: pd.DataFrame,
    side: str,
    minute_col: str = "Minute",
) -> pd.DataFrame:
    """Execute at the best within-minute price, using future information by design."""
    side_u = side.upper()
    price_col = execution_price_col(side_u)
    records = []
    for minute, group in df.groupby(minute_col, sort=True):
        prices = group[price_col].astype(float)
        if prices.notna().any():
            valid_prices = prices.to_numpy()
            pos = int(np.nanargmin(valid_prices) if side_u == "BUY" else np.nanargmax(valid_prices))
            chosen = group.iloc[pos]
        else:
            chosen = group.iloc[0]
        records.append(
            {
                "minute": minute,
                "exec_time": chosen["Time_dt"] if "Time_dt" in chosen.index else chosen.name,
                "exec_price": float(chosen[price_col]),
                "signal_value": np.nan,
                "threshold_value": np.nan,
                "trigger_hit": True,
                "trigger_type": "upper_line",
                "row_index": chosen.name,
            }
        )
    return pd.DataFrame(records)


def run_upper_line_backtest(
    df: pd.DataFrame,
    side: str,
    minute_col: str = "Minute",
) -> SideBacktestResult:
    side_u = side.upper()
    twap = execute_twap(df, side=side_u, minute_col=minute_col)
    upper = execute_upper_line(df, side=side_u, minute_col=minute_col)
    improvement = compute_improvement(twap["exec_price"], upper["exec_price"], side_u)
    return SideBacktestResult(side=side_u, twap_exec=twap, adaptive_exec=upper, improvement=improvement)


def run_upper_line_experiment(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_name: str = "Upper Line",
    minute_col: str = "Minute",
) -> MultiAssetBacktestResult:
    by_asset: dict[str, AssetBacktestResult] = {}
    for asset, df in asset_frames.items():
        buy = run_upper_line_backtest(df, "BUY", minute_col=minute_col)
        sell = run_upper_line_backtest(df, "SELL", minute_col=minute_col)
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    spec = FactorSpec(
        name=factor_name,
        buy_signal_col="future_min_ask",
        buy_threshold_col="future_min_ask",
        buy_op="future",
        sell_signal_col="future_max_bid",
        sell_threshold_col="future_max_bid",
        sell_op="future",
        fallback="none",
    )
    return make_multi_asset_result(factor_name, by_asset, spec=spec)


def _compare_series(left: pd.Series, op: str, right: pd.Series) -> pd.Series:
    if op == ">=":
        return left >= right
    if op == ">":
        return left > right
    if op == "<=":
        return left <= right
    if op == "<":
        return left < right
    raise ValueError(f"Unsupported op: {op}")


def execute_priority_strategy(
    df: pd.DataFrame,
    side: str,
    rules: Sequence[Mapping[str, object]],
    fallback: str = "last",
    minute_col: str = "Minute",
) -> pd.DataFrame:
    price_col = "AskPrice_1" if side.upper() == "BUY" else "BidPrice_1"
    records = []
    for minute, group in df.groupby(minute_col, sort=True):
        chosen = None
        trigger_type = f"fallback_{fallback}"
        trigger_hit = False
        for rule in rules:
            candidate = group
            min_progress = rule.get("min_progress")
            if min_progress is not None:
                candidate = candidate.loc[candidate["MinuteProgress"] >= float(min_progress)]
            max_progress = rule.get("max_progress")
            if max_progress is not None:
                candidate = candidate.loc[candidate["MinuteProgress"] <= float(max_progress)]
            if candidate.empty:
                continue
            signal_col = str(rule["signal_col"])
            threshold_col = str(rule["threshold_col"])
            mask = _compare_series(candidate[signal_col], str(rule["op"]), candidate[threshold_col]).fillna(False)
            if mask.any():
                chosen = candidate.loc[mask].iloc[0]
                trigger_type = str(rule["name"])
                trigger_hit = True
                break
        if chosen is None:
            chosen = group.iloc[-1] if fallback == "last" else group.iloc[0]
        signal_value = np.nan
        threshold_value = np.nan
        if trigger_hit:
            rule = next(r for r in rules if str(r["name"]) == trigger_type)
            signal_value = chosen[str(rule["signal_col"])]
            threshold_value = chosen[str(rule["threshold_col"])]
        records.append(
            {
                "minute": minute,
                "exec_time": chosen["Time_dt"] if "Time_dt" in chosen.index else chosen.name,
                "exec_price": float(chosen[price_col]),
                "signal_value": float(signal_value) if pd.notna(signal_value) else np.nan,
                "threshold_value": float(threshold_value) if pd.notna(threshold_value) else np.nan,
                "trigger_hit": trigger_hit,
                "trigger_type": trigger_type,
                "row_index": chosen.name,
            }
        )
    return pd.DataFrame(records)


def run_priority_backtest(
    df: pd.DataFrame,
    side: str,
    rules: Sequence[Mapping[str, object]],
    fallback: str = "last",
) -> SideBacktestResult:
    side_u = side.upper()
    twap = execute_twap(df, side=side_u, minute_col="Minute")
    adaptive = execute_priority_strategy(df, side=side_u, rules=rules, fallback=fallback, minute_col="Minute")
    improvement = compute_improvement(twap["exec_price"], adaptive["exec_price"], side_u)
    return SideBacktestResult(side=side_u, twap_exec=twap, adaptive_exec=adaptive, improvement=improvement)


def run_priority_by_asset(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_name: str,
    rules_by_asset: Mapping[str, Mapping[str, Sequence[Mapping[str, object]]]],
    fallback: str = "last",
) -> MultiAssetBacktestResult:
    by_asset: dict[str, AssetBacktestResult] = {}
    for asset, df in asset_frames.items():
        buy = run_priority_backtest(df, "BUY", rules_by_asset[asset]["BUY"], fallback=fallback)
        sell = run_priority_backtest(df, "SELL", rules_by_asset[asset]["SELL"], fallback=fallback)
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    return make_multi_asset_result(factor_name, by_asset)


def cumulative_vs_upper_table(
    result: MultiAssetBacktestResult,
    upper_result: MultiAssetBacktestResult,
) -> pd.DataFrame:
    rows = []
    for asset, asset_result in result.by_asset.items():
        upper_asset = upper_result.by_asset[asset]
        n = len(asset_result.buy.improvement)
        buy_adaptive = asset_result.buy.improvement.reset_index(drop=True)
        sell_adaptive = asset_result.sell.improvement.reset_index(drop=True)
        spread_adaptive = asset_result.full.spread_improvement.reset_index(drop=True)
        buy_upper = upper_asset.buy.improvement.reset_index(drop=True)
        sell_upper = upper_asset.sell.improvement.reset_index(drop=True)
        spread_upper = upper_asset.full.spread_improvement.reset_index(drop=True)
        if not all(len(s) == n for s in [sell_adaptive, spread_adaptive, buy_upper, sell_upper, spread_upper]):
            raise ValueError(f"Result and upper line length mismatch for {asset}")
        for i in range(n):
            rows.append(
                {
                    "Asset": asset,
                    "Step": i + 1,
                    "Buy_TWAP_CumImprove": 0.0,
                    "Buy_Adaptive_CumImprove": float(buy_adaptive.iloc[: i + 1].sum()),
                    "Buy_Upper_CumImprove": float(buy_upper.iloc[: i + 1].sum()),
                    "Sell_TWAP_CumImprove": 0.0,
                    "Sell_Adaptive_CumImprove": float(sell_adaptive.iloc[: i + 1].sum()),
                    "Sell_Upper_CumImprove": float(sell_upper.iloc[: i + 1].sum()),
                    "Spread_TWAP_CumImprove": 0.0,
                    "Spread_Adaptive_CumImprove": float(spread_adaptive.iloc[: i + 1].sum()),
                    "Spread_Upper_CumImprove": float(spread_upper.iloc[: i + 1].sum()),
                }
            )
    return pd.DataFrame(rows)


def plot_cumulative_vs_upper(
    cumulative_df: pd.DataFrame,
    out_dir: Path,
    prefix: str,
    title: str,
    scope_label: str | None = None,
) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    metrics = [
        ("Buy", "BUY cumulative improvement"),
        ("Sell", "SELL cumulative improvement"),
        ("Spread", "BUY-SELL spread cumulative improvement"),
    ]
    fig, axes = plt.subplots(len(metrics), len(TICKERS), figsize=(17, 9), sharex=False, sharey=False)
    for row_idx, (metric, ylabel) in enumerate(metrics):
        for col_idx, asset in enumerate(TICKERS):
            ax = axes[row_idx, col_idx]
            tmp = cumulative_df[cumulative_df["Asset"] == asset]
            if tmp.empty:
                ax.set_axis_off()
                continue
            x = tmp["Step"]
            ax.plot(x, tmp[f"{metric}_TWAP_CumImprove"], color="black", linewidth=1.0, label="TWAP baseline")
            ax.plot(x, tmp[f"{metric}_Adaptive_CumImprove"], color="tab:blue", linewidth=1.5, label="Adaptive")
            ax.plot(x, tmp[f"{metric}_Upper_CumImprove"], color="tab:green", linewidth=1.5, label="Upper line")
            ax.axhline(0, color="black", linewidth=0.7, alpha=0.35)
            if row_idx == 0:
                ax.set_title(asset)
            if col_idx == 0:
                ax.set_ylabel(ylabel)
            if row_idx == len(metrics) - 1:
                label_prefix = f"{scope_label} " if scope_label else ""
                ax.set_xlabel(f"{label_prefix}minute trade count")
            ax.grid(True, alpha=0.22)
            if row_idx == 0 and col_idx == 0:
                ax.legend(loc="best", fontsize=8)
    display_title = f"{title} ({scope_label})" if scope_label else title
    fig.suptitle(display_title)
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}_cumulative_vs_upper.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def save_cumulative_vs_upper(
    result: MultiAssetBacktestResult,
    upper_result: MultiAssetBacktestResult,
    out_dir: Path,
    prefix: str,
    scope_label: str | None = None,
) -> pd.DataFrame:
    paths = ensure_dirs(out_dir)
    cumulative = cumulative_vs_upper_table(result, upper_result)
    if scope_label:
        cumulative.insert(0, "Scope", scope_label)
    cumulative.to_csv(paths["data"] / f"{prefix}_cumulative_vs_upper.csv", index=False)
    plot_cumulative_vs_upper(
        cumulative,
        out_dir=out_dir,
        prefix=prefix,
        title=f"{result.factor_name} | Cumulative Improvement vs Upper Line",
        scope_label=scope_label,
    )
    return cumulative


def save_result_bundle(
    result: MultiAssetBacktestResult,
    out_dir: Path,
    prefix: str,
    save_dashboard: bool = True,
    upper_result: MultiAssetBacktestResult | None = None,
    scope_label: str | None = None,
) -> None:
    paths = ensure_dirs(out_dir)
    result.overall_table.to_csv(paths["tables"] / f"{prefix}_overall.csv", index=False)
    result.per_asset_table.to_csv(paths["tables"] / f"{prefix}_per_asset.csv", index=False)
    trigger_rate_table(result).to_csv(paths["tables"] / f"{prefix}_trigger_fallback.csv", index=False)
    result.overall_describe.to_csv(paths["tables"] / f"{prefix}_improvement_describe.csv")
    for asset, asset_result in result.by_asset.items():
        for side_name, side_result in [("buy", asset_result.buy), ("sell", asset_result.sell)]:
            detail = side_result.adaptive_exec.copy()
            detail["twap_price"] = side_result.twap_exec["exec_price"].reset_index(drop=True)
            detail["improvement"] = side_result.improvement.reset_index(drop=True)
            detail.to_csv(paths["data"] / f"{prefix}_{asset}_{side_name}_exec.csv", index=False)
    if save_dashboard:
        plot_compact_dashboard(result, title=f"{result.factor_name} | Compact Dashboard")
        fig = plt.gcf()
        fig.savefig(paths["figures"] / f"{prefix}_compact_dashboard.png", dpi=160, bbox_inches="tight")
        plt.close(fig)
    if upper_result is not None:
        save_cumulative_vs_upper(result, upper_result, out_dir, prefix, scope_label=scope_label)


def save_experiment_collection(
    results: Mapping[str, MultiAssetBacktestResult],
    out_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    paths = ensure_dirs(out_dir)
    overall = compare_experiments_overall(results)
    per_asset = compare_experiments_per_asset(results)
    trigger = pd.concat(
        [trigger_rate_table(res).assign(Experiment=name) for name, res in results.items()],
        ignore_index=True,
    )
    overall.to_csv(paths["tables"] / "experiment_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / "experiment_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / "experiment_trigger_fallback.csv", index=False)
    return overall, per_asset, trigger


def export_factor_data(
    asset_frames: Mapping[str, pd.DataFrame],
    out_dir: Path,
    columns: Sequence[str],
    prefix: str,
) -> None:
    data_dir = ensure_dirs(out_dir)["data"]
    base_cols = ["Time", "Time_dt", "Minute", "BidPrice_1", "AskPrice_1", "Spread", "MidPrice"]
    for asset, df in asset_frames.items():
        cols = [col for col in base_cols + list(columns) if col in df.columns]
        df[cols].to_csv(data_dir / f"{prefix}_{asset}_factors.csv.gz", index=False, compression="gzip")


def plot_factor_panels(
    asset_frames: Mapping[str, pd.DataFrame],
    factor_col: str,
    out_dir: Path,
    prefix: str,
    max_points: int = 5000,
) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 7), sharex=False)
    for ax, (asset, df) in zip(axes.flat, asset_frames.items()):
        plot_df = df
        if len(plot_df) > max_points:
            idx = np.linspace(0, len(plot_df) - 1, max_points, dtype=int)
            plot_df = plot_df.iloc[idx]
        ax.plot(plot_df["Time_dt"], plot_df[factor_col], color="tab:blue", linewidth=0.8)
        ax.axhline(0, color="black", linewidth=0.8, alpha=0.5)
        ax.set_title(asset)
        ax.set_ylabel(factor_col)
        ax.grid(True, alpha=0.25)
    fig.suptitle(f"{factor_col} Time Series")
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}_time_series.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=False)
    for ax, (asset, df) in zip(axes.flat, asset_frames.items()):
        values = df[factor_col].replace([np.inf, -np.inf], np.nan).dropna()
        ax.hist(values, bins=60, color="tab:cyan", alpha=0.75)
        ax.axvline(values.mean(), color="black", linestyle="--", linewidth=1)
        ax.set_title(asset)
        ax.set_xlabel(factor_col)
        ax.grid(True, axis="y", alpha=0.25)
    fig.suptitle(f"{factor_col} Distribution")
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}_distribution.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_quantile_validation(
    quantile_df: pd.DataFrame,
    out_dir: Path,
    prefix: str,
    factor_col: str,
) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    for side in ["bid", "ask"]:
        subset = quantile_df[(quantile_df["Factor"] == factor_col) & (quantile_df["Side"] == side)]
        if subset.empty:
            continue
        fig, axes = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
        for ax, asset in zip(axes.flat, TICKERS):
            tmp = subset[subset["Asset"] == asset].sort_values("QuantileGroup")
            ax.bar(tmp["QuantileGroup"], tmp["PriceDiffMean"], color="tab:blue", alpha=0.65)
            ax.axhline(0, color="black", linewidth=0.9)
            ax.set_title(asset)
            ax.set_xlabel("Quantile group")
            ax.set_ylabel("Mean price move")
            ax.grid(True, axis="y", alpha=0.25)
        fig.suptitle(f"{factor_col} vs Within-Minute {side.title()} Price Move")
        fig.tight_layout()
        fig.savefig(fig_dir / f"{prefix}_quantile_{side}_mean_move.png", dpi=160, bbox_inches="tight")
        plt.close(fig)


def result_metric(result: MultiAssetBacktestResult, metric: str = "Average BUY-SELL Spread") -> float:
    row = result.overall_table.set_index("Metric").loc[metric]
    return float(row["Improvement"])


def write_single_factor_report(
    out_dir: Path,
    title: str,
    definition: str,
    factor_cols: Sequence[str],
    results: Mapping[str, MultiAssetBacktestResult],
    overall_cmp: pd.DataFrame,
    per_asset_cmp: pd.DataFrame,
    trigger_tbl: pd.DataFrame,
) -> None:
    winner_row = overall_cmp.sort_values("Spread_Improve", ascending=False).iloc[0]
    lines = [
        f"# {title}",
        "",
        "## Definition",
        "",
        definition.strip(),
        "",
        "## Factor columns",
        "",
        "\n".join(f"- `{col}`" for col in factor_cols),
        "",
        "## Backtest summary",
        "",
        f"Best experiment by overall spread improvement: `{winner_row['Experiment']}` "
        f"with `{winner_row['Spread_Improve']:.6f}`.",
        "",
        overall_cmp.to_markdown(index=False),
        "",
        "## Per-asset spread improvement",
        "",
        per_asset_cmp.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean").to_markdown(),
        "",
        "## Trigger / fallback",
        "",
        trigger_tbl.to_markdown(index=False),
        "",
        "## Outputs",
        "",
        "- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.",
        "- `tables/`: CSV tables for sanity, quantile validation, and backtest results.",
        "- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def standard_single_factor_run(
    out_dir: Path,
    title: str,
    definition: str,
    factor_func: Callable[[pd.DataFrame], pd.DataFrame],
    factor_cols: Sequence[str],
    threshold_cols: Sequence[str],
    export_cols: Sequence[str],
    specs: Sequence[ExperimentSpec],
    prefix: str,
) -> None:
    paths = ensure_dirs(out_dir)
    asset_frames = {ticker: factor_func(df) for ticker, df in load_assets().items()}
    factor_sanity_table(asset_frames, factor_cols, threshold_cols).to_csv(paths["tables"] / "sanity.csv", index=False)
    qtable = quantile_validation_table(asset_frames, factor_cols)
    qtable.to_csv(paths["tables"] / "quantile_validation.csv", index=False)
    export_factor_data(asset_frames, out_dir, export_cols, prefix)
    for factor_col in factor_cols:
        plot_factor_panels(asset_frames, factor_col, out_dir, prefix=f"{prefix}_{factor_col}")
        plot_quantile_validation(qtable, out_dir, prefix=f"{prefix}_{factor_col}", factor_col=factor_col)

    results = run_experiment_specs(asset_frames, specs)
    upper_result = run_upper_line_experiment(asset_frames)
    for name, result in results.items():
        safe = name.lower().replace(" ", "_").replace("+", "plus").replace("/", "_")
        save_result_bundle(result, out_dir, safe, save_dashboard=True, upper_result=upper_result, scope_label="Full sample")
    overall_cmp, per_asset_cmp, trigger_tbl = save_experiment_collection(results, out_dir)
    write_single_factor_report(
        out_dir,
        title=title,
        definition=definition,
        factor_cols=factor_cols,
        results=results,
        overall_cmp=overall_cmp,
        per_asset_cmp=per_asset_cmp,
        trigger_tbl=trigger_tbl,
    )
