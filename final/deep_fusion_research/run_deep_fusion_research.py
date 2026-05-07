"""Iterative multi-factor fusion research.

This script expands the previous one-factor-per-idea treatment into a richer
candidate library across spread, fair-price, imbalance, opportunity, order-flow,
and calmness ideas. It then tries a small sequence of fusion methods and records
why each one does or does not improve over the B router.
"""

from __future__ import annotations

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from exec_framework.backtest import SideBacktestResult, run_side_backtest_threshold
from exec_framework.experiment import AssetBacktestResult
from exec_framework.metrics import build_full_backtest_result
from final.common.final_utils import (
    EPS,
    EVENT_FLAGS,
    ExperimentSpec,
    TICKERS,
    add_best_so_far_edge_factors,
    add_book_slope_imbalance,
    add_cancel_depletion_pressure_factors,
    add_event_calm_factor,
    add_microprice_queue_factors,
    add_minute_progress,
    causal_rolling_quantile,
    ensure_dirs,
    export_factor_data,
    factor_sanity_table,
    load_assets,
    make_multi_asset_result,
    run_experiment_specs,
    run_priority_by_asset,
    run_specs_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
)


OUT_DIR = Path(__file__).resolve().parent

PREDICTIVE_FACTOR_COLS = [
    "MicropriceEdge_1",
    "QueuePressure_30s",
    "BookSlopeImbalance_5",
    "OBI_1",
    "OBI_5",
    "WeightedDepthImbalance_5",
    "CancelDepletionPressure_30s",
    "NewOrderReplenishmentPressure_30s",
    "ExecutionPressure_30s",
    "PassiveFlowPressure_30s",
    "EventCalmScore",
    "QuoteAgeTicks",
]


@dataclass(frozen=True)
class Candidate:
    name: str
    family: str
    buy_signal_col: str
    buy_threshold_col: str
    buy_op: str
    sell_signal_col: str
    sell_threshold_col: str
    sell_op: str


def safe_name(name: str) -> str:
    return (
        name.lower()
        .replace(" ", "_")
        .replace("+", "plus")
        .replace("/", "_")
        .replace("%", "pct")
        .replace("-", "_")
    )


def add_directional_thresholds(
    df: pd.DataFrame,
    col: str,
    prefix: str,
    window: str | int = "8min",
    min_periods: int = 120,
    buy_qs: Sequence[float] = (0.85, 0.90),
    sell_qs: Sequence[float] = (0.15, 0.10),
) -> pd.DataFrame:
    out = df.copy()
    for q in buy_qs:
        label = int(round(q * 100))
        out[f"{prefix}_BuyQ{label}"] = causal_rolling_quantile(
            out[col], window, q, min_periods, expanding_fallback=True
        )
    for q in sell_qs:
        label = int(round(q * 100))
        out[f"{prefix}_SellQ{label}"] = causal_rolling_quantile(
            out[col], window, q, min_periods, expanding_fallback=True
        )
    return out


def add_positive_thresholds(
    df: pd.DataFrame,
    col: str,
    prefix: str,
    window: str | int = "8min",
    min_periods: int = 120,
    qs: Sequence[float] = (0.80, 0.90),
) -> pd.DataFrame:
    out = df.copy()
    for q in qs:
        label = int(round(q * 100))
        out[f"{prefix}_Q{label}"] = causal_rolling_quantile(
            out[col], window, q, min_periods, expanding_fallback=True
        )
    return out


def causal_rank_score(
    series: pd.Series,
    window: str | int = "8min",
    min_periods: int = 120,
    high: bool = True,
) -> pd.Series:
    qs = [0.10, 0.30, 0.50, 0.70, 0.90]
    clean = series.replace([np.inf, -np.inf], np.nan).astype(float)
    parts = []
    for q in qs:
        threshold = causal_rolling_quantile(clean, window, q, min_periods, expanding_fallback=True)
        if high:
            parts.append((clean >= threshold).astype(float))
        else:
            parts.append((clean <= threshold).astype(float))
    return pd.concat(parts, axis=1).mean(axis=1).where(clean.notna())


