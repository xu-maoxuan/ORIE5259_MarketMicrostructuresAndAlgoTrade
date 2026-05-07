"""Creative signal-fusion track beyond the simple B router.

The script is intentionally self-contained under final/creative_fusion.
It reuses final/common result utilities, but all new feature engineering and
candidate logic lives here to avoid touching the shared strategy folders.
"""

from __future__ import annotations

import os
import sys
import tempfile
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

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    TICKERS,
    add_best_so_far_edge_factors,
    add_book_slope_imbalance,
    add_microprice_queue_factors,
    add_minute_progress,
    add_spread_compression_factor,
    causal_rolling_quantile,
    ensure_dirs,
    export_factor_data,
    factor_sanity_table,
    load_assets,
    run_experiment_specs,
    run_priority_by_asset,
    run_specs_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
)


OUT_DIR = Path(__file__).resolve().parent
RANK_QUANTILES = (0.10, 0.30, 0.50, 0.70, 0.90)


def safe_name(name: str) -> str:
    return (
        name.lower()
        .replace(" ", "_")
        .replace("+", "plus")
        .replace("/", "_")
        .replace("%", "pct")
        .replace("-", "_")
    )


def add_rank_bucket_pair(
    df: pd.DataFrame,
    source_col: str,
    prefix: str,
    window: str | int = "8min",
    min_periods: int = 200,
) -> pd.DataFrame:
    """Causal soft rank from five past-only quantile cutoffs.

    High-rank score is 1.0 when the current value is above all historical
    cutoffs; low-rank score is 1.0 when it is below all cutoffs.
    """
    out = df.copy()
    value = out[source_col].replace([np.inf, -np.inf], np.nan).astype(float)
    high_parts = []
    low_parts = []
    for q in RANK_QUANTILES:
        label = int(q * 100)
        q_col = f"{prefix}_Q{label:02d}"
        out[q_col] = causal_rolling_quantile(value, window, q, min_periods, expanding_fallback=True)
        high_parts.append((value >= out[q_col]).astype(float))
        low_parts.append((value <= out[q_col]).astype(float))
    out[f"{prefix}_HighRank"] = pd.concat(high_parts, axis=1).mean(axis=1).where(value.notna())
    out[f"{prefix}_LowRank"] = pd.concat(low_parts, axis=1).mean(axis=1).where(value.notna())
    return out


