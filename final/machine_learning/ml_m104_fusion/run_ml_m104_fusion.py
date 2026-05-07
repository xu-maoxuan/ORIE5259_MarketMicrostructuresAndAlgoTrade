"""Fuse Method 2 ML scores with the best handcrafted M10.4 score.

The input scores are cached by ``future_improvement_label``.  This script does
not retrain models.  It checks whether the learned Method 2 scores and the
handcrafted M10.4 score contain complementary information:

1. correlation between M10.4 and each ML score, by asset/side/split;
2. train-only percentile normalization for both score families;
3. equal-weight M10.4 + ML fusion;
4. causal sequential execution tests with the same trigger families used in
   the ML execute tests.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from exec_framework import compare_experiments_overall, compare_experiments_per_asset, trigger_rate_table
from exec_framework.backtest import run_side_backtest_threshold
from exec_framework.experiment import AssetBacktestResult, FactorSpec
from exec_framework.metrics import build_full_backtest_result
from final.common.final_utils import (
    TICKERS,
    causal_rolling_quantile,
    ensure_dirs,
    make_multi_asset_result,
    run_upper_line_experiment,
    save_result_bundle,
    split_asset_frames_by_minutes,
)
from final.deep_fusion_research.run_deep_fusion_research import safe_name
from final.machine_learning.negative_regret_label.score_test.run_score_test import MODEL_SPECS


OUT_DIR = Path(__file__).resolve().parent
METHOD2_DIR = OUT_DIR.parent / "future_improvement_label"
METHOD2_DATA_DIR = METHOD2_DIR / "data"
M9_DIR = OUT_DIR.parent.parent / "m9_improvement"
TRIGGERS = ["FixedQ80", "ProgressQ", "RollingQ85"]
SIDES = ["BUY", "SELL"]
M104_PREFIX = "M104"


def log(message: str) -> None:
    print(f"[ml_m104_fusion] {message}", flush=True)


def method_display_names() -> dict[str, str]:
    return {method.replace("NegativeRegret", "FutureImprove"): prefix for method, prefix in MODEL_SPECS.items()}


def load_cached_score_frames() -> dict[str, pd.DataFrame]:
    frames = {}
    for asset in TICKERS:
        path = METHOD2_DATA_DIR / f"future_improvement_score_signals_{asset}.csv.gz"
        if not path.exists():
            raise FileNotFoundError(
                f"Missing Method 2 score cache: {path}. Run future_improvement_label first."
            )
        df = pd.read_csv(path, compression="gzip")
        for col in ["Time_dt", "Minute"]:
            df[col] = pd.to_datetime(df[col])
        df = df.sort_values(["Minute", "Time_dt"], kind="stable").reset_index(drop=True)
        df = df.set_index("Time_dt", drop=False)
        frames[asset] = df
    return frames


def train_percentile_transform(values: pd.Series, train_values: pd.Series) -> pd.Series:
    train_clean = (
        train_values.astype(float)
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
        .sort_values(kind="stable")
        .to_numpy()
    )
    raw = values.astype(float).replace([np.inf, -np.inf], np.nan).to_numpy()
    if len(train_clean) == 0:
        return pd.Series(0.5, index=values.index, dtype=float)
    ranks = np.searchsorted(train_clean, raw, side="right") / float(len(train_clean))
    ranks = np.where(np.isfinite(raw), ranks, 0.5)
    return pd.Series(np.clip(ranks, 0.0, 1.0), index=values.index, dtype=float)


def add_percentile_and_fusion_scores(frames: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    train_frames, _ = split_asset_frames_by_minutes(frames)
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        train = train_frames[asset]
        for side in SIDES:
            m104_col = f"ContextOpportunityUrgency_{side}Score"
            m104_pct = f"{M104_PREFIX}_{side}PctScore"
            out[m104_pct] = train_percentile_transform(out[m104_col], train[m104_col])
            out[f"{M104_PREFIX}_{side}Score"] = out[m104_pct]
            for method, prefix in method_display_names().items():
                ml_col = f"{prefix}_{side}Score"
                ml_pct = f"{prefix}_{side}PctScore"
                fusion_col = f"FusionM104_{prefix}_{side}Score"
                out[ml_pct] = train_percentile_transform(out[ml_col], train[ml_col])
                out[fusion_col] = (0.5 * out[m104_pct] + 0.5 * out[ml_pct]).clip(0.0, 1.0)
        out_frames[asset] = out
    return out_frames


def correlation_table(frames: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    split_frames = {"Train": train_frames, "Validation": validation_frames, "Full": frames}
    rows = []
    for split, split_map in split_frames.items():
        for asset, df in split_map.items():
            for side in SIDES:
                m104_raw = df[f"ContextOpportunityUrgency_{side}Score"]
                m104_pct = df[f"{M104_PREFIX}_{side}PctScore"]
                for method, prefix in method_display_names().items():
                    ml_raw = df[f"{prefix}_{side}Score"]
                    ml_pct = df[f"{prefix}_{side}PctScore"]
                    raw_pair = pd.concat([m104_raw, ml_raw], axis=1).replace([np.inf, -np.inf], np.nan).dropna()
                    pct_pair = pd.concat([m104_pct, ml_pct], axis=1).replace([np.inf, -np.inf], np.nan).dropna()
                    rows.append(
                        {
                            "Split": split,
                            "Asset": asset,
                            "Side": side,
                            "Method": method,
                            "RawPearson": float(raw_pair.iloc[:, 0].corr(raw_pair.iloc[:, 1], method="pearson"))
                            if len(raw_pair) >= 3
                            else np.nan,
                            "RawSpearman": float(raw_pair.iloc[:, 0].corr(raw_pair.iloc[:, 1], method="spearman"))
                            if len(raw_pair) >= 3
                            else np.nan,
                            "PctPearson": float(pct_pair.iloc[:, 0].corr(pct_pair.iloc[:, 1], method="pearson"))
                            if len(pct_pair) >= 3
                            else np.nan,
                            "PctSpearman": float(pct_pair.iloc[:, 0].corr(pct_pair.iloc[:, 1], method="spearman"))
                            if len(pct_pair) >= 3
                            else np.nan,
                            "Rows": int(len(raw_pair)),
                        }
                    )
    return pd.DataFrame(rows)


def score_distribution_table(frames: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    split_frames = {"Train": train_frames, "Validation": validation_frames, "Full": frames}
    cols = []
    for side in SIDES:
        cols.append(f"{M104_PREFIX}_{side}PctScore")
        for _, prefix in method_display_names().items():
            cols.append(f"{prefix}_{side}PctScore")
            cols.append(f"FusionM104_{prefix}_{side}Score")
    rows = []
    for split, split_map in split_frames.items():
        for asset, df in split_map.items():
            for col in cols:
                s = df[col].replace([np.inf, -np.inf], np.nan).dropna()
                rows.append(
                    {
                        "Split": split,
                        "Asset": asset,
                        "Score": col,
                        "Count": int(len(s)),
                        "Mean": float(s.mean()) if len(s) else np.nan,
                        "Std": float(s.std()) if len(s) else np.nan,
                        "Q01": float(s.quantile(0.01)) if len(s) else np.nan,
                        "Q10": float(s.quantile(0.10)) if len(s) else np.nan,
                        "Q50": float(s.quantile(0.50)) if len(s) else np.nan,
                        "Q90": float(s.quantile(0.90)) if len(s) else np.nan,
                        "Q99": float(s.quantile(0.99)) if len(s) else np.nan,
                        "NaNRate": float(df[col].isna().mean()),
                    }
                )
    return pd.DataFrame(rows)


def train_thresholds(train_frames: Mapping[str, pd.DataFrame], specs: Mapping[str, str]) -> pd.DataFrame:
    rows = []
    progress_bins = [
        ("early", 0.0, 0.34, 0.90),
        ("middle", 0.34, 0.67, 0.80),
        ("late", 0.67, 1.01, 0.65),
    ]
    for asset, train in train_frames.items():
        for method, prefix in specs.items():
            for side in SIDES:
                score_col = f"{prefix}_{side}Score"
                score = train[score_col].replace([np.inf, -np.inf], np.nan).dropna()
                fixed = float(score.quantile(0.80)) if len(score) else np.nan
                rows.append(
                    {
                        "Asset": asset,
                        "Method": method,
                        "Prefix": prefix,
                        "Side": side,
                        "Trigger": "FixedQ80",
                        "Bucket": "all",
                        "Quantile": 0.80,
                        "Threshold": fixed,
                        "Rows": int(len(score)),
                    }
                )
                for bucket, lo, hi, q in progress_bins:
                    mask = (train["MinuteProgress"] >= lo) & (train["MinuteProgress"] < hi)
                    bucket_score = train.loc[mask, score_col].replace([np.inf, -np.inf], np.nan).dropna()
                    threshold = float(bucket_score.quantile(q)) if len(bucket_score) >= 100 else fixed
                    rows.append(
                        {
                            "Asset": asset,
                            "Method": method,
                            "Prefix": prefix,
                            "Side": side,
                            "Trigger": "ProgressQ",
                            "Bucket": bucket,
                            "Quantile": q,
                            "Threshold": threshold,
                            "Rows": int(len(bucket_score)),
                        }
                    )
                rows.append(
                    {
                        "Asset": asset,
                        "Method": method,
                        "Prefix": prefix,
                        "Side": side,
                        "Trigger": "RollingQ85",
                        "Bucket": "rolling_30min",
                        "Quantile": 0.85,
                        "Threshold": fixed,
                        "Rows": int(len(score)),
                    }
                )
    return pd.DataFrame(rows)


def add_threshold_columns(
    frames: Mapping[str, pd.DataFrame],
    thresholds: pd.DataFrame,
    specs: Mapping[str, str],
) -> dict[str, pd.DataFrame]:
    fixed_lookup = thresholds[
        (thresholds["Trigger"] == "FixedQ80") & (thresholds["Bucket"] == "all")
    ].set_index(["Asset", "Prefix", "Side"])["Threshold"]
    progress_lookup = thresholds[thresholds["Trigger"] == "ProgressQ"].set_index(
        ["Asset", "Prefix", "Side", "Bucket"]
    )["Threshold"]
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        for _, prefix in specs.items():
            for side in SIDES:
                score_col = f"{prefix}_{side}Score"
                fixed = float(fixed_lookup.loc[(asset, prefix, side)])
                out[f"{prefix}_{side}_FixedQ80Threshold"] = fixed
                progress = out["MinuteProgress"].astype(float)
                threshold = pd.Series(fixed, index=out.index, dtype=float)
                threshold.loc[progress < 0.34] = float(progress_lookup.loc[(asset, prefix, side, "early")])
                threshold.loc[(progress >= 0.34) & (progress < 0.67)] = float(
                    progress_lookup.loc[(asset, prefix, side, "middle")]
                )
                threshold.loc[progress >= 0.67] = float(progress_lookup.loc[(asset, prefix, side, "late")])
                out[f"{prefix}_{side}_ProgressQThreshold"] = threshold
                out[f"{prefix}_{side}_RollingQ85Threshold"] = causal_rolling_quantile(
                    out[score_col],
                    window="30min",
                    quantile=0.85,
                    min_periods=200,
                    expanding_fallback=True,
                ).fillna(fixed)
        out_frames[asset] = out
    return out_frames


def run_execute_result(
    frames: Mapping[str, pd.DataFrame],
    method: str,
    prefix: str,
    trigger: str,
):
    by_asset = {}
    for asset, df in frames.items():
        buy = run_side_backtest_threshold(
            df,
            side="BUY",
            signal_col=f"{prefix}_BUYScore",
            threshold_col=f"{prefix}_BUY_{trigger}Threshold",
            op=">=",
            minute_col="Minute",
            fallback="last",
        )
        sell = run_side_backtest_threshold(
            df,
            side="SELL",
            signal_col=f"{prefix}_SELLScore",
            threshold_col=f"{prefix}_SELL_{trigger}Threshold",
            op=">=",
            minute_col="Minute",
            fallback="last",
        )
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=build_full_backtest_result(buy, sell))
    name = f"{method} {trigger}"
    spec = FactorSpec(
        name=name,
        buy_signal_col=f"{prefix}_BUYScore",
        buy_threshold_col=f"{prefix}_BUY_{trigger}Threshold",
        buy_op=">=",
        sell_signal_col=f"{prefix}_SELLScore",
        sell_threshold_col=f"{prefix}_SELL_{trigger}Threshold",
        sell_op=">=",
        fallback="last",
    )
    return make_multi_asset_result(name, by_asset, spec=spec)


def build_execution_specs() -> dict[str, str]:
    specs = {f"M10.4 Percentile": M104_PREFIX}
    for method, prefix in method_display_names().items():
        specs[f"Fusion M10.4 + {method}"] = f"FusionM104_{prefix}"
    return specs


def build_execution_results(frames: Mapping[str, pd.DataFrame], specs: Mapping[str, str]) -> dict[str, object]:
    results = {}
    for method, prefix in specs.items():
        for trigger in TRIGGERS:
            result = run_execute_result(frames, method, prefix, trigger)
            results[result.factor_name] = result
    return results


def comparison_tables(results: Mapping[str, object], out_dir: Path, prefix: str):
    paths = ensure_dirs(out_dir)
    overall = compare_experiments_overall(results)
    per_asset = compare_experiments_per_asset(results)
    trigger = pd.concat(
        [trigger_rate_table(result).assign(Experiment=name) for name, result in results.items()],
        ignore_index=True,
    )
    overall.to_csv(paths["tables"] / f"{prefix}_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / f"{prefix}_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / f"{prefix}_trigger_fallback.csv", index=False)
    return overall, per_asset, trigger


def best_by_family(validation_overall: pd.DataFrame, full_overall: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for family in ["M10.4 Percentile"] + [f"Fusion M10.4 + {m}" for m in method_display_names()]:
        subset = validation_overall[validation_overall["Experiment"].str.startswith(family)]
        if subset.empty:
            continue
        best = subset.sort_values("Spread_Improve", ascending=False).iloc[0]
        full_match = full_overall[full_overall["Experiment"] == best["Experiment"]]
        rows.append(
            {
                "Family": family,
                "BestValidationExperiment": best["Experiment"],
                "ValidationSpreadImprove": float(best["Spread_Improve"]),
                "FullSpreadImprove": float(full_match["Spread_Improve"].iloc[0]) if not full_match.empty else np.nan,
            }
        )
    return pd.DataFrame(rows)


def load_reference_table() -> pd.DataFrame:
    rows = []
    method2_validation = METHOD2_DIR / "tables" / "method2_execute_validation_overall.csv"
    method2_full = METHOD2_DIR / "tables" / "method2_execute_full_overall.csv"
    if method2_validation.exists():
        df = pd.read_csv(method2_validation)
        rows.extend(df.assign(Source="Method2 ML execute", Scope="Validation").to_dict("records"))
    if method2_full.exists():
        df = pd.read_csv(method2_full)
        rows.extend(df.assign(Source="Method2 ML execute", Scope="Full").to_dict("records"))
    for scope in ["validation", "full"]:
        path = M9_DIR / "tables" / f"{scope}_overall_comparison.csv"
        if path.exists():
            df = pd.read_csv(path)
            keep = df[df["Experiment"].isin(["M10.4 Context-Aware Conflict Fusion", "M9 TrainIC PredictiveUrgency Rescue"])]
            rows.extend(keep.assign(Source="Handcrafted final branch", Scope=scope.title()).to_dict("records"))
    cols = ["Source", "Scope", "Experiment", "Buy_Improve", "Sell_Improve", "Spread_Improve"]
    return pd.DataFrame(rows)[cols] if rows else pd.DataFrame(columns=cols)


def plot_validation_comparison(validation_overall: pd.DataFrame) -> None:
    fig_dir = ensure_dirs(OUT_DIR)["figures"]
    plot_df = validation_overall.sort_values("Spread_Improve", ascending=False).head(14)
    x = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(12.5, 5.4))
    ax.bar(x - 0.25, plot_df["Buy_Improve"], width=0.25, color="tab:green", alpha=0.82, label="BUY")
    ax.bar(x, plot_df["Sell_Improve"], width=0.25, color="tab:red", alpha=0.82, label="SELL")
    ax.bar(x + 0.25, plot_df["Spread_Improve"], width=0.25, color="tab:blue", alpha=0.82, label="SPREAD")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=28, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title("M10.4 + Method2 ML Fusion | Validation Execute")
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "validation_fusion_method_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def plot_correlation_summary(corr: pd.DataFrame) -> None:
    fig_dir = ensure_dirs(OUT_DIR)["figures"]
    val = corr[corr["Split"] == "Validation"].copy()
    summary = (
        val.groupby("Method", as_index=False)
        .agg(RawSpearman=("RawSpearman", "mean"), PctSpearman=("PctSpearman", "mean"))
        .sort_values("PctSpearman", ascending=False)
    )
    x = np.arange(len(summary))
    fig, ax = plt.subplots(figsize=(9.5, 4.5))
    ax.bar(x - 0.18, summary["RawSpearman"], width=0.36, label="Raw Spearman", color="tab:gray", alpha=0.78)
    ax.bar(x + 0.18, summary["PctSpearman"], width=0.36, label="Percentile Spearman", color="tab:blue", alpha=0.82)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(summary["Method"], rotation=20, ha="right")
    ax.set_ylabel("Mean correlation across asset-side")
    ax.set_title("Validation Correlation: M10.4 vs ML Scores")
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "validation_m104_ml_correlation_summary.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_report(
    validation_overall: pd.DataFrame,
    full_overall: pd.DataFrame,
    best_table: pd.DataFrame,
    corr: pd.DataFrame,
    reference: pd.DataFrame,
) -> None:
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    corr_summary = (
        corr[corr["Split"] == "Validation"]
        .groupby("Method", as_index=False)
        .agg(
            MeanPctSpearman=("PctSpearman", "mean"),
            MedianPctSpearman=("PctSpearman", "median"),
            MeanRawSpearman=("RawSpearman", "mean"),
        )
        .sort_values("MeanPctSpearman", ascending=False)
    )
    lines = [
        "# M10.4 + Method2 ML Fusion",
        "",
        "## Goal",
        "",
        "Check whether Method 2 ML scores add information beyond the handcrafted M10.4 signal. All scores are normalized by train-only empirical percentiles before equal-weight fusion.",
        "",
        "## Normalization",
        "",
        "- M10.4 score and each ML score are mapped to 0-1 using only that asset/side's train distribution.",
        "- Fusion score = `0.5 * M10.4_percentile + 0.5 * ML_percentile`.",
        "- Execution uses the same causal trigger families as Method 2: FixedQ80, ProgressQ, RollingQ85.",
        "",
        "## Headline",
        "",
        f"Best validation fusion/standalone result: `{best['Experiment']}` with spread improvement `{best['Spread_Improve']:.6f}`.",
        "",
        "## Validation Execute Results",
        "",
        validation_overall.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Full Execute Results",
        "",
        full_overall.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Best Trigger By Family",
        "",
        best_table.to_markdown(index=False),
        "",
        "## M10.4 vs ML Correlation Summary",
        "",
        corr_summary.to_markdown(index=False),
        "",
        "## Reference Results",
        "",
        reference.sort_values(["Scope", "Spread_Improve"], ascending=[True, False]).to_markdown(index=False)
        if not reference.empty
        else "No reference table found.",
        "",
        "## Interpretation",
        "",
        "- Low or moderate correlation means the equal-weight fusion may add complementary timing information.",
        "- If fusion underperforms the best ML-only execute result, the ML score is already carrying the useful M10.4-like structure or the average dilutes sharp stopping signals.",
        "- If M10.4 percentile alone is competitive, then the train-only percentile trigger is a useful fair comparison to the old handcrafted threshold.",
        "",
    ]
    (OUT_DIR / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    log("loading Method 2 cached scores")
    frames = load_cached_score_frames()
    frames = add_percentile_and_fusion_scores(frames)

    corr = correlation_table(frames)
    corr.to_csv(paths["tables"] / "m104_ml_score_correlation.csv", index=False)
    score_distribution_table(frames).to_csv(paths["tables"] / "fusion_score_distribution.csv", index=False)
    plot_correlation_summary(corr)

    specs = build_execution_specs()
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    thresholds = train_thresholds(train_frames, specs)
    thresholds.to_csv(paths["tables"] / "fusion_execute_thresholds.csv", index=False)
    execute_frames = add_threshold_columns(frames, thresholds, specs)
    _, execute_validation_frames = split_asset_frames_by_minutes(execute_frames)

    log("running causal execution for M10.4 percentile and equal-weight fusions")
    full_results = build_execution_results(execute_frames, specs)
    validation_results = build_execution_results(execute_validation_frames, specs)
    full_overall, _, _ = comparison_tables(full_results, OUT_DIR, "full_fusion_execute")
    validation_overall, _, _ = comparison_tables(validation_results, OUT_DIR, "validation_fusion_execute")
    best_table = best_by_family(validation_overall, full_overall)
    best_table.to_csv(paths["tables"] / "best_fusion_trigger_by_family.csv", index=False)
    plot_validation_comparison(validation_overall)

    full_upper = run_upper_line_experiment(execute_frames)
    validation_upper = run_upper_line_experiment(execute_validation_frames)
    log("saving result bundles")
    for name, result in full_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"full_{safe_name(name)}",
            save_dashboard=False,
            upper_result=full_upper,
            scope_label="Full sample",
        )
    for name, result in validation_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"validation_{safe_name(name)}",
            save_dashboard=False,
            upper_result=validation_upper,
            scope_label="Validation split",
        )

    reference = load_reference_table()
    reference.to_csv(paths["tables"] / "reference_results.csv", index=False)
    write_report(validation_overall, full_overall, best_table, corr, reference)
    print("ML + M10.4 fusion complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).head(12).to_string(index=False))


if __name__ == "__main__":
    main()