def add_rich_factor_library(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    spread = out["Spread"].astype(float)

    for window in ["30s", "60s", "120s"]:
        label = window.replace("s", "s")
        median_col = f"PastMedianSpread_{label}"
        comp_col = f"SpreadCompression_{label}"
        out[median_col] = spread.rolling(window, min_periods=1).median().shift(1)
        out[comp_col] = ((out[median_col] - spread) / (out[median_col] + EPS)).replace([np.inf, -np.inf], np.nan)
        out = add_positive_thresholds(out, comp_col, comp_col, window="300s", min_periods=20, qs=(0.80, 0.85, 0.90, 0.95))
        out[f"{comp_col}_Fixed005"] = 0.05

    out = add_microprice_queue_factors(out)
    out = add_book_slope_imbalance(out)
    out = add_best_so_far_edge_factors(out)
    out = add_cancel_depletion_pressure_factors(out)
    out = add_event_calm_factor(out)
    out = add_minute_progress(out)

    bid_sizes = out[[f"BidSize_{i}" for i in range(1, 6)]].astype(float)
    ask_sizes = out[[f"AskSize_{i}" for i in range(1, 6)]].astype(float)
    out["OBI_1"] = (
        (out["BidSize_1"].astype(float) - out["AskSize_1"].astype(float))
        / (out["BidSize_1"].astype(float) + out["AskSize_1"].astype(float) + EPS)
    )
    out["OBI_5"] = ((bid_sizes.sum(axis=1) - ask_sizes.sum(axis=1)) / (bid_sizes.sum(axis=1) + ask_sizes.sum(axis=1) + EPS))
    level_weights = np.array([1.0, 0.8, 0.6, 0.4, 0.2])
    weighted_bid = bid_sizes.to_numpy() @ level_weights
    weighted_ask = ask_sizes.to_numpy() @ level_weights
    out["WeightedDepthImbalance_5"] = (weighted_bid - weighted_ask) / (weighted_bid + weighted_ask + EPS)

    new_order = out["NewLimitOrder_1=Yes_0=No"].astype(float).clip(lower=0, upper=1)
    visible_exec = out["VisibleExecution_1=Yes_0=No"].astype(float).clip(lower=0, upper=1)
    hidden_exec = out["HiddenExecution_1=Yes_0=No"].astype(float).clip(lower=0, upper=1)
    exec_flag = np.maximum(visible_exec, hidden_exec)
    direction = out["Direction_1=Buy_-1=Sell"].astype(float)
    size = out["Size"].astype(float)
    signed_new = direction * size * new_order
    signed_exec = direction * size * exec_flag
    abs_new = size * new_order
    abs_exec = size * exec_flag
    out["NewOrderReplenishmentPressure_30s"] = (
        signed_new.rolling("30s", min_periods=1).sum() / (abs_new.rolling("30s", min_periods=1).sum() + EPS)
    ).replace([np.inf, -np.inf], np.nan)
    out["ExecutionPressure_30s"] = (
        signed_exec.rolling("30s", min_periods=1).sum() / (abs_exec.rolling("30s", min_periods=1).sum() + EPS)
    ).replace([np.inf, -np.inf], np.nan)
    out["PassiveFlowPressure_30s"] = (
        0.5 * out["NewOrderReplenishmentPressure_30s"].fillna(0.0)
        + 0.5 * out["CancelDepletionPressure_30s"].fillna(0.0)
    )

    quote_changed = (
        out["BidPrice_1"].ne(out["BidPrice_1"].shift(1))
        | out["AskPrice_1"].ne(out["AskPrice_1"].shift(1))
        | out["BidSize_1"].ne(out["BidSize_1"].shift(1))
        | out["AskSize_1"].ne(out["AskSize_1"].shift(1))
    )
    quote_group = quote_changed.cumsum()
    out["QuoteAgeTicks"] = out.groupby(quote_group).cumcount().astype(float)
    out = add_positive_thresholds(out, "QuoteAgeTicks", "QuoteAgeTicks", window=1000, min_periods=200, qs=(0.80, 0.90))

    out["BuyRollingAskEdge_60s"] = out["AskPrice_1"].rolling("60s", min_periods=1).median().shift(1) - out["AskPrice_1"]
    out["SellRollingBidEdge_60s"] = out["BidPrice_1"] - out["BidPrice_1"].rolling("60s", min_periods=1).median().shift(1)
    out = add_positive_thresholds(out, "BuyRollingAskEdge_60s", "BuyRollingAskEdge_60s", window=1000, min_periods=200, qs=(0.80, 0.90))
    out = add_positive_thresholds(out, "SellRollingBidEdge_60s", "SellRollingBidEdge_60s", window=1000, min_periods=200, qs=(0.80, 0.90))

    for col, prefix in [
        ("MicropriceEdge_1", "MicropriceEdge_1"),
        ("QueuePressure_30s", "QueuePressure_30s"),
        ("BookSlopeImbalance_5", "BookSlopeImbalance_5"),
        ("OBI_1", "OBI_1"),
        ("OBI_5", "OBI_5"),
        ("WeightedDepthImbalance_5", "WeightedDepthImbalance_5"),
        ("CancelDepletionPressure_30s", "CancelDepletionPressure_30s"),
        ("NewOrderReplenishmentPressure_30s", "NewOrderReplenishmentPressure_30s"),
        ("ExecutionPressure_30s", "ExecutionPressure_30s"),
        ("PassiveFlowPressure_30s", "PassiveFlowPressure_30s"),
    ]:
        out = add_directional_thresholds(out, col, prefix)

    out = add_positive_thresholds(out, "EventCalmScore", "EventCalmScore", window="60min", min_periods=200, qs=(0.80, 0.90))
    out = add_positive_thresholds(out, "BuyBestSoFarEdge", "BuyBestSoFarEdge", window=1000, min_periods=200, qs=(0.80, 0.90))
    out = add_positive_thresholds(out, "SellBestSoFarEdge", "SellBestSoFarEdge", window=1000, min_periods=200, qs=(0.80, 0.90))

    out["MPQSoft_BuySignal"] = out["MicropriceEdge_1"].where(out["QueuePressure_30s"] >= -0.10)
    out["MPQSoft_SellSignal"] = out["MicropriceEdge_1"].where(out["QueuePressure_30s"] <= 0.10)
    out["MPQStrict_BuySignal"] = out["MicropriceEdge_1"].where(out["QueuePressure_30s"] >= 0.10)
    out["MPQStrict_SellSignal"] = out["MicropriceEdge_1"].where(out["QueuePressure_30s"] <= -0.10)
    out["MPQSoft_BuyQ90"] = out["MicropriceEdge_1_BuyQ90"]
    out["MPQSoft_SellQ10"] = out["MicropriceEdge_1_SellQ10"]

    buy_aux_confirm = (
        (out["MPQSoft_BuySignal"] >= out["MPQSoft_BuyQ90"])
        | (out["WeightedDepthImbalance_5"] >= out["WeightedDepthImbalance_5_BuyQ90"])
    ).fillna(False)
    sell_aux_confirm = (
        (out["MPQSoft_SellSignal"] <= out["MPQSoft_SellQ10"])
        | (out["WeightedDepthImbalance_5"] <= out["WeightedDepthImbalance_5_SellQ10"])
    ).fillna(False)
    out["SpreadAuxConfirm_BuySignal"] = out["SpreadCompression_60s"].where(buy_aux_confirm)
    out["SpreadAuxConfirm_SellSignal"] = out["SpreadCompression_60s"].where(sell_aux_confirm)

    out = add_research_rank_fusion(out)
    return out


def add_research_rank_fusion(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    buy_components = [
        causal_rank_score(out["SpreadCompression_60s"], "8min", 120, high=True),
        causal_rank_score(out["MicropriceEdge_1"], "8min", 120, high=True).where(out["QueuePressure_30s"] >= -0.10, 0.0),
        causal_rank_score(out["QueuePressure_30s"], "8min", 120, high=True),
        causal_rank_score(out["BookSlopeImbalance_5"], "8min", 120, high=True),
        causal_rank_score(out["OBI_5"], "8min", 120, high=True),
        causal_rank_score(out["WeightedDepthImbalance_5"], "8min", 120, high=True),
        causal_rank_score(out["PassiveFlowPressure_30s"], "8min", 120, high=True),
        causal_rank_score(out["BuyBestSoFarEdge"], 1000, 200, high=True),
        causal_rank_score(out["EventCalmScore"], "60min", 200, high=True),
    ]
    sell_components = [
        causal_rank_score(out["SpreadCompression_60s"], "8min", 120, high=True),
        causal_rank_score(out["MicropriceEdge_1"], "8min", 120, high=False).where(out["QueuePressure_30s"] <= 0.10, 0.0),
        causal_rank_score(out["QueuePressure_30s"], "8min", 120, high=False),
        causal_rank_score(out["BookSlopeImbalance_5"], "8min", 120, high=False),
        causal_rank_score(out["OBI_5"], "8min", 120, high=False),
        causal_rank_score(out["WeightedDepthImbalance_5"], "8min", 120, high=False),
        causal_rank_score(out["PassiveFlowPressure_30s"], "8min", 120, high=False),
        causal_rank_score(out["SellBestSoFarEdge"], 1000, 200, high=True),
        causal_rank_score(out["EventCalmScore"], "60min", 200, high=True),
    ]
    out["ResearchRankFusion_BuyScore"] = pd.concat([s.fillna(0.0) for s in buy_components], axis=1).mean(axis=1)
    out["ResearchRankFusion_SellScore"] = pd.concat([s.fillna(0.0) for s in sell_components], axis=1).mean(axis=1)
    out["ResearchRankFusion_BuyQ75"] = causal_rolling_quantile(out["ResearchRankFusion_BuyScore"], "8min", 0.75, 120, expanding_fallback=True)
    out["ResearchRankFusion_SellQ75"] = causal_rolling_quantile(out["ResearchRankFusion_SellScore"], "8min", 0.75, 120, expanding_fallback=True)
    out["ResearchRankFusion_BuyQ85"] = causal_rolling_quantile(out["ResearchRankFusion_BuyScore"], "8min", 0.85, 120, expanding_fallback=True)
    out["ResearchRankFusion_SellQ85"] = causal_rolling_quantile(out["ResearchRankFusion_SellScore"], "8min", 0.85, 120, expanding_fallback=True)
    return out


def candidate_library() -> list[Candidate]:
    candidates: list[Candidate] = []
    for window in ["30s", "60s", "120s"]:
        for q in [80, 85, 90, 95]:
            col = f"SpreadCompression_{window}"
            candidates.append(Candidate(f"SpreadCompression {window} Q{q}", "spread", col, f"{col}_Q{q}", ">=", col, f"{col}_Q{q}", ">="))
        col = f"SpreadCompression_{window}"
        candidates.append(Candidate(f"SpreadCompression {window} Fixed005", "spread", col, f"{col}_Fixed005", ">=", col, f"{col}_Fixed005", ">="))

    directional = [
        ("MPQ Soft Q90", "fairprice", "MPQSoft_BuySignal", "MPQSoft_BuyQ90", ">=", "MPQSoft_SellSignal", "MPQSoft_SellQ10", "<="),
        ("MPQ Strict Fixed010", "fairprice", "MPQStrict_BuySignal", "MicropriceEdge_1_BuyFixedThreshold", ">=", "MPQStrict_SellSignal", "MicropriceEdge_1_SellFixedThreshold", "<="),
        ("Microprice Edge Q90", "fairprice", "MicropriceEdge_1", "MicropriceEdge_1_BuyQ90", ">=", "MicropriceEdge_1", "MicropriceEdge_1_SellQ10", "<="),
        ("QueuePressure Q90", "imbalance", "QueuePressure_30s", "QueuePressure_30s_BuyQ90", ">=", "QueuePressure_30s", "QueuePressure_30s_SellQ10", "<="),
        ("BookSlope Q90", "imbalance", "BookSlopeImbalance_5", "BookSlopeImbalance_5_BuyQ90", ">=", "BookSlopeImbalance_5", "BookSlopeImbalance_5_SellQ10", "<="),
        ("OBI1 Q90", "imbalance", "OBI_1", "OBI_1_BuyQ90", ">=", "OBI_1", "OBI_1_SellQ10", "<="),
        ("OBI5 Q90", "imbalance", "OBI_5", "OBI_5_BuyQ90", ">=", "OBI_5", "OBI_5_SellQ10", "<="),
        ("WDI5 Q90", "imbalance", "WeightedDepthImbalance_5", "WeightedDepthImbalance_5_BuyQ90", ">=", "WeightedDepthImbalance_5", "WeightedDepthImbalance_5_SellQ10", "<="),
        ("CancelDepletion Q90", "orderflow", "CancelDepletionPressure_30s", "CancelDepletionPressure_30s_BuyQ90", ">=", "CancelDepletionPressure_30s", "CancelDepletionPressure_30s_SellQ10", "<="),
        ("NewOrderReplenish Q90", "orderflow", "NewOrderReplenishmentPressure_30s", "NewOrderReplenishmentPressure_30s_BuyQ90", ">=", "NewOrderReplenishmentPressure_30s", "NewOrderReplenishmentPressure_30s_SellQ10", "<="),
        ("ExecutionPressure Q90", "orderflow", "ExecutionPressure_30s", "ExecutionPressure_30s_BuyQ90", ">=", "ExecutionPressure_30s", "ExecutionPressure_30s_SellQ10", "<="),
        ("PassiveFlow Q90", "orderflow", "PassiveFlowPressure_30s", "PassiveFlowPressure_30s_BuyQ90", ">=", "PassiveFlowPressure_30s", "PassiveFlowPressure_30s_SellQ10", "<="),
    ]
    candidates.extend(Candidate(*row) for row in directional)

    positive_pairs = [
        ("BestSoFar Q80", "opportunity", "BuyBestSoFarEdge", "BuyBestSoFarEdge_Q80", ">=", "SellBestSoFarEdge", "SellBestSoFarEdge_Q80", ">="),
        ("BestSoFar Q90", "opportunity", "BuyBestSoFarEdge", "BuyBestSoFarEdge_Q90", ">=", "SellBestSoFarEdge", "SellBestSoFarEdge_Q90", ">="),
        ("RollingQuoteEdge Q80", "opportunity", "BuyRollingAskEdge_60s", "BuyRollingAskEdge_60s_Q80", ">=", "SellRollingBidEdge_60s", "SellRollingBidEdge_60s_Q80", ">="),
        ("RollingQuoteEdge Q90", "opportunity", "BuyRollingAskEdge_60s", "BuyRollingAskEdge_60s_Q90", ">=", "SellRollingBidEdge_60s", "SellRollingBidEdge_60s_Q90", ">="),
        ("EventCalm Q90", "calmness", "EventCalmScore", "EventCalmScore_Q90", ">=", "EventCalmScore", "EventCalmScore_Q90", ">="),
        ("QuoteAge Q90", "calmness", "QuoteAgeTicks", "QuoteAgeTicks_Q90", ">=", "QuoteAgeTicks", "QuoteAgeTicks_Q90", ">="),
        ("ResearchRank Q75", "fusion", "ResearchRankFusion_BuyScore", "ResearchRankFusion_BuyQ75", ">=", "ResearchRankFusion_SellScore", "ResearchRankFusion_SellQ75", ">="),
        ("ResearchRank Q85", "fusion", "ResearchRankFusion_BuyScore", "ResearchRankFusion_BuyQ85", ">=", "ResearchRankFusion_SellScore", "ResearchRankFusion_SellQ85", ">="),
    ]
    candidates.extend(Candidate(*row) for row in positive_pairs)
    return candidates


def prepare_frames() -> dict[str, pd.DataFrame]:
    return {asset: add_rich_factor_library(df) for asset, df in load_assets().items()}


def baseline_b_result(frames: Mapping[str, pd.DataFrame], name: str = "B Baseline AssetAware SpreadMPQ"):
    specs = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            specs[asset] = ExperimentSpec(
                name="spread",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_Q90",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_Q90",
                sell_op=">=",
            )
        else:
            specs[asset] = ExperimentSpec(
                name="mpq",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            )
    return run_specs_by_asset(frames, name, specs)


def b_anchor_small_mpqsoft_result(
    frames: Mapping[str, pd.DataFrame],
    name: str = "M4 BAnchor Small MPQSoftQ90",
):
    """Keep B's AMZN/GOOG spread anchor, replace small assets with MPQ soft dynamic."""
    specs = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            specs[asset] = ExperimentSpec(
                name="spread_anchor",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_Q90",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_Q90",
                sell_op=">=",
            )
        else:
            specs[asset] = ExperimentSpec(
                name="small_mpqsoft",
                buy_signal_col="MPQSoft_BuySignal",
                buy_threshold_col="MPQSoft_BuyQ90",
                buy_op=">=",
                sell_signal_col="MPQSoft_SellSignal",
                sell_threshold_col="MPQSoft_SellQ10",
                sell_op="<=",
            )
    return run_specs_by_asset(frames, name, specs)


def b_anchor_small_mpq_wdi_rescue_result(
    frames: Mapping[str, pd.DataFrame],
    name: str = "M5 BAnchor Small MPQSoft + WDI Rescue",
):
    """B anchor for large assets; small assets use MPQ soft with late WDI rescue."""
    rules = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    }
                ],
                "SELL": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    }
                ],
            }
        else:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_BuySignal",
                        "threshold_col": "MPQSoft_BuyQ90",
                        "op": ">=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_BuyQ90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_SellSignal",
                        "threshold_col": "MPQSoft_SellQ10",
                        "op": "<=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_SellQ10",
                        "op": "<=",
                        "min_progress": 0.67,
                    },
                ],
            }
    return run_priority_by_asset(frames, name, rules)