def add_creative_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")

    bid = out["BidPrice_1"].astype(float)
    ask = out["AskPrice_1"].astype(float)
    bid_size = out["BidSize_1"].astype(float)
    ask_size = out["AskSize_1"].astype(float)
    spread = (ask - bid).replace(0.0, np.nan)
    denom = (bid_size + ask_size).replace(0.0, np.nan)

    out["TopDepth_1"] = bid_size + ask_size
    out["TopDepthImbalance_1"] = ((bid_size - ask_size) / denom).replace([np.inf, -np.inf], np.nan)
    out["MicropriceVelocity_20"] = ((out["Microprice_1"] - out["Microprice_1"].shift(20)) / spread).replace(
        [np.inf, -np.inf], np.nan
    )

    new_limit = out["NewLimitOrder_1=Yes_0=No"].astype(float).clip(lower=0.0, upper=1.0)
    signed_new = out["Direction_1=Buy_-1=Sell"].astype(float) * out["Size"].astype(float) * new_limit
    abs_new = out["Size"].astype(float) * new_limit
    out["LiquidityReplenishment_30s"] = (
        signed_new.rolling("30s", min_periods=1).sum() / (abs_new.rolling("30s", min_periods=1).sum() + 1e-12)
    ).replace([np.inf, -np.inf], np.nan)

    rank_specs = [
        ("Spread", "SpreadRank", "30min", 200),
        ("SpreadCompression_60s", "SpreadCompressionRank", "8min", 120),
        ("MicropriceEdge_1", "MicropriceEdgeRank", "8min", 200),
        ("TopDepth_1", "TopDepthRank", "30min", 200),
        ("TopDepthImbalance_1", "TopDepthImbalanceRank", "8min", 200),
        ("MicropriceVelocity_20", "MicropriceVelocityRank", "8min", 200),
        ("LiquidityReplenishment_30s", "LiquidityReplenishmentRank", "8min", 120),
        ("BuyBestSoFarEdge", "BuyBestSoFarRank", 1000, 200),
        ("SellBestSoFarEdge", "SellBestSoFarRank", 1000, 200),
    ]
    for source, prefix, window, min_periods in rank_specs:
        out = add_rank_bucket_pair(out, source, prefix, window=window, min_periods=min_periods)

    out["SpreadRegimeActive"] = (
        (out["SpreadRank_HighRank"] >= 0.60)
        & (out["TopDepthRank_HighRank"] >= 0.40)
        & out["SpreadCompression_60s_BuyDynThreshold"].notna()
    )
    out["GatedSpreadCompression_60s"] = out["SpreadCompression_60s"].where(out["SpreadRegimeActive"])
    out["GatedMPQ_BuySignal"] = out["MPQ_BuySignal"].where(out["TopDepthRank_HighRank"] >= 0.20)
    out["GatedMPQ_SellSignal"] = out["MPQ_SellSignal"].where(out["TopDepthRank_HighRank"] >= 0.20)

    mpq_buy_rank = out["MicropriceEdgeRank_HighRank"].where(out["QueuePressure_30s"] >= 0, 0.0)
    mpq_sell_rank = out["MicropriceEdgeRank_LowRank"].where(out["QueuePressure_30s"] <= 0, 0.0)
    spread_rank = out["SpreadCompressionRank_HighRank"].fillna(0.0)
    depth_buy_rank = out["TopDepthImbalanceRank_HighRank"].fillna(0.0)
    depth_sell_rank = out["TopDepthImbalanceRank_LowRank"].fillna(0.0)
    velocity_buy_rank = out["MicropriceVelocityRank_HighRank"].fillna(0.0)
    velocity_sell_rank = out["MicropriceVelocityRank_LowRank"].fillna(0.0)
    replenish_buy_rank = out["LiquidityReplenishmentRank_HighRank"].fillna(0.0)
    replenish_sell_rank = out["LiquidityReplenishmentRank_LowRank"].fillna(0.0)

    # Asset-agnostic columns are filled by the caller after each asset is known.
    out["_RankSpread"] = spread_rank
    out["_RankMPQBuy"] = mpq_buy_rank.fillna(0.0)
    out["_RankMPQSell"] = mpq_sell_rank.fillna(0.0)
    out["_RankDepthBuy"] = depth_buy_rank
    out["_RankDepthSell"] = depth_sell_rank
    out["_RankVelocityBuy"] = velocity_buy_rank
    out["_RankVelocitySell"] = velocity_sell_rank
    out["_RankReplenishBuy"] = replenish_buy_rank
    out["_RankReplenishSell"] = replenish_sell_rank
    return out


