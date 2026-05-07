"""Run simple final-milestone signal combinations.

Candidates implemented from the work plan:
- A: global MPQ backbone.
- B: asset-aware SpreadCompression/MPQ router.
- C: layered router with late-minute rescue.
- D: small voting score.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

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
    causal_zscore,
    ensure_dirs,
    export_factor_data,
    factor_sanity_table,
    load_assets,
    result_metric,
    run_experiment_specs,
    run_priority_by_asset,
    run_specs_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
    trigger_rate_table,
)


OUT_DIR = Path(__file__).resolve().parent


def _safe_name(name: str) -> str:
    return (
        name.lower()
        .replace(" ", "_")
        .replace("+", "plus")
        .replace("/", "_")
        .replace("%", "pct")
        .replace("-", "_")
    )


def prepare_frames() -> dict[str, pd.DataFrame]:
    frames = {}
    for ticker, df in load_assets().items():
        out = add_spread_compression_factor(df)
        out = add_microprice_queue_factors(out)
        out = add_book_slope_imbalance(out)
        out = add_best_so_far_edge_factors(out)
        out = add_minute_progress(out)
        out = add_vote_scores(out)
        out = add_equal_weight_zscore(out, ticker)
        frames[ticker] = out
    return frames


def add_vote_scores(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    spread_hit = out["SpreadCompression_60s"] >= out["SpreadCompression_60s_BuyDynThreshold"]
    mpq_buy = out["MPQ_BuySignal"] >= out["MicropriceEdge_1_BuyFixedThreshold"]
    mpq_sell = out["MPQ_SellSignal"] <= out["MicropriceEdge_1_SellFixedThreshold"]
    book_buy = out["BookSlopeImbalance_5"] >= out["BookSlopeImbalance_5_BuyDynThreshold"]
    book_sell = out["BookSlopeImbalance_5"] <= out["BookSlopeImbalance_5_SellDynThreshold"]
    queue_buy = out["QueuePressure_30s"] >= out["QueuePressure_BuyFixedThreshold"]
    queue_sell = out["QueuePressure_30s"] <= out["QueuePressure_SellFixedThreshold"]
    best_buy = out["BuyBestSoFarEdge"] > out["BuyBestSoFarEdge_BuyFixedThreshold"]
    best_sell = out["SellBestSoFarEdge"] > out["SellBestSoFarEdge_SellFixedThreshold"]

    out["Vote_BuyScore"] = (
        spread_hit.fillna(False).astype(int)
        + mpq_buy.fillna(False).astype(int)
        + book_buy.fillna(False).astype(int)
        + queue_buy.fillna(False).astype(int)
    )
    out["Vote_SellScore"] = (
        spread_hit.fillna(False).astype(int)
        + mpq_sell.fillna(False).astype(int)
        + book_sell.fillna(False).astype(int)
        + queue_sell.fillna(False).astype(int)
    )
    out["Vote_BuyScore_WithOpportunity"] = out["Vote_BuyScore"] + best_buy.fillna(False).astype(int)
    out["Vote_SellScore_WithOpportunity"] = out["Vote_SellScore"] + best_sell.fillna(False).astype(int)
    out["VoteScore_Threshold2"] = 2.0
    out["VoteScore_Threshold3"] = 3.0
    return out


def _mean_components(components: list[pd.Series]) -> pd.Series:
    if not components:
        raise ValueError("At least one component is required")
    aligned = pd.concat([s.fillna(0.0) for s in components], axis=1)
    return aligned.mean(axis=1)


def add_equal_weight_zscore(df: pd.DataFrame, asset: str) -> pd.DataFrame:
    """Asset-aware equal-weight ensemble after point-in-time z-score scaling."""
    out = df.copy()
    z_spread = causal_zscore(out["SpreadCompression_60s"], window="30min", min_periods=200)
    z_mpq = causal_zscore(out["MicropriceEdge_1"], window="30min", min_periods=200)
    z_queue = causal_zscore(out["QueuePressure_30s"], window="30min", min_periods=200)
    z_book = causal_zscore(out["BookSlopeImbalance_5"], window="30min", min_periods=200)
    z_best_buy = causal_zscore(out["BuyBestSoFarEdge"], window=1000, min_periods=200)
    z_best_sell = causal_zscore(out["SellBestSoFarEdge"], window=1000, min_periods=200)

    mpq_buy = z_mpq.where(out["QueuePressure_30s"] >= 0, 0.0)
    mpq_sell = (-z_mpq).where(out["QueuePressure_30s"] <= 0, 0.0)

    if asset in {"AMZN", "GOOG"}:
        buy_components = [z_spread, mpq_buy, z_book, z_best_buy]
        sell_components = [z_spread, mpq_sell, -z_book, z_best_sell]
        selected = "spread,mpq,book_slope,best_so_far"
    else:
        buy_components = [mpq_buy, z_queue, z_book, z_best_buy]
        sell_components = [mpq_sell, -z_queue, -z_book, z_best_sell]
        selected = "mpq,queue_pressure,book_slope,best_so_far"

    out["EqualWeightZ_BuyScore"] = _mean_components(buy_components)
    out["EqualWeightZ_SellScore"] = _mean_components(sell_components)
    out["EqualWeightZ_SelectedSignals"] = selected
    for q_label, q in [("Q70", 0.70), ("Q80", 0.80)]:
        out[f"EqualWeightZ_Buy{q_label}Threshold"] = causal_rolling_quantile(
            out["EqualWeightZ_BuyScore"], "8min", q, 100, expanding_fallback=True
        )
        out[f"EqualWeightZ_Sell{q_label}Threshold"] = causal_rolling_quantile(
            out["EqualWeightZ_SellScore"], "8min", q, 100, expanding_fallback=True
        )
    return out


def rule(name: str, signal_col: str, threshold_col: str, op: str, min_progress: float | None = None) -> dict[str, object]:
    out: dict[str, object] = {
        "name": name,
        "signal_col": signal_col,
        "threshold_col": threshold_col,
        "op": op,
    }
    if min_progress is not None:
        out["min_progress"] = min_progress
    return out


def build_layer_rules(use_book_slope: bool = False, cutoff: float = 0.67) -> dict[str, dict[str, list[dict[str, object]]]]:
    rules_by_asset: dict[str, dict[str, list[dict[str, object]]]] = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            buy_rules = [
                rule("primary_spread_dynamic", "SpreadCompression_60s", "SpreadCompression_60s_BuyDynThreshold", ">="),
                rule("rescue_mpq_fixed", "MPQ_BuySignal", "MicropriceEdge_1_BuyFixedThreshold", ">=", cutoff),
            ]
            sell_rules = [
                rule("primary_spread_dynamic", "SpreadCompression_60s", "SpreadCompression_60s_SellDynThreshold", ">="),
                rule("rescue_mpq_fixed", "MPQ_SellSignal", "MicropriceEdge_1_SellFixedThreshold", "<=", cutoff),
            ]
            if use_book_slope:
                buy_rules.append(
                    rule(
                        "rescue_bookslope_dynamic",
                        "BookSlopeImbalance_5",
                        "BookSlopeImbalance_5_BuyDynThreshold",
                        ">=",
                        cutoff,
                    )
                )
                sell_rules.append(
                    rule(
                        "rescue_bookslope_dynamic",
                        "BookSlopeImbalance_5",
                        "BookSlopeImbalance_5_SellDynThreshold",
                        "<=",
                        cutoff,
                    )
                )
        else:
            buy_rules = [
                rule("primary_mpq_fixed", "MPQ_BuySignal", "MicropriceEdge_1_BuyFixedThreshold", ">="),
                rule(
                    "rescue_bookslope_dynamic",
                    "BookSlopeImbalance_5",
                    "BookSlopeImbalance_5_BuyDynThreshold",
                    ">=",
                    cutoff,
                ),
            ]
            sell_rules = [
                rule("primary_mpq_fixed", "MPQ_SellSignal", "MicropriceEdge_1_SellFixedThreshold", "<="),
                rule(
                    "rescue_bookslope_dynamic",
                    "BookSlopeImbalance_5",
                    "BookSlopeImbalance_5_SellDynThreshold",
                    "<=",
                    cutoff,
                ),
            ]
            if use_book_slope:
                buy_rules.append(rule("rescue_queue_fixed", "QueuePressure_30s", "QueuePressure_BuyFixedThreshold", ">=", cutoff))
                sell_rules.append(
                    rule("rescue_queue_fixed", "QueuePressure_30s", "QueuePressure_SellFixedThreshold", "<=", cutoff)
                )
        rules_by_asset[asset] = {"BUY": buy_rules, "SELL": sell_rules}
    return rules_by_asset


def build_candidate_results(asset_frames: dict[str, pd.DataFrame]) -> dict[str, object]:
    results: dict[str, object] = {}

    mpq_result = run_experiment_specs(
        asset_frames,
        [
            ExperimentSpec(
                name="A MPQ Global Fixed",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            )
        ],
    )
    results.update(mpq_result)

    router_specs = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            router_specs[asset] = ExperimentSpec(
                name="spread_dynamic",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_SellDynThreshold",
                sell_op=">=",
            )
        else:
            router_specs[asset] = ExperimentSpec(
                name="mpq_fixed",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            )
    results["B AssetAware SpreadMPQ"] = run_specs_by_asset(
        asset_frames,
        factor_name="B AssetAware SpreadMPQ",
        specs_by_asset=router_specs,
    )

    results["C Layered MPQ Rescue 67pct"] = run_priority_by_asset(
        asset_frames,
        factor_name="C Layered MPQ Rescue 67pct",
        rules_by_asset=build_layer_rules(use_book_slope=False, cutoff=0.67),
    )
    results["C Layered Multi Rescue 67pct"] = run_priority_by_asset(
        asset_frames,
        factor_name="C Layered Multi Rescue 67pct",
        rules_by_asset=build_layer_rules(use_book_slope=True, cutoff=0.67),
    )

    voting = run_experiment_specs(
        asset_frames,
        [
            ExperimentSpec(
                name="D Vote 2of4",
                buy_signal_col="Vote_BuyScore",
                buy_threshold_col="VoteScore_Threshold2",
                buy_op=">=",
                sell_signal_col="Vote_SellScore",
                sell_threshold_col="VoteScore_Threshold2",
                sell_op=">=",
            ),
            ExperimentSpec(
                name="D Vote 3of4",
                buy_signal_col="Vote_BuyScore",
                buy_threshold_col="VoteScore_Threshold3",
                buy_op=">=",
                sell_signal_col="Vote_SellScore",
                sell_threshold_col="VoteScore_Threshold3",
                sell_op=">=",
            ),
            ExperimentSpec(
                name="D Vote 3of5 Opportunity",
                buy_signal_col="Vote_BuyScore_WithOpportunity",
                buy_threshold_col="VoteScore_Threshold3",
                buy_op=">=",
                sell_signal_col="Vote_SellScore_WithOpportunity",
                sell_threshold_col="VoteScore_Threshold3",
                sell_op=">=",
            ),
        ],
    )
    results.update(voting)

    equal_weight = run_experiment_specs(
        asset_frames,
        [
            ExperimentSpec(
                name="E EqualWeight ZScore Q70",
                buy_signal_col="EqualWeightZ_BuyScore",
                buy_threshold_col="EqualWeightZ_BuyQ70Threshold",
                buy_op=">=",
                sell_signal_col="EqualWeightZ_SellScore",
                sell_threshold_col="EqualWeightZ_SellQ70Threshold",
                sell_op=">=",
            ),
            ExperimentSpec(
                name="E EqualWeight ZScore Q80",
                buy_signal_col="EqualWeightZ_BuyScore",
                buy_threshold_col="EqualWeightZ_BuyQ80Threshold",
                buy_op=">=",
                sell_signal_col="EqualWeightZ_SellScore",
                sell_threshold_col="EqualWeightZ_SellQ80Threshold",
                sell_op=">=",
            ),
        ],
    )
    results.update(equal_weight)
    return results


def save_comparison_plot(overall: pd.DataFrame, split_name: str, out_dir: Path) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.copy()
    x = np.arange(len(plot_df))
    width = 0.25
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.bar(x - width, plot_df["Buy_Improve"], width=width, label="BUY", color="tab:green", alpha=0.8)
    ax.bar(x, plot_df["Sell_Improve"], width=width, label="SELL", color="tab:red", alpha=0.8)
    ax.bar(x + width, plot_df["Spread_Improve"], width=width, label="SPREAD", color="tab:blue", alpha=0.8)
    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=25, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title(f"{split_name.title()} Candidate Comparison")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"{split_name}_candidate_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def save_split_tables(
    results: dict[str, object],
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


def write_report(
    out_dir: Path,
    full_overall: pd.DataFrame,
    validation_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    validation_trigger: pd.DataFrame,
) -> None:
    best_val = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    lines = [
        "# Combined Strategy Prototype",
        "",
        "This folder implements the first simple combinations from the final milestone work plan.",
        "",
        "## Candidates",
        "",
        "- `A MPQ Global Fixed`: global MPQ backbone.",
        "- `B AssetAware SpreadMPQ`: AMZN/GOOG use SpreadCompression dynamic; INTC/MSFT use MPQ fixed.",
        "- `C Layered MPQ Rescue 67pct`: primary router plus late-minute MPQ/BookSlope rescue.",
        "- `C Layered Multi Rescue 67pct`: adds a small extra QueuePressure rescue on INTC/MSFT.",
        "- `D Vote 2of4`, `D Vote 3of4`, `D Vote 3of5 Opportunity`: simple nonnegative voting scores.",
        "- `E EqualWeight ZScore Q70/Q80`: asset-aware equal-weight ensemble after past-only z-score scaling.",
        "",
        "Equal-weight selected signals: AMZN/GOOG use spread compression, MPQ, book slope, and best-so-far; "
        "INTC/MSFT use MPQ, queue pressure, book slope, and best-so-far.",
        "",
        "## Development Split",
        "",
        "Each asset is split by minute: first 2/3 for development train, last 1/3 for validation.",
        "Features and thresholds are still computed point-in-time before the split evaluation.",
        "",
        "## Validation Winner",
        "",
        f"Best validation spread improvement: `{best_val['Experiment']}` = `{best_val['Spread_Improve']:.6f}`.",
        "",
        "## Validation Overall",
        "",
        validation_overall.to_markdown(index=False),
        "",
        "## Full In-Sample Overall",
        "",
        full_overall.to_markdown(index=False),
        "",
        "## Validation Per-Asset Spread Improvement",
        "",
        validation_per_asset.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean").to_markdown(),
        "",
        "## Validation Trigger / Fallback",
        "",
        validation_trigger.to_markdown(index=False),
        "",
        "## Outputs",
        "",
        "- `data/`: core factor data, per-minute execution details, and cumulative-vs-upper tables.",
        "- `tables/`: full/train/validation comparison and trigger tables.",
        "- `figures/`: candidate comparison bars, compact dashboards, and cumulative-vs-upper plots.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames = prepare_frames()

    factor_cols = [
        "SpreadCompression_60s",
        "MicropriceEdge_1",
        "QueuePressure_30s",
        "BookSlopeImbalance_5",
        "BuyBestSoFarEdge",
        "SellBestSoFarEdge",
        "Vote_BuyScore",
        "Vote_SellScore",
        "EqualWeightZ_BuyScore",
        "EqualWeightZ_SellScore",
    ]
    threshold_cols = [
        "SpreadCompression_60s_BuyDynThreshold",
        "MicropriceEdge_1_BuyFixedThreshold",
        "MicropriceEdge_1_SellFixedThreshold",
        "BookSlopeImbalance_5_BuyDynThreshold",
        "BookSlopeImbalance_5_SellDynThreshold",
        "EqualWeightZ_BuyQ70Threshold",
        "EqualWeightZ_SellQ70Threshold",
        "EqualWeightZ_BuyQ80Threshold",
        "EqualWeightZ_SellQ80Threshold",
    ]
    factor_sanity_table(frames, factor_cols, threshold_cols).to_csv(paths["tables"] / "core_factor_sanity.csv", index=False)
    export_factor_data(
        frames,
        OUT_DIR,
        columns=factor_cols
        + threshold_cols
        + [
            "MPQ_BuySignal",
            "MPQ_SellSignal",
            "Vote_BuyScore_WithOpportunity",
            "Vote_SellScore_WithOpportunity",
            "EqualWeightZ_SelectedSignals",
            "MinuteProgress",
        ],
        prefix="combined_core",
    )

    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    full_results = build_candidate_results(frames)
    train_results = build_candidate_results(train_frames)
    validation_results = build_candidate_results(validation_frames)
    full_upper = run_upper_line_experiment(frames)

    full_overall, full_per_asset, full_trigger = save_split_tables(full_results, "full", OUT_DIR)
    train_overall, train_per_asset, train_trigger = save_split_tables(train_results, "train", OUT_DIR)
    validation_overall, validation_per_asset, validation_trigger = save_split_tables(validation_results, "validation", OUT_DIR)

    for name, result in full_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=_safe_name(name),
            save_dashboard=True,
            upper_result=full_upper,
            scope_label="Full sample",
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

    write_report(OUT_DIR, full_overall, validation_overall, validation_per_asset, validation_trigger)

    print("Combined strategy prototype complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).head(3).to_string(index=False))


if __name__ == "__main__":
    main()