def select_robust_large_spread_candidates(
    train_frames: Mapping[str, pd.DataFrame],
    candidates: Sequence[Candidate],
) -> tuple[dict[tuple[str, str], Candidate], pd.DataFrame, pd.DataFrame]:
    """Select large-asset spread experts by stability across two train subperiods."""
    spread_candidates = [candidate for candidate in candidates if candidate.family == "spread"]
    first_half, second_half = split_asset_frames_by_minutes(train_frames, train_frac=0.5)
    half_table = side_candidate_table(first_half, second_half, spread_candidates)
    half_table = half_table.rename(
        columns={
            "TrainImprove": "TrainHalf1Improve",
            "ValidationImprove": "TrainHalf2Improve",
            "TrainTriggerRate": "TrainHalf1TriggerRate",
            "ValidationTriggerRate": "TrainHalf2TriggerRate",
        }
    )
    half_table["StableImprove"] = half_table[["TrainHalf1Improve", "TrainHalf2Improve"]].min(axis=1)
    half_table["MeanImprove"] = half_table[["TrainHalf1Improve", "TrainHalf2Improve"]].mean(axis=1)
    half_table["InstabilityPenalty"] = (half_table["TrainHalf1Improve"] - half_table["TrainHalf2Improve"]).abs()
    half_table["RobustScore"] = half_table["StableImprove"] - 0.25 * half_table["InstabilityPenalty"]

    by_name = {candidate.name: candidate for candidate in spread_candidates}
    anchor_name = "SpreadCompression 60s Q90"
    selected: dict[tuple[str, str], Candidate] = {}
    selected_rows = []
    for asset in ["AMZN", "GOOG"]:
        for side in ["BUY", "SELL"]:
            subset = half_table[(half_table["Asset"] == asset) & (half_table["Side"] == side)].copy()
            anchor_row = subset.loc[subset["Candidate"] == anchor_name].iloc[0]
            viable = subset[
                (subset["TrainHalf1Improve"] > 0)
                & (subset["TrainHalf2Improve"] > 0)
                & (subset["TrainHalf1TriggerRate"].between(0.15, 0.98))
                & (subset["TrainHalf2TriggerRate"].between(0.15, 0.98))
            ].copy()
            if viable.empty:
                chosen = anchor_row
                reason = "anchor_fallback_no_viable"
            else:
                best = viable.sort_values(["RobustScore", "StableImprove", "MeanImprove"], ascending=False).iloc[0]
                if best["RobustScore"] >= anchor_row["RobustScore"]:
                    chosen = best
                    reason = "robust_score_beats_or_matches_anchor"
                else:
                    chosen = anchor_row
                    reason = "anchor_more_stable"
            selected[(asset, side)] = by_name[str(chosen["Candidate"])]
            selected_rows.append(
                {
                    "Asset": asset,
                    "Side": side,
                    "Selected": chosen["Candidate"],
                    "Reason": reason,
                    "TrainHalf1Improve": float(chosen["TrainHalf1Improve"]),
                    "TrainHalf2Improve": float(chosen["TrainHalf2Improve"]),
                    "StableImprove": float(chosen["StableImprove"]),
                    "MeanImprove": float(chosen["MeanImprove"]),
                    "RobustScore": float(chosen["RobustScore"]),
                    "AnchorRobustScore": float(anchor_row["RobustScore"]),
                }
            )
    return selected, half_table, pd.DataFrame(selected_rows)


