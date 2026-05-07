"""Standalone diagnostics for the decision context signal.

This script tests whether the context score used by M10.4 has standalone
information, separate from the combined M10.4 strategy.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from final.common.final_utils import (
    TICKERS,
    causal_rolling_quantile,
    ensure_dirs,
    run_priority_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
)
from final.m9_improvement.run_m9_improvement import (
    OUT_DIR,
    add_decision_context_columns,
    add_opportunity_urgency_columns,
    prepare_frames,
)
from final.deep_fusion_research.run_deep_fusion_research import (
    add_adverse_move_targets,
    add_predictive_urgency_columns,
    baseline_b_result,
    run_predictive_urgency_rescue,
    safe_name,
    select_predictive_urgency_components,
)


DIAG_DIR = OUT_DIR / "context_diagnostics"


def add_context_thresholds(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        for side in ["BUY", "SELL"]:
            col = f"DecisionContext_{side}Score"
            out[f"{col}_Q80"] = causal_rolling_quantile(out[col], "8min", 0.80, 120, expanding_fallback=True)
        out_frames[asset] = out
    return out_frames


def run_context_only(frames: dict[str, pd.DataFrame]):
    rules = {}
    for asset in TICKERS:
        rules[asset] = {
            "BUY": [
                {
                    "name": "context_only",
                    "signal_col": "DecisionContext_BUYScore",
                    "threshold_col": "DecisionContext_BUYScore_Q80",
                    "op": ">=",
                    "min_progress": 0.50,
                }
            ],
            "SELL": [
                {
                    "name": "context_only",
                    "signal_col": "DecisionContext_SELLScore",
                    "threshold_col": "DecisionContext_SELLScore_Q80",
                    "op": ">=",
                    "min_progress": 0.50,
                }
            ],
        }
    return run_priority_by_asset(frames, "ContextOnly Q80 AfterHalf", rules)


def context_distribution_table(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    cols = [
        "DecisionContext_LiquidityThinScore",
        "DecisionContext_ActivityScore",
        "DecisionContext_BUYAgreementScore",
        "DecisionContext_SELLAgreementScore",
        "DecisionContext_BUYTrendRiskScore",
        "DecisionContext_SELLTrendRiskScore",
        "DecisionContext_BUYScore",
        "DecisionContext_SELLScore",
    ]
    for asset, df in frames.items():
        for col in cols:
            values = df[col].replace([np.inf, -np.inf], np.nan).dropna()
            rows.append(
                {
                    "Asset": asset,
                    "Feature": col,
                    "Count": int(values.count()),
                    "NaNRate": float(df[col].isna().mean()),
                    "Mean": float(values.mean()),
                    "Std": float(values.std()),
                    "Min": float(values.min()),
                    "Q10": float(values.quantile(0.10)),
                    "Q50": float(values.quantile(0.50)),
                    "Q90": float(values.quantile(0.90)),
                    "Max": float(values.max()),
                }
            )
    return pd.DataFrame(rows)


def context_predictive_tables(validation_frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    ic_rows = []
    quantile_rows = []
    for asset, df in validation_frames.items():
        enriched = add_adverse_move_targets(df)
        for side, score_col, target_col in [
            ("BUY", "DecisionContext_BUYScore", "BuyAdverseMoveToMinuteEnd"),
            ("SELL", "DecisionContext_SELLScore", "SellAdverseMoveToMinuteEnd"),
        ]:
            pair = enriched[[score_col, target_col]].replace([np.inf, -np.inf], np.nan).dropna()
            ic = float(pair[score_col].corr(pair[target_col], method="spearman")) if len(pair) >= 100 else np.nan
            ic_rows.append(
                {
                    "Asset": asset,
                    "Side": side,
                    "Score": score_col,
                    "Target": target_col,
                    "ValidationSpearmanIC": ic,
                    "N": int(len(pair)),
                }
            )
            tmp = pair.copy()
            tmp["Bucket"] = pd.qcut(tmp[score_col], q=5, labels=False, duplicates="drop")
            grouped = tmp.groupby("Bucket", dropna=True)
            for bucket, group in grouped:
                quantile_rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "BucketLowToHigh": int(bucket),
                        "ScoreMean": float(group[score_col].mean()),
                        "AdverseMoveMean": float(group[target_col].mean()),
                        "PositiveAdverseRatio": float((group[target_col] > 0).mean()),
                        "Count": int(len(group)),
                    }
                )
    return pd.DataFrame(ic_rows), pd.DataFrame(quantile_rows)


def plot_context_distributions(frames: dict[str, pd.DataFrame], out_dir: Path) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    for side in ["BUY", "SELL"]:
        col = f"DecisionContext_{side}Score"
        fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True, sharey=False)
        for ax, asset in zip(axes.flat, TICKERS):
            values = frames[asset][col].replace([np.inf, -np.inf], np.nan).dropna()
            ax.hist(values, bins=40, color="tab:purple", alpha=0.72)
            ax.axvline(values.mean(), color="black", linestyle="--", linewidth=1)
            ax.set_title(asset)
            ax.set_xlabel(col)
            ax.grid(True, axis="y", alpha=0.25)
        fig.suptitle(f"{col} Distribution")
        fig.tight_layout()
        fig.savefig(fig_dir / f"context_{side.lower()}_score_distribution.png", dpi=160, bbox_inches="tight")
        plt.close(fig)

        fig, axes = plt.subplots(2, 2, figsize=(13, 7), sharex=False, sharey=True)
        for ax, asset in zip(axes.flat, TICKERS):
            plot_df = frames[asset]
            if len(plot_df) > 5000:
                idx = np.linspace(0, len(plot_df) - 1, 5000, dtype=int)
                plot_df = plot_df.iloc[idx]
            ax.plot(plot_df["Time_dt"], plot_df[col], color="tab:purple", linewidth=0.7)
            ax.set_title(asset)
            ax.set_ylabel(col)
            ax.grid(True, alpha=0.25)
        fig.suptitle(f"{col} Time Series")
        fig.tight_layout()
        fig.savefig(fig_dir / f"context_{side.lower()}_score_time_series.png", dpi=160, bbox_inches="tight")
        plt.close(fig)


def write_report(
    out_dir: Path,
    distribution: pd.DataFrame,
    ic_table: pd.DataFrame,
    quantile_table: pd.DataFrame,
    validation_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
) -> None:
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    context_row = validation_overall.loc[validation_overall["Experiment"] == "ContextOnly Q80 AfterHalf"].iloc[0]
    lines = [
        "# Context Signal Diagnostics",
        "",
        "## What Was Tested",
        "",
        "The standalone context score is built from normalized 0-1 features: time pressure, urgency-factor agreement, within-minute adverse trend, liquidity thinness, and event activity.",
        "",
        "This diagnostic checks distribution, time-series behavior, predictive IC to future adverse move, quantile monotonicity, and a context-only execution strategy.",
        "",
        "## Headline",
        "",
        f"Context-only validation spread improvement: `{float(context_row['Spread_Improve']):.6f}`.",
        f"Best validation method in this diagnostic: `{best['Experiment']}` with `{float(best['Spread_Improve']):.6f}`.",
        "",
        "## Validation Overall",
        "",
        validation_overall.to_markdown(index=False),
        "",
        "## Validation Per-Asset Spread Improvement",
        "",
        validation_per_asset.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean").to_markdown(),
        "",
        "## Context Validation IC",
        "",
        ic_table.to_markdown(index=False),
        "",
        "## Context Quantile Validation",
        "",
        quantile_table.to_markdown(index=False),
        "",
        "## Distribution Summary",
        "",
        distribution.to_markdown(index=False),
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(DIAG_DIR)
    frames = prepare_frames()
    train_frames, _ = split_asset_frames_by_minutes(frames)
    components, _, _ = select_predictive_urgency_components(train_frames)
    frames = add_predictive_urgency_columns(frames, components)
    frames = add_opportunity_urgency_columns(frames, urgency_prefix="PredictiveUrgency", output_prefix="OpportunityUrgency")
    frames = add_decision_context_columns(frames, components)
    frames = add_context_thresholds(frames)
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    distribution = context_distribution_table(frames)
    distribution.to_csv(paths["tables"] / "context_distribution_summary.csv", index=False)
    ic_table, quantile_table = context_predictive_tables(validation_frames)
    ic_table.to_csv(paths["tables"] / "context_validation_ic.csv", index=False)
    quantile_table.to_csv(paths["tables"] / "context_quantile_validation.csv", index=False)
    plot_context_distributions(frames, DIAG_DIR)

    results = {
        "B Baseline AssetAware SpreadMPQ": baseline_b_result(validation_frames),
        "M9 TrainIC PredictiveUrgency Rescue": run_predictive_urgency_rescue(validation_frames),
        "ContextOnly Q80 AfterHalf": run_context_only(validation_frames),
    }
    validation_overall, validation_per_asset, validation_trigger = save_experiment_collection(results, DIAG_DIR)
    validation_overall.to_csv(paths["tables"] / "validation_overall_comparison.csv", index=False)
    validation_per_asset.to_csv(paths["tables"] / "validation_per_asset_comparison.csv", index=False)
    validation_trigger.to_csv(paths["tables"] / "validation_trigger_fallback.csv", index=False)

    upper = run_upper_line_experiment(validation_frames)
    for name, result in results.items():
        save_result_bundle(
            result,
            DIAG_DIR,
            prefix=f"validation_{safe_name(name)}",
            save_dashboard=True,
            upper_result=upper,
            scope_label="Validation split",
        )

    write_report(DIAG_DIR, distribution, ic_table, quantile_table, validation_overall, validation_per_asset)
    print("Context diagnostics complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))
    print(ic_table.to_string(index=False))


if __name__ == "__main__":
    main()