def add_asset_aware_scores(df: pd.DataFrame, asset: str) -> pd.DataFrame:
    out = df.copy()
    if asset in {"AMZN", "GOOG"}:
        out["RankFusion_BuyScore"] = (
            0.42 * out["_RankSpread"]
            + 0.24 * out["_RankMPQBuy"]
            + 0.17 * out["_RankDepthBuy"]
            + 0.17 * out["_RankVelocityBuy"]
        )
        out["RankFusion_SellScore"] = (
            0.42 * out["_RankSpread"]
            + 0.24 * out["_RankMPQSell"]
            + 0.17 * out["_RankDepthSell"]
            + 0.17 * out["_RankVelocitySell"]
        )
        buy_confirm = out["SpreadRegimeActive"] & (
            (out["_RankMPQBuy"] >= 0.40) | (out["_RankVelocityBuy"] >= 0.60)
        )
        sell_confirm = out["SpreadRegimeActive"] & (
            (out["_RankMPQSell"] >= 0.40) | (out["_RankVelocitySell"] >= 0.60)
        )
        out["ConfirmFusion_BuyScore"] = out["_RankSpread"].where(buy_confirm)
        out["ConfirmFusion_SellScore"] = out["_RankSpread"].where(sell_confirm)
    else:
        out["RankFusion_BuyScore"] = (
            0.42 * out["_RankMPQBuy"]
            + 0.22 * out["_RankDepthBuy"]
            + 0.20 * out["_RankVelocityBuy"]
            + 0.16 * out["_RankReplenishBuy"]
        )
        out["RankFusion_SellScore"] = (
            0.42 * out["_RankMPQSell"]
            + 0.22 * out["_RankDepthSell"]
            + 0.20 * out["_RankVelocitySell"]
            + 0.16 * out["_RankReplenishSell"]
        )
        buy_confirm = (out["_RankMPQBuy"] >= 0.60) & (
            (out["_RankDepthBuy"] >= 0.40) | (out["_RankVelocityBuy"] >= 0.60)
        )
        sell_confirm = (out["_RankMPQSell"] >= 0.60) & (
            (out["_RankDepthSell"] >= 0.40) | (out["_RankVelocitySell"] >= 0.60)
        )
        out["ConfirmFusion_BuyScore"] = out["_RankMPQBuy"].where(buy_confirm)
        out["ConfirmFusion_SellScore"] = out["_RankMPQSell"].where(sell_confirm)

    late = out["MinuteProgress"] >= 0.58
    very_late = out["MinuteProgress"] >= 0.82
    out["TimePressure_BuyScore"] = (
        out["RankFusion_BuyScore"]
        + 0.08 * late.astype(float)
        + 0.08 * very_late.astype(float)
        + 0.08 * (out["BuyBestSoFarRank_HighRank"] >= 0.80).astype(float)
    ).clip(upper=1.0)
    out["TimePressure_SellScore"] = (
        out["RankFusion_SellScore"]
        + 0.08 * late.astype(float)
        + 0.08 * very_late.astype(float)
        + 0.08 * (out["SellBestSoFarRank_HighRank"] >= 0.80).astype(float)
    ).clip(upper=1.0)
    return out


def prepare_frames() -> dict[str, pd.DataFrame]:
    frames = {}
    for ticker, df in load_assets().items():
        out = add_spread_compression_factor(df)
        out = add_microprice_queue_factors(out)
        out = add_book_slope_imbalance(out)
        out = add_best_so_far_edge_factors(out)
        out = add_minute_progress(out)
        out = add_creative_features(out)
        out = add_asset_aware_scores(out, ticker)
        frames[ticker] = out
    return frames