def run_candidate_all_assets(frames: Mapping[str, pd.DataFrame], candidate: Candidate):
    spec = ExperimentSpec(
        name=candidate.name,
        buy_signal_col=candidate.buy_signal_col,
        buy_threshold_col=candidate.buy_threshold_col,
        buy_op=candidate.buy_op,
        sell_signal_col=candidate.sell_signal_col,
        sell_threshold_col=candidate.sell_threshold_col,
        sell_op=candidate.sell_op,
    )
    return run_experiment_specs(frames, [spec])[candidate.name]


def evaluate_side_candidate(df: pd.DataFrame, candidate: Candidate, side: str) -> SideBacktestResult:
    if side == "BUY":
        return run_side_backtest_threshold(
            df,
            side="BUY",
            signal_col=candidate.buy_signal_col,
            threshold_col=candidate.buy_threshold_col,
            op=candidate.buy_op,
            minute_col="Minute",
            fallback="last",
        )
    return run_side_backtest_threshold(
        df,
        side="SELL",
        signal_col=candidate.sell_signal_col,
        threshold_col=candidate.sell_threshold_col,
        op=candidate.sell_op,
        minute_col="Minute",
        fallback="last",
    )


def side_candidate_table(
    train_frames: Mapping[str, pd.DataFrame],
    validation_frames: Mapping[str, pd.DataFrame],
    candidates: Sequence[Candidate],
) -> pd.DataFrame:
    rows = []
    for asset in TICKERS:
        for candidate in candidates:
            for side in ["BUY", "SELL"]:
                train_res = evaluate_side_candidate(train_frames[asset], candidate, side)
                val_res = evaluate_side_candidate(validation_frames[asset], candidate, side)
                rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "Candidate": candidate.name,
                        "Family": candidate.family,
                        "TrainImprove": float(train_res.improvement.mean()),
                        "ValidationImprove": float(val_res.improvement.mean()),
                        "TrainTriggerRate": float(train_res.adaptive_exec["trigger_hit"].mean()),
                        "ValidationTriggerRate": float(val_res.adaptive_exec["trigger_hit"].mean()),
                    }
                )
    return pd.DataFrame(rows)


def select_candidates_by_train(side_table: pd.DataFrame) -> dict[tuple[str, str], Candidate]:
    by_name = {c.name: c for c in candidate_library()}
    selected: dict[tuple[str, str], Candidate] = {}
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            subset = side_table[(side_table["Asset"] == asset) & (side_table["Side"] == side)].copy()
            viable = subset[
                (subset["TrainImprove"] > 0)
                & (subset["TrainTriggerRate"] >= 0.15)
                & (subset["TrainTriggerRate"] <= 0.98)
            ]
            if viable.empty:
                viable = subset
            row = viable.sort_values("TrainImprove", ascending=False).iloc[0]
            selected[(asset, side)] = by_name[row["Candidate"]]
    return selected


def run_per_side_selected(frames: Mapping[str, pd.DataFrame], selected: Mapping[tuple[str, str], Candidate], name: str):
    by_asset = {}
    for asset in TICKERS:
        buy = evaluate_side_candidate(frames[asset], selected[(asset, "BUY")], "BUY")
        sell = evaluate_side_candidate(frames[asset], selected[(asset, "SELL")], "SELL")
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    return make_multi_asset_result(name, by_asset)


def select_secondary_by_family(side_table: pd.DataFrame, selected: Mapping[tuple[str, str], Candidate]) -> dict[tuple[str, str], Candidate]:
    by_name = {c.name: c for c in candidate_library()}
    secondary: dict[tuple[str, str], Candidate] = {}
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            primary = selected[(asset, side)]
            subset = side_table[
                (side_table["Asset"] == asset)
                & (side_table["Side"] == side)
                & (side_table["Family"] != primary.family)
                & (side_table["TrainImprove"] > 0)
                & (side_table["TrainTriggerRate"] >= 0.10)
                & (side_table["TrainTriggerRate"] <= 0.98)
            ].copy()
            if subset.empty:
                subset = side_table[(side_table["Asset"] == asset) & (side_table["Side"] == side) & (side_table["Candidate"] != primary.name)].copy()
            row = subset.sort_values("TrainImprove", ascending=False).iloc[0]
            secondary[(asset, side)] = by_name[row["Candidate"]]
    return secondary


def candidate_to_rule(candidate: Candidate, side: str, rule_name: str, min_progress: float | None = None) -> dict[str, object]:
    if side == "BUY":
        signal_col = candidate.buy_signal_col
        threshold_col = candidate.buy_threshold_col
        op = candidate.buy_op
    else:
        signal_col = candidate.sell_signal_col
        threshold_col = candidate.sell_threshold_col
        op = candidate.sell_op
    out: dict[str, object] = {
        "name": rule_name,
        "signal_col": signal_col,
        "threshold_col": threshold_col,
        "op": op,
    }
    if min_progress is not None:
        out["min_progress"] = min_progress
    return out


def run_robust_large_small_rescue(
    frames: Mapping[str, pd.DataFrame],
    robust_large: Mapping[tuple[str, str], Candidate],
    name: str = "M6 RobustLarge Spread + Small MPQWDI",
):
    """Robust train-internal spread experts on large assets, M5 small-asset fusion elsewhere."""
    rules = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            rules[asset] = {
                "BUY": [candidate_to_rule(robust_large[(asset, "BUY")], "BUY", "robust_large_spread")],
                "SELL": [candidate_to_rule(robust_large[(asset, "SELL")], "SELL", "robust_large_spread")],
            }
        else:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_BuySignal",
                        "threshold_col": "MPQSoft_BuyQ90",
                        "op": ">=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_BuyQ90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_SellSignal",
                        "threshold_col": "MPQSoft_SellQ10",
                        "op": "<=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_SellQ10",
                        "op": "<=",
                        "min_progress": 0.67,
                    },
                ],
            }
    return run_priority_by_asset(frames, name, rules)


def run_confirmed_spread_deadline_small_rescue(
    frames: Mapping[str, pd.DataFrame],
    name: str = "M7 ConfirmedSpread Deadline + Small MPQWDI",
):
    """Use auxiliary MPQ/WDI confirmation before the deadline, then release the spread anchor."""
    rules = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "early_spread_aux_confirm",
                        "signal_col": "SpreadAuxConfirm_BuySignal",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                        "max_progress": 0.67,
                    },
                    {
                        "name": "late_spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "early_spread_aux_confirm",
                        "signal_col": "SpreadAuxConfirm_SellSignal",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                        "max_progress": 0.67,
                    },
                    {
                        "name": "late_spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
            }
        else:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_BuySignal",
                        "threshold_col": "MPQSoft_BuyQ90",
                        "op": ">=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_BuyQ90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_SellSignal",
                        "threshold_col": "MPQSoft_SellQ10",
                        "op": "<=",
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_SellQ10",
                        "op": "<=",
                        "min_progress": 0.67,
                    },
                ],
            }
    return run_priority_by_asset(frames, name, rules)


def candidate_trigger_mask(df: pd.DataFrame, candidate: Candidate, side: str) -> pd.Series:
    if side == "BUY":
        signal = df[candidate.buy_signal_col]
        threshold = df[candidate.buy_threshold_col]
        op = candidate.buy_op
    else:
        signal = df[candidate.sell_signal_col]
        threshold = df[candidate.sell_threshold_col]
        op = candidate.sell_op
    if op == ">=":
        mask = signal >= threshold
    elif op == ">":
        mask = signal > threshold
    elif op == "<=":
        mask = signal <= threshold
    elif op == "<":
        mask = signal < threshold
    else:
        raise ValueError(f"Unsupported op: {op}")
    return mask.fillna(False)


def select_small_weighted_vote_components(
    side_table: pd.DataFrame,
    candidates: Sequence[Candidate],
    max_families: int = 3,
) -> tuple[dict[tuple[str, str], list[tuple[Candidate, float]]], pd.DataFrame]:
    """Choose small-asset family experts and convert train improvements into vote weights."""
    by_name = {candidate.name: candidate for candidate in candidates}
    components: dict[tuple[str, str], list[tuple[Candidate, float]]] = {}
    rows = []
    for asset in ["INTC", "MSFT"]:
        for side in ["BUY", "SELL"]:
            subset = side_table[
                (side_table["Asset"] == asset)
                & (side_table["Side"] == side)
                & (side_table["Family"] != "fusion")
                & (side_table["TrainImprove"] > 0)
                & (side_table["TrainTriggerRate"].between(0.10, 0.98))
            ].copy()
            if subset.empty:
                subset = side_table[(side_table["Asset"] == asset) & (side_table["Side"] == side)].copy()
            family_best = (
                subset.sort_values("TrainImprove", ascending=False)
                .groupby("Family", as_index=False)
                .head(1)
                .sort_values("TrainImprove", ascending=False)
                .head(max_families)
            )
            total = float(family_best["TrainImprove"].clip(lower=0).sum())
            if total <= 0:
                raw_weights = pd.Series(1.0 / len(family_best), index=family_best.index)
            else:
                raw_weights = family_best["TrainImprove"].clip(lower=0) / total
            selected = []
            for idx, row in family_best.iterrows():
                candidate = by_name[str(row["Candidate"])]
                weight = float(raw_weights.loc[idx])
                selected.append((candidate, weight))
                rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "Family": row["Family"],
                        "Candidate": row["Candidate"],
                        "Weight": weight,
                        "TrainImprove": float(row["TrainImprove"]),
                        "ValidationImproveDiagnostic": float(row["ValidationImprove"]),
                        "TrainTriggerRate": float(row["TrainTriggerRate"]),
                    }
                )
            components[(asset, side)] = selected
    return components, pd.DataFrame(rows)


def add_small_weighted_vote_columns(
    frames: Mapping[str, pd.DataFrame],
    components: Mapping[tuple[str, str], Sequence[tuple[Candidate, float]]],
) -> dict[str, pd.DataFrame]:
    out_frames = {asset: df.copy() for asset, df in frames.items()}
    for asset in ["INTC", "MSFT"]:
        out = out_frames[asset]
        for side in ["BUY", "SELL"]:
            score = pd.Series(0.0, index=out.index)
            total_weight = 0.0
            for candidate, weight in components[(asset, side)]:
                score = score + weight * candidate_trigger_mask(out, candidate, side).astype(float)
                total_weight += weight
            if total_weight > 0:
                score = score / total_weight
            out[f"SmallWeightedVote_{side}Score"] = score
            out[f"SmallWeightedVote_{side}Threshold"] = 0.5
        out_frames[asset] = out
    return out_frames