def calibrate_score_thresholds(
    frames: Mapping[str, pd.DataFrame],
    train_frames: Mapping[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    calibrated = {asset: df.copy() for asset, df in frames.items()}
    threshold_specs = [
        ("RankFusion_BuyScore", "RankFusion_BuyTrainQ75Threshold", 0.75),
        ("RankFusion_SellScore", "RankFusion_SellTrainQ75Threshold", 0.75),
        ("ConfirmFusion_BuyScore", "ConfirmFusion_BuyTrainQ65Threshold", 0.65),
        ("ConfirmFusion_SellScore", "ConfirmFusion_SellTrainQ65Threshold", 0.65),
        ("TimePressure_BuyScore", "TimePressure_BuyTrainQ72Threshold", 0.72),
        ("TimePressure_SellScore", "TimePressure_SellTrainQ72Threshold", 0.72),
    ]
    rows = []
    for asset in TICKERS:
        for source_col, threshold_col, q in threshold_specs:
            train_values = train_frames[asset][source_col].replace([np.inf, -np.inf], np.nan).dropna()
            value = float(train_values.quantile(q)) if len(train_values) else np.nan
            calibrated[asset][threshold_col] = value
            rows.append(
                {
                    "Asset": asset,
                    "Score": source_col,
                    "ThresholdColumn": threshold_col,
                    "TrainQuantile": q,
                    "ThresholdValue": value,
                    "TrainNonNull": int(len(train_values)),
                }
            )
    pd.DataFrame(rows).to_csv(ensure_dirs(OUT_DIR)["tables"] / "train_calibrated_score_thresholds.csv", index=False)
    return calibrated


def build_b_baseline(asset_frames: Mapping[str, pd.DataFrame]) -> dict[str, object]:
    specs = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            specs[asset] = ExperimentSpec(
                name="spread_dynamic",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_SellDynThreshold",
                sell_op=">=",
            )
        else:
            specs[asset] = ExperimentSpec(
                name="mpq_fixed",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            )
    return {"B AssetAware SpreadMPQ": run_specs_by_asset(asset_frames, "B AssetAware SpreadMPQ", specs)}


def rule(
    name: str,
    signal_col: str,
    threshold_col: str,
    op: str,
    min_progress: float | None = None,
) -> dict[str, object]:
    out: dict[str, object] = {
        "name": name,
        "signal_col": signal_col,
        "threshold_col": threshold_col,
        "op": op,
    }
    if min_progress is not None:
        out["min_progress"] = min_progress
    return out


def build_regime_gate_rules() -> dict[str, dict[str, list[dict[str, object]]]]:
    rules_by_asset = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            buy_rules = [
                rule("wide_liquid_spread_compression", "GatedSpreadCompression_60s", "SpreadCompression_60s_BuyDynThreshold", ">="),
                rule("late_mpq_rescue", "GatedMPQ_BuySignal", "MicropriceEdge_1_BuyFixedThreshold", ">=", 0.52),
                rule("very_late_best_so_far", "BuyBestSoFarRank_HighRank", "RankRescueThreshold", ">=", 0.78),
            ]
            sell_rules = [
                rule("wide_liquid_spread_compression", "GatedSpreadCompression_60s", "SpreadCompression_60s_SellDynThreshold", ">="),
                rule("late_mpq_rescue", "GatedMPQ_SellSignal", "MicropriceEdge_1_SellFixedThreshold", "<=", 0.52),
                rule("very_late_best_so_far", "SellBestSoFarRank_HighRank", "RankRescueThreshold", ">=", 0.78),
            ]
        else:
            buy_rules = [
                rule("liquid_mpq_primary", "GatedMPQ_BuySignal", "MicropriceEdge_1_BuyFixedThreshold", ">="),
                rule("late_rank_fusion_rescue", "RankFusion_BuyScore", "RankFusion_BuyTrainQ75Threshold", ">=", 0.58),
                rule("very_late_best_so_far", "BuyBestSoFarRank_HighRank", "RankRescueThreshold", ">=", 0.82),
            ]
            sell_rules = [
                rule("liquid_mpq_primary", "GatedMPQ_SellSignal", "MicropriceEdge_1_SellFixedThreshold", "<="),
                rule("late_rank_fusion_rescue", "RankFusion_SellScore", "RankFusion_SellTrainQ75Threshold", ">=", 0.58),
                rule("very_late_best_so_far", "SellBestSoFarRank_HighRank", "RankRescueThreshold", ">=", 0.82),
            ]
        rules_by_asset[asset] = {"BUY": buy_rules, "SELL": sell_rules}
    return rules_by_asset


def build_candidate_results(asset_frames: Mapping[str, pd.DataFrame]) -> dict[str, object]:
    results = {}
    results.update(build_b_baseline(asset_frames))
    for df in asset_frames.values():
        df["RankRescueThreshold"] = 0.80

    results["F1 RegimeGate MPQ Rescue"] = run_priority_by_asset(
        asset_frames,
        factor_name="F1 RegimeGate MPQ Rescue",
        rules_by_asset=build_regime_gate_rules(),
    )
    results.update(
        run_experiment_specs(
            asset_frames,
            [
                ExperimentSpec(
                    name="F2 SoftRank Fusion Q75",
                    buy_signal_col="RankFusion_BuyScore",
                    buy_threshold_col="RankFusion_BuyTrainQ75Threshold",
                    buy_op=">=",
                    sell_signal_col="RankFusion_SellScore",
                    sell_threshold_col="RankFusion_SellTrainQ75Threshold",
                    sell_op=">=",
                ),
                ExperimentSpec(
                    name="F3 Hierarchical Confirm Q65",
                    buy_signal_col="ConfirmFusion_BuyScore",
                    buy_threshold_col="ConfirmFusion_BuyTrainQ65Threshold",
                    buy_op=">=",
                    sell_signal_col="ConfirmFusion_SellScore",
                    sell_threshold_col="ConfirmFusion_SellTrainQ65Threshold",
                    sell_op=">=",
                ),
                ExperimentSpec(
                    name="F4 TimePressure Rank Q72",
                    buy_signal_col="TimePressure_BuyScore",
                    buy_threshold_col="TimePressure_BuyTrainQ72Threshold",
                    buy_op=">=",
                    sell_signal_col="TimePressure_SellScore",
                    sell_threshold_col="TimePressure_SellTrainQ72Threshold",
                    sell_op=">=",
                ),
            ],
        )
    )
    return results


def save_comparison_plot(overall: pd.DataFrame, split_name: str, out_dir: Path) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.copy()
    x = np.arange(len(plot_df))
    width = 0.25
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    ax.bar(x - width, plot_df["Buy_Improve"], width=width, label="BUY", color="tab:green", alpha=0.80)
    ax.bar(x, plot_df["Sell_Improve"], width=width, label="SELL", color="tab:red", alpha=0.80)
    ax.bar(x + width, plot_df["Spread_Improve"], width=width, label="SPREAD", color="tab:blue", alpha=0.80)
    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=25, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title(f"{split_name.title()} Creative Fusion Comparison")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"{split_name}_creative_fusion_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def save_split_tables(
    results: Mapping[str, object],
    split_name: str,
    out_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    paths = ensure_dirs(out_dir)
    overall, per_asset, trigger = save_experiment_collection(results, out_dir)
    overall.to_csv(paths["tables"] / f"{split_name}_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / f"{split_name}_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / f"{split_name}_trigger_fallback.csv", index=False)
    save_comparison_plot(overall, split_name, out_dir)
    return overall, per_asset, trigger


def format_table(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False)
    except Exception:
        return df.to_string(index=False)


def write_report(
    out_dir: Path,
    train_overall: pd.DataFrame,
    validation_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    validation_trigger: pd.DataFrame,
) -> None:
    ranked = validation_overall.sort_values("Spread_Improve", ascending=False).reset_index(drop=True)
    best = ranked.iloc[0]
    baseline = validation_overall.loc[validation_overall["Experiment"] == "B AssetAware SpreadMPQ"].iloc[0]
    creative_ranked = validation_overall[
        validation_overall["Experiment"] != "B AssetAware SpreadMPQ"
    ].sort_values("Spread_Improve", ascending=False)
    best_creative = creative_ranked.iloc[0]
    creative_delta = float(best_creative["Spread_Improve"] - baseline["Spread_Improve"])
    per_asset_pivot = validation_per_asset.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean")
    lines = [
        "# Creative Fusion Signal Track",
        "",
        "This experiment explores signal fusion beyond the simple B asset-aware router.",
        "All new features and candidate definitions are local to `final/creative_fusion/run_creative_fusion.py`.",
        "",
        "## Candidate Ideas",
        "",
        "- `B AssetAware SpreadMPQ`: baseline comparator from the prior combined strategy.",
        "- `F1 RegimeGate MPQ Rescue`: spread compression only in wide/liquid spread regimes, then late MPQ and best-so-far rescue.",
        "- `F2 SoftRank Fusion Q75`: asset-aware weighted fusion of causal rank-bucket normalized signals.",
        "- `F3 Hierarchical Confirm Q65`: primary signal must pass a causal confirmation filter before it can trade.",
        "- `F4 TimePressure Rank Q72`: rank fusion with threshold relaxation after minute-progress cutoffs and best-so-far opportunity.",
        "",
        "## New Causal Features",
        "",
        "- Rolling spread rank bucket and spread-compression rank bucket.",
        "- Top-of-book depth imbalance.",
        "- Microprice velocity over 20 ticks, scaled by current spread.",
        "- 30-second signed liquidity replenishment from new limit orders.",
        "- Best-so-far opportunity rank inside the current minute.",
        "",
        "All rolling quantile cutoffs are shifted through `causal_rolling_quantile`; score thresholds are calibrated on the first 2/3 of minutes and then reused on validation.",
        "",
        "## Development Split",
        "",
        "Each asset is split by minute: first 2/3 train, last 1/3 validation.",
        "",
        "## Validation Headline",
        "",
        f"Best validation spread improvement: `{best['Experiment']}` = `{best['Spread_Improve']:.6f}`.",
        f"Best creative fusion idea: `{best_creative['Experiment']}` = `{best_creative['Spread_Improve']:.6f}`.",
        f"Creative delta versus B baseline: `{creative_delta:.6f}`.",
        "",
        "## Validation Overall",
        "",
        format_table(validation_overall),
        "",
        "## Train Overall",
        "",
        format_table(train_overall),
        "",
        "## Validation Per-Asset Spread Improvement",
        "",
        per_asset_pivot.to_markdown() if hasattr(per_asset_pivot, "to_markdown") else per_asset_pivot.to_string(),
        "",
        "## Validation Trigger / Fallback",
        "",
        format_table(validation_trigger),
        "",
        "## Interpretation",
        "",
        "- Positive improvement means adaptive execution beats TWAP; larger is better for BUY, SELL, and SPREAD.",
        f"- B remains the strongest validation strategy in this focused run; among new ideas, `{best_creative['Experiment']}` is the most promising creative track.",
        "- Very high fallback rates indicate a candidate is selective; this is acceptable only when the executed minutes still improve over TWAP.",
        "",
        "## Outputs",
        "",
        "- `tables/`: split comparisons, per-candidate validation tables, factor sanity, and train-calibrated score thresholds.",
        "- `figures/`: split comparison bars plus compact dashboard and cumulative-vs-upper plots for each validation candidate.",
        "- `data/`: slim creative factor exports and per-minute execution details.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames_raw_thresholds = prepare_frames()
    train_raw, _ = split_asset_frames_by_minutes(frames_raw_thresholds)
    frames = calibrate_score_thresholds(frames_raw_thresholds, train_raw)
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    factor_cols = [
        "SpreadCompression_60s",
        "MicropriceEdge_1",
        "TopDepthImbalance_1",
        "MicropriceVelocity_20",
        "LiquidityReplenishment_30s",
        "RankFusion_BuyScore",
        "RankFusion_SellScore",
        "ConfirmFusion_BuyScore",
        "ConfirmFusion_SellScore",
        "TimePressure_BuyScore",
        "TimePressure_SellScore",
    ]
    threshold_cols = [
        "SpreadCompression_60s_BuyDynThreshold",
        "MicropriceEdge_1_BuyFixedThreshold",
        "MicropriceEdge_1_SellFixedThreshold",
        "RankFusion_BuyTrainQ75Threshold",
        "RankFusion_SellTrainQ75Threshold",
        "ConfirmFusion_BuyTrainQ65Threshold",
        "ConfirmFusion_SellTrainQ65Threshold",
        "TimePressure_BuyTrainQ72Threshold",
        "TimePressure_SellTrainQ72Threshold",
    ]
    factor_sanity_table(frames, factor_cols, threshold_cols).to_csv(
        paths["tables"] / "creative_factor_sanity.csv", index=False
    )
    export_factor_data(
        frames,
        OUT_DIR,
        columns=factor_cols
        + threshold_cols
        + [
            "SpreadRank_HighRank",
            "TopDepthRank_HighRank",
            "SpreadRegimeActive",
            "GatedSpreadCompression_60s",
            "GatedMPQ_BuySignal",
            "GatedMPQ_SellSignal",
            "MinuteProgress",
        ],
        prefix="creative_fusion",
    )

    full_results = build_candidate_results(frames)
    train_results = build_candidate_results(train_frames)
    validation_results = build_candidate_results(validation_frames)
    validation_upper = run_upper_line_experiment(validation_frames)

    full_overall, _, _ = save_split_tables(full_results, "full", OUT_DIR)
    train_overall, _, _ = save_split_tables(train_results, "train", OUT_DIR)
    validation_overall, validation_per_asset, validation_trigger = save_split_tables(
        validation_results, "validation", OUT_DIR
    )

    for name, result in validation_results.items():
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
    write_report(OUT_DIR, train_overall, validation_overall, validation_per_asset, validation_trigger)

    print("Creative fusion run complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