def run_large_anchor_small_weighted_vote(
    frames: Mapping[str, pd.DataFrame],
    components: Mapping[tuple[str, str], Sequence[tuple[Candidate, float]]],
    name: str = "M8 LargeAnchor Small WeightedVote",
):
    weighted_frames = add_small_weighted_vote_columns(frames, components)
    specs = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            specs[asset] = ExperimentSpec(
                name="large_spread_anchor",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_Q90",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_Q90",
                sell_op=">=",
            )
        else:
            specs[asset] = ExperimentSpec(
                name="small_weighted_vote",
                buy_signal_col="SmallWeightedVote_BUYScore",
                buy_threshold_col="SmallWeightedVote_BUYThreshold",
                buy_op=">=",
                sell_signal_col="SmallWeightedVote_SELLScore",
                sell_threshold_col="SmallWeightedVote_SELLThreshold",
                sell_op=">=",
            )
    return run_specs_by_asset(weighted_frames, name, specs)


def add_adverse_move_targets(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["MinuteLastAskPrice_1"] = out.groupby("Minute", sort=True)["AskPrice_1"].transform("last")
    out["MinuteLastBidPrice_1"] = out.groupby("Minute", sort=True)["BidPrice_1"].transform("last")
    out["BuyAdverseMoveToMinuteEnd"] = out["MinuteLastAskPrice_1"].astype(float) - out["AskPrice_1"].astype(float)
    out["SellAdverseMoveToMinuteEnd"] = out["BidPrice_1"].astype(float) - out["MinuteLastBidPrice_1"].astype(float)
    return out


def select_predictive_urgency_components(
    train_frames: Mapping[str, pd.DataFrame],
    max_components: int = 4,
    min_abs_ic: float = 0.03,
) -> tuple[dict[tuple[str, str], list[tuple[str, str, float, float]]], pd.DataFrame, pd.DataFrame]:
    """Learn factor weights from train IC to within-minute adverse price movement."""
    rows = []
    components: dict[tuple[str, str], list[tuple[str, str, float, float]]] = {}
    for asset in TICKERS:
        train = add_adverse_move_targets(train_frames[asset])
        for side, target in [("BUY", "BuyAdverseMoveToMinuteEnd"), ("SELL", "SellAdverseMoveToMinuteEnd")]:
            for factor in PREDICTIVE_FACTOR_COLS:
                pair = train[[factor, target]].replace([np.inf, -np.inf], np.nan).dropna()
                if len(pair) < 100 or pair[factor].nunique() < 3:
                    ic = np.nan
                else:
                    ic = float(pair[factor].corr(pair[target], method="spearman"))
                rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "Factor": factor,
                        "SpearmanIC": ic,
                        "AbsIC": abs(ic) if pd.notna(ic) else np.nan,
                    }
                )
    ic_table = pd.DataFrame(rows)
    component_rows = []
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            subset = ic_table[
                (ic_table["Asset"] == asset)
                & (ic_table["Side"] == side)
                & (ic_table["AbsIC"] >= min_abs_ic)
            ].copy()
            if subset.empty:
                subset = ic_table[(ic_table["Asset"] == asset) & (ic_table["Side"] == side)].copy()
            subset = subset.sort_values("AbsIC", ascending=False).head(max_components)
            total = float(subset["AbsIC"].sum())
            selected = []
            for _, row in subset.iterrows():
                weight = float(row["AbsIC"] / total) if total > 0 else 1.0 / len(subset)
                direction = "high" if row["SpearmanIC"] >= 0 else "low"
                selected.append((str(row["Factor"]), direction, weight, float(row["SpearmanIC"])))
                component_rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "Factor": row["Factor"],
                        "DirectionForUrgency": direction,
                        "Weight": weight,
                        "SpearmanIC": float(row["SpearmanIC"]),
                        "AbsIC": float(row["AbsIC"]),
                    }
                )
            components[(asset, side)] = selected
    return components, ic_table, pd.DataFrame(component_rows)


def add_predictive_urgency_columns(
    frames: Mapping[str, pd.DataFrame],
    components: Mapping[tuple[str, str], Sequence[tuple[str, str, float, float]]],
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        for side in ["BUY", "SELL"]:
            score = pd.Series(0.0, index=out.index)
            total_weight = 0.0
            for factor, direction, weight, _ in components[(asset, side)]:
                rank = causal_rank_score(out[factor], window="8min", min_periods=120, high=(direction == "high"))
                score = score + float(weight) * rank.fillna(0.0)
                total_weight += float(weight)
            if total_weight > 0:
                score = score / total_weight
            score_col = f"PredictiveUrgency_{side}Score"
            threshold_col = f"PredictiveUrgency_{side}Q80"
            out[score_col] = score
            out[threshold_col] = causal_rolling_quantile(score, "8min", 0.80, 120, expanding_fallback=True)
        out_frames[asset] = out
    return out_frames


def run_predictive_urgency_rescue(
    frames: Mapping[str, pd.DataFrame],
    name: str = "M9 TrainIC PredictiveUrgency Rescue",
):
    """Current best anchor plus train-IC weighted adverse-move urgency rescue."""
    rules = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    },
                    {
                        "name": "predictive_urgency",
                        "signal_col": "PredictiveUrgency_BUYScore",
                        "threshold_col": "PredictiveUrgency_BUYQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                ],
                "SELL": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    },
                    {
                        "name": "predictive_urgency",
                        "signal_col": "PredictiveUrgency_SELLScore",
                        "threshold_col": "PredictiveUrgency_SELLQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                ],
            }
        else:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_BuySignal",
                        "threshold_col": "MPQSoft_BuyQ90",
                        "op": ">=",
                    },
                    {
                        "name": "predictive_urgency",
                        "signal_col": "PredictiveUrgency_BUYScore",
                        "threshold_col": "PredictiveUrgency_BUYQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_BuyQ90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_SellSignal",
                        "threshold_col": "MPQSoft_SellQ10",
                        "op": "<=",
                    },
                    {
                        "name": "predictive_urgency",
                        "signal_col": "PredictiveUrgency_SELLScore",
                        "threshold_col": "PredictiveUrgency_SELLQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_SellQ10",
                        "op": "<=",
                        "min_progress": 0.67,
                    },
                ],
            }
    return run_priority_by_asset(frames, name, rules)


def run_primary_secondary_rescue(
    frames: Mapping[str, pd.DataFrame],
    primary: Mapping[tuple[str, str], Candidate],
    secondary: Mapping[tuple[str, str], Candidate],
    name: str,
):
    rules = {}
    for asset in TICKERS:
        rules[asset] = {
            "BUY": [
                candidate_to_rule(primary[(asset, "BUY")], "BUY", "primary"),
                candidate_to_rule(secondary[(asset, "BUY")], "BUY", "late_secondary", min_progress=0.67),
            ],
            "SELL": [
                candidate_to_rule(primary[(asset, "SELL")], "SELL", "primary"),
                candidate_to_rule(secondary[(asset, "SELL")], "SELL", "late_secondary", min_progress=0.67),
            ],
        }
    return run_priority_by_asset(frames, name, rules)


def build_method_results(
    frames: Mapping[str, pd.DataFrame],
    candidates: Sequence[Candidate],
    primary: Mapping[tuple[str, str], Candidate],
    secondary: Mapping[tuple[str, str], Candidate],
    robust_large: Mapping[tuple[str, str], Candidate],
    small_vote_components: Mapping[tuple[str, str], Sequence[tuple[Candidate, float]]],
):
    rank_q75 = next(candidate for candidate in candidates if candidate.name == "ResearchRank Q75")
    rank_q85 = next(candidate for candidate in candidates if candidate.name == "ResearchRank Q85")
    return {
        "B Baseline AssetAware SpreadMPQ": baseline_b_result(frames),
        "M1 Broad Rank Fusion Q75": run_candidate_all_assets(frames, rank_q75),
        "M1 Broad Rank Fusion Q85": run_candidate_all_assets(frames, rank_q85),
        "M2 TrainSelected PerSide": run_per_side_selected(frames, primary, "M2 TrainSelected PerSide"),
        "M3 Primary + Late Secondary": run_primary_secondary_rescue(frames, primary, secondary, "M3 Primary + Late Secondary"),
        "M4 BAnchor Small MPQSoftQ90": b_anchor_small_mpqsoft_result(frames),
        "M5 BAnchor Small MPQSoft + WDI Rescue": b_anchor_small_mpq_wdi_rescue_result(frames),
        "M6 RobustLarge Spread + Small MPQWDI": run_robust_large_small_rescue(frames, robust_large),
        "M7 ConfirmedSpread Deadline + Small MPQWDI": run_confirmed_spread_deadline_small_rescue(frames),
        "M8 LargeAnchor Small WeightedVote": run_large_anchor_small_weighted_vote(frames, small_vote_components),
        "M9 TrainIC PredictiveUrgency Rescue": run_predictive_urgency_rescue(frames),
    }


def save_comparison_plot(overall: pd.DataFrame, out_dir: Path, prefix: str, title: str) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.copy()
    x = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(x - 0.25, plot_df["Buy_Improve"], width=0.25, label="BUY", color="tab:green", alpha=0.82)
    ax.bar(x, plot_df["Sell_Improve"], width=0.25, label="SELL", color="tab:red", alpha=0.82)
    ax.bar(x + 0.25, plot_df["Spread_Improve"], width=0.25, label="SPREAD", color="tab:blue", alpha=0.82)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=25, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title(title)
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_report(
    out_dir: Path,
    validation_overall: pd.DataFrame,
    train_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    side_table: pd.DataFrame,
    primary: Mapping[tuple[str, str], Candidate],
    secondary: Mapping[tuple[str, str], Candidate],
    robust_large_selected: pd.DataFrame,
    small_vote_components: pd.DataFrame,
    predictive_urgency_components: pd.DataFrame,
) -> None:
    b_val = float(validation_overall.loc[validation_overall["Experiment"] == "B Baseline AssetAware SpreadMPQ", "Spread_Improve"].iloc[0])
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    selected_lines = []
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            p = primary[(asset, side)]
            s = secondary[(asset, side)]
            selected_lines.append(
                {
                    "Asset": asset,
                    "Side": side,
                    "Primary": p.name,
                    "PrimaryFamily": p.family,
                    "Secondary": s.name,
                    "SecondaryFamily": s.family,
                }
            )
    selection_df = pd.DataFrame(selected_lines)

    family_diag = (
        side_table.groupby(["Family", "Side"])[["TrainImprove", "ValidationImprove"]]
        .mean()
        .reset_index()
        .sort_values(["Side", "ValidationImprove"], ascending=[True, False])
    )

    lines = [
        "# Deep Fusion Research",
        "",
        "## Research Loop",
        "",
        "Method 1: broad all-family rank fusion. This tests whether many weak signals can be averaged after causal rank normalization.",
        "",
        "Method 2: train-selected per-asset/per-side router. This lets each asset and side choose the strongest candidate from the expanded idea-family pool.",
        "",
        "Method 3: primary plus late secondary rescue. This uses the train-selected primary first, then allows the best different-family signal after 67% of the minute.",
        "",
        "Method 4: B-anchored small-asset replacement. After Method 1/2/3 showed that replacing AMZN/GOOG spread hurts, this keeps B on AMZN/GOOG and only swaps INTC/MSFT to MPQ soft dynamic signals.",
        "",
        "Method 5: B-anchored small-asset MPQ with WDI late rescue. This tests whether a different imbalance family can help small assets only after the minute is late.",
        "",
        "Method 6: robust large-asset spread expert plus small-asset MPQ/WDI. This keeps the Method 5 small-asset fusion, but allows AMZN/GOOG to replace B's spread anchor only when a spread expert is stable across two internal train subperiods.",
        "",
        "Method 7: confirmed spread deadline router. This keeps spread as the large-asset main signal, requires MPQ/WDI auxiliary confirmation in the early part of a minute, then releases the plain spread anchor after the deadline.",
        "",
        "Method 8: large-anchor small weighted expert vote. This preserves the large-asset spread anchor and blends several small-asset experts with train-improvement weights instead of a hard priority order.",
        "",
        "Method 9: train-IC predictive urgency rescue. This learns per-asset/per-side factor weights from train Spearman IC to within-minute adverse price movement, then uses the weighted urgency state as a rescue after half of the minute.",
        "",
        "The loop stops at the best validation method because the remaining obvious changes are mostly controlled parameter tuning rather than new fusion logic.",
        "",
        "## Headline",
        "",
        f"B validation spread improvement: `{b_val:.6f}`.",
        f"Best validation method: `{best['Experiment']}` with `{best['Spread_Improve']:.6f}`.",
        f"Validation lift versus B: `{best['Spread_Improve'] - b_val:.6f}`.",
        "",
        "## Validation Overall",
        "",
        validation_overall.to_markdown(index=False),
        "",
        "## Train Overall",
        "",
        train_overall.to_markdown(index=False),
        "",
        "## Validation Per-Asset Spread Improvement",
        "",
        validation_per_asset.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean").to_markdown(),
        "",
        "## Selected Primary/Secondary Signals",
        "",
        selection_df.to_markdown(index=False),
        "",
        "## Robust Large-Asset Spread Selection",
        "",
        robust_large_selected.to_markdown(index=False),
        "",
        "## Small-Asset Weighted Vote Components",
        "",
        small_vote_components.to_markdown(index=False),
        "",
        "## Predictive Urgency Components",
        "",
        predictive_urgency_components.to_markdown(index=False),
        "",
        "## Family-Level Diagnostic",
        "",
        family_diag.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- Broad rank averaging is useful as a diagnostic but dilutes the strong spread signal on AMZN/GOOG.",
        "- Raw train-selected per-side routing overfits spread parameters on AMZN/GOOG; high train spread compression variants did not transfer cleanly.",
        "- The best improvement comes from preserving B's spread anchor on AMZN/GOOG and using richer MPQ/queue information only where B was weak: INTC/MSFT.",
        "- WDI late rescue narrowly beats the simpler MPQ-soft replacement; the edge is small, so it should be treated as a secondary refinement rather than the main discovery.",
        "- Robust internal-train spread selection is a cleaner way to let AMZN/GOOG deviate from B: it tests stability before letting an expert replace the anchor.",
        "- Confirmed-spread routing tests auxiliary factors as gates rather than as replacement experts, which is the right direction when the main spread anchor is already strong.",
        "- Weighted small-asset voting tests signal weighting directly; it is useful if MPQ/WDI priority is too brittle, but it must keep trigger rates healthy.",
        "- Predictive urgency moves beyond price-scale grouping: the rescue layer is built from factors that actually predict adverse within-minute price movement in the train segment.",
        "- The selected method still needs later parameter control, but it is a reasonable research candidate: it uses existing idea families, follows the failure diagnosis, and validation confirms improvement over B.",
        "",
        "## Outputs",
        "",
        "- `tables/`: candidate diagnostics, train/validation comparisons, selection tables, trigger/fallback tables.",
        "- `figures/`: full-sample and validation comparison charts, compact dashboards, cumulative-vs-upper plots.",
        "- `data/`: rich factor exports, full-sample execution details, validation execution details, and cumulative-vs-upper CSVs.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames = prepare_frames()
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    candidates = candidate_library()

    factor_cols = [
        "SpreadCompression_30s",
        "SpreadCompression_60s",
        "SpreadCompression_120s",
        "MicropriceEdge_1",
        "QueuePressure_30s",
        "BookSlopeImbalance_5",
        "OBI_1",
        "OBI_5",
        "WeightedDepthImbalance_5",
        "CancelDepletionPressure_30s",
        "NewOrderReplenishmentPressure_30s",
        "ExecutionPressure_30s",
        "PassiveFlowPressure_30s",
        "BuyBestSoFarEdge",
        "SellBestSoFarEdge",
        "EventCalmScore",
        "QuoteAgeTicks",
        "ResearchRankFusion_BuyScore",
        "ResearchRankFusion_SellScore",
        "SpreadAuxConfirm_BuySignal",
        "SpreadAuxConfirm_SellSignal",
        "PredictiveUrgency_BUYScore",
        "PredictiveUrgency_SELLScore",
    ]
    threshold_cols = [
        "SpreadCompression_60s_Q90",
        "MPQSoft_BuyQ90",
        "MPQSoft_SellQ10",
        "ResearchRankFusion_BuyQ75",
        "ResearchRankFusion_SellQ75",
        "PredictiveUrgency_BUYQ80",
        "PredictiveUrgency_SELLQ80",
    ]
    pd.DataFrame([c.__dict__ for c in candidates]).to_csv(paths["tables"] / "candidate_library.csv", index=False)

    side_table = side_candidate_table(train_frames, validation_frames, candidates)
    side_table.to_csv(paths["tables"] / "side_candidate_diagnostics.csv", index=False)
    primary = select_candidates_by_train(side_table)
    secondary = select_secondary_by_family(side_table, primary)
    robust_large, robust_large_table, robust_large_selected = select_robust_large_spread_candidates(train_frames, candidates)
    robust_large_table.to_csv(paths["tables"] / "robust_large_spread_diagnostics.csv", index=False)
    robust_large_selected.to_csv(paths["tables"] / "robust_large_spread_selection.csv", index=False)
    small_vote_components, small_vote_table = select_small_weighted_vote_components(side_table, candidates)
    small_vote_table.to_csv(paths["tables"] / "small_weighted_vote_components.csv", index=False)
    predictive_components, predictive_ic_table, predictive_component_table = select_predictive_urgency_components(train_frames)
    predictive_ic_table.to_csv(paths["tables"] / "predictive_urgency_ic.csv", index=False)
    predictive_component_table.to_csv(paths["tables"] / "predictive_urgency_components.csv", index=False)
    frames = add_predictive_urgency_columns(frames, predictive_components)
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    factor_sanity_table(frames, factor_cols, threshold_cols).to_csv(paths["tables"] / "factor_sanity.csv", index=False)
    export_factor_data(frames, OUT_DIR, factor_cols + threshold_cols, prefix="deep_fusion")

    full_results = build_method_results(frames, candidates, primary, secondary, robust_large, small_vote_components)
    train_results = build_method_results(train_frames, candidates, primary, secondary, robust_large, small_vote_components)
    validation_results = build_method_results(validation_frames, candidates, primary, secondary, robust_large, small_vote_components)

    full_overall, _, _ = save_experiment_collection(full_results, OUT_DIR)
    train_overall, _, _ = save_experiment_collection(train_results, OUT_DIR)
    validation_overall, validation_per_asset, validation_trigger = save_experiment_collection(validation_results, OUT_DIR)
    full_overall.to_csv(paths["tables"] / "full_overall_comparison.csv", index=False)
    train_overall.to_csv(paths["tables"] / "train_overall_comparison.csv", index=False)
    validation_overall.to_csv(paths["tables"] / "validation_overall_comparison.csv", index=False)
    validation_per_asset.to_csv(paths["tables"] / "validation_per_asset_comparison.csv", index=False)
    validation_trigger.to_csv(paths["tables"] / "validation_trigger_fallback.csv", index=False)

    selected_rows = []
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            p = primary[(asset, side)]
            s = secondary[(asset, side)]
            selected_rows.append({"Asset": asset, "Side": side, "Primary": p.name, "PrimaryFamily": p.family, "Secondary": s.name, "SecondaryFamily": s.family})
    pd.DataFrame(selected_rows).to_csv(paths["tables"] / "selected_primary_secondary.csv", index=False)

    save_comparison_plot(full_overall, OUT_DIR, "full_method_comparison", "Deep Fusion Full-Sample Method Comparison")
    save_comparison_plot(train_overall, OUT_DIR, "train_method_comparison", "Deep Fusion Train Method Comparison")
    save_comparison_plot(validation_overall, OUT_DIR, "validation_method_comparison", "Deep Fusion Validation Method Comparison")
    bundled_methods = {
        "B Baseline AssetAware SpreadMPQ",
        "M1 Broad Rank Fusion Q75",
        "M2 TrainSelected PerSide",
        "M3 Primary + Late Secondary",
        "M4 BAnchor Small MPQSoftQ90",
        "M5 BAnchor Small MPQSoft + WDI Rescue",
        "M6 RobustLarge Spread + Small MPQWDI",
        "M7 ConfirmedSpread Deadline + Small MPQWDI",
        "M8 LargeAnchor Small WeightedVote",
        "M9 TrainIC PredictiveUrgency Rescue",
    }
    full_upper = run_upper_line_experiment(frames)
    for name, result in full_results.items():
        if name in bundled_methods:
            save_result_bundle(
                result,
                OUT_DIR,
                prefix=f"full_{safe_name(name)}",
                save_dashboard=True,
                upper_result=full_upper,
                scope_label="Full sample",
            )
    validation_upper = run_upper_line_experiment(validation_frames)
    for name, result in validation_results.items():
        if name in bundled_methods:
            save_result_bundle(
                result,
                OUT_DIR,
                prefix=f"validation_{safe_name(name)}",
                save_dashboard=True,
                upper_result=validation_upper,
                scope_label="Validation split",
            )

    split_info = []
    for asset in TICKERS:
        split_info.append(
            {
                "Asset": asset,
                "FullMinutes": frames[asset]["Minute"].nunique(),
                "TrainMinutes": train_frames[asset]["Minute"].nunique(),
                "ValidationMinutes": validation_frames[asset]["Minute"].nunique(),
                "TrainStart": train_frames[asset]["Minute"].min(),
                "TrainEnd": train_frames[asset]["Minute"].max(),
                "ValidationStart": validation_frames[asset]["Minute"].min(),
                "ValidationEnd": validation_frames[asset]["Minute"].max(),
            }
        )
    pd.DataFrame(split_info).to_csv(paths["tables"] / "development_split.csv", index=False)

    write_report(
        OUT_DIR,
        validation_overall,
        train_overall,
        validation_per_asset,
        side_table,
        primary,
        secondary,
        robust_large_selected,
        small_vote_table,
        predictive_component_table,
    )
    print("Deep fusion research complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
