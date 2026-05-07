"""Causal execution test for ML scores.

The score_test folder intentionally evaluates score quality with an oracle-like
within-minute argmax. This script turns the same model scores into a realistic
sequential trigger:

for each tick in a minute, if score_t >= threshold_t, execute immediately;
otherwise continue to the next tick and fallback to the last tick if needed.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[4]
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
    EPS,
    TICKERS,
    causal_rolling_quantile,
    ensure_dirs,
    make_multi_asset_result,
    run_upper_line_experiment,
    save_result_bundle,
    split_asset_frames_by_minutes,
)
from final.deep_fusion_research.run_deep_fusion_research import safe_name
from final.machine_learning.negative_regret_label.score_test.run_score_test import (
    MODEL_SPECS,
    fit_models_and_score,
    prepare_frames,
)


OUT_DIR = Path(__file__).resolve().parent
SCORE_TEST_DIR = OUT_DIR.parent / "score_test"
SCORE_CACHE_PREFIX = "ml_score_signals"

TRIGGER_SPECS = {
    "FixedQ80": "fixed train 80pct threshold",
    "ProgressQ": "train progress-bucket dynamic threshold",
    "RollingQ85": "causal rolling 85pct score threshold",
}


def log(message: str) -> None:
    print(f"[execute_test] {message}", flush=True)


def score_cache_path(asset: str) -> Path:
    return SCORE_TEST_DIR / "data" / f"{SCORE_CACHE_PREFIX}_{asset}.csv.gz"


def score_columns() -> list[str]:
    cols = []
    for prefix in MODEL_SPECS.values():
        cols.extend([f"{prefix}_BUYScore", f"{prefix}_SELLScore"])
    return cols


def cache_columns(df: pd.DataFrame) -> list[str]:
    base_cols = [
        "Time",
        "Time_dt",
        "Minute",
        "BidPrice_1",
        "AskPrice_1",
        "Spread",
        "MidPrice",
        "MinuteProgress",
        "ML_BUYRegret",
        "ML_SELLRegret",
        "ML_BUYLabel",
        "ML_SELLLabel",
        "ML_BUYNearUpperExact",
        "ML_SELLNearUpperExact",
        "ML_BUYNearUpperLoose",
        "ML_SELLNearUpperLoose",
    ]
    return [col for col in base_cols + score_columns() if col in df.columns]


def write_score_cache(frames: Mapping[str, pd.DataFrame]) -> None:
    data_dir = ensure_dirs(SCORE_TEST_DIR)["data"]
    for asset, df in frames.items():
        df[cache_columns(df)].to_csv(
            data_dir / f"{SCORE_CACHE_PREFIX}_{asset}.csv.gz",
            index=False,
            compression="gzip",
        )


def load_score_cache() -> dict[str, pd.DataFrame] | None:
    paths = [score_cache_path(asset) for asset in TICKERS]
    if not all(path.exists() for path in paths):
        return None
    frames = {}
    for asset, path in zip(TICKERS, paths):
        df = pd.read_csv(path, compression="gzip")
        for col in ["Time_dt", "Minute"]:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        df = df.sort_values(["Minute", "Time_dt"], kind="stable").copy()
        if "Time_dt" in df.columns:
            df = df.set_index("Time_dt", drop=False)
        frames[asset] = df
    return frames


def load_or_create_scored_frames() -> dict[str, pd.DataFrame]:
    cached = load_score_cache()
    if cached is not None:
        log("loaded cached per-tick model scores from score_test/data")
        return cached
    log("score cache not found; rebuilding score_test model scores once")
    frames, _, _ = prepare_frames()
    train_frames, _ = split_asset_frames_by_minutes(frames)
    scored_frames, _, _ = fit_models_and_score(frames, train_frames)
    write_score_cache(scored_frames)
    return scored_frames


def train_score_thresholds(train_frames: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    progress_bins = [
        ("early", 0.0, 0.34, 0.90),
        ("middle", 0.34, 0.67, 0.80),
        ("late", 0.67, 1.01, 0.65),
    ]
    for asset, train in train_frames.items():
        for method, prefix in MODEL_SPECS.items():
            for side in ["BUY", "SELL"]:
                score_col = f"{prefix}_{side}Score"
                score = train[score_col].replace([np.inf, -np.inf], np.nan).dropna()
                fixed_q80 = float(score.quantile(0.80)) if not score.empty else np.nan
                rows.append(
                    {
                        "Asset": asset,
                        "Method": method,
                        "Prefix": prefix,
                        "Side": side,
                        "Trigger": "FixedQ80",
                        "Bucket": "all",
                        "Quantile": 0.80,
                        "Threshold": fixed_q80,
                        "Rows": int(score.shape[0]),
                    }
                )
                for bucket, lo, hi, q in progress_bins:
                    mask = (train["MinuteProgress"] >= lo) & (train["MinuteProgress"] < hi)
                    bucket_score = train.loc[mask, score_col].replace([np.inf, -np.inf], np.nan).dropna()
                    threshold = float(bucket_score.quantile(q)) if len(bucket_score) >= 100 else fixed_q80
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
                            "Rows": int(bucket_score.shape[0]),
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
                        "Threshold": fixed_q80,
                        "Rows": int(score.shape[0]),
                    }
                )
    return pd.DataFrame(rows)


def add_execute_threshold_columns(
    frames: Mapping[str, pd.DataFrame],
    train_frames: Mapping[str, pd.DataFrame],
    thresholds: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    fixed_lookup = thresholds[
        (thresholds["Trigger"] == "FixedQ80") & (thresholds["Bucket"] == "all")
    ].set_index(["Asset", "Prefix", "Side"])["Threshold"]
    progress_lookup = thresholds[thresholds["Trigger"] == "ProgressQ"].set_index(
        ["Asset", "Prefix", "Side", "Bucket"]
    )["Threshold"]

    for asset, df in frames.items():
        out = df.copy()
        if "Time_dt" in out.index.names:
            out = out.reset_index(drop=True)
        out = out.sort_values(["Minute", "Time_dt"], kind="stable")
        if "Time_dt" in out.columns:
            out = out.set_index("Time_dt", drop=False)
        for method, prefix in MODEL_SPECS.items():
            for side in ["BUY", "SELL"]:
                score_col = f"{prefix}_{side}Score"
                fixed_threshold = float(fixed_lookup.loc[(asset, prefix, side)])
                out[f"{prefix}_{side}_FixedQ80Threshold"] = fixed_threshold

                progress_threshold = pd.Series(fixed_threshold, index=out.index, dtype=float)
                early = float(progress_lookup.loc[(asset, prefix, side, "early")])
                middle = float(progress_lookup.loc[(asset, prefix, side, "middle")])
                late = float(progress_lookup.loc[(asset, prefix, side, "late")])
                progress = out["MinuteProgress"].astype(float)
                progress_threshold.loc[progress < 0.34] = early
                progress_threshold.loc[(progress >= 0.34) & (progress < 0.67)] = middle
                progress_threshold.loc[progress >= 0.67] = late
                out[f"{prefix}_{side}_ProgressQThreshold"] = progress_threshold

                rolling = causal_rolling_quantile(
                    out[score_col],
                    window="30min",
                    quantile=0.85,
                    min_periods=200,
                    expanding_fallback=True,
                ).fillna(fixed_threshold)
                out[f"{prefix}_{side}_RollingQ85Threshold"] = rolling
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
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    name = f"Execute {method} {trigger}"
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


def build_execute_results(frames: Mapping[str, pd.DataFrame]) -> dict[str, object]:
    results = {}
    for method, prefix in MODEL_SPECS.items():
        for trigger in TRIGGER_SPECS:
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


def load_score_test_overall(scope: str) -> pd.DataFrame:
    path = SCORE_TEST_DIR / "tables" / f"{scope}_overall_comparison.csv"
    out = pd.read_csv(path)
    out.insert(0, "TestType", "ScoreTestArgmax")
    return out


def execute_overall_for_summary(overall: pd.DataFrame) -> pd.DataFrame:
    out = overall.copy()
    out.insert(0, "TestType", "ExecuteTestSequential")
    return out


def score_test_cumulative_path(scope: str, method: str) -> Path:
    return SCORE_TEST_DIR / "data" / f"{scope}_{safe_name(method)}_cumulative_vs_upper.csv"


def execute_cumulative_path(scope: str, result_name: str) -> Path:
    return OUT_DIR / "data" / f"{scope}_{safe_name(result_name)}_cumulative_vs_upper.csv"


def plot_execute_vs_score_vs_upper(
    scope: str,
    method: str,
    execute_result_name: str,
    out_dir: Path,
) -> None:
    score_path = score_test_cumulative_path(scope, method)
    execute_path = execute_cumulative_path(scope, execute_result_name)
    if not score_path.exists() or not execute_path.exists():
        return
    score_df = pd.read_csv(score_path)
    execute_df = pd.read_csv(execute_path)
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
            s = score_df[score_df["Asset"] == asset]
            e = execute_df[execute_df["Asset"] == asset]
            if s.empty or e.empty:
                ax.set_axis_off()
                continue
            ax.plot(s["Step"], s[f"{metric}_TWAP_CumImprove"], color="black", linewidth=1.0, label="TWAP")
            ax.plot(s["Step"], s[f"{metric}_Upper_CumImprove"], color="tab:green", linewidth=1.5, label="Upper line")
            ax.plot(s["Step"], s[f"{metric}_Adaptive_CumImprove"], color="tab:purple", linewidth=1.3, label="Score test argmax")
            ax.plot(e["Step"], e[f"{metric}_Adaptive_CumImprove"], color="tab:blue", linewidth=1.3, label="Execute test")
            ax.axhline(0, color="black", linewidth=0.7, alpha=0.35)
            if row_idx == 0:
                ax.set_title(asset)
            if col_idx == 0:
                ax.set_ylabel(ylabel)
            if row_idx == len(metrics) - 1:
                ax.set_xlabel(f"{scope.title()} minute trade count")
            ax.grid(True, alpha=0.22)
            if row_idx == 0 and col_idx == 0:
                ax.legend(fontsize=8)
    fig.suptitle(f"{scope.title()} | {method} | Score Test vs Execute Test")
    fig.tight_layout()
    fig.savefig(
        fig_dir / f"{scope}_{safe_name(method)}_score_vs_execute_vs_upper.png",
        dpi=160,
        bbox_inches="tight",
    )
    plt.close(fig)


def save_best_execute_vs_score_plots(
    validation_overall: pd.DataFrame,
    full_overall: pd.DataFrame,
    out_dir: Path,
) -> pd.DataFrame:
    rows = []
    for method in MODEL_SPECS:
        candidates = validation_overall[validation_overall["Experiment"].str.startswith(f"Execute {method}")]
        if candidates.empty:
            continue
        best = candidates.sort_values("Spread_Improve", ascending=False).iloc[0]
        best_name = str(best["Experiment"])
        rows.append(
            {
                "Method": method,
                "BestValidationExecuteExperiment": best_name,
                "ValidationSpreadImprove": float(best["Spread_Improve"]),
            }
        )
        plot_execute_vs_score_vs_upper("validation", method, best_name, out_dir)
        full_match = full_overall[full_overall["Experiment"] == best_name]
        if not full_match.empty:
            rows[-1]["FullSpreadImprove"] = float(full_match["Spread_Improve"].iloc[0])
            plot_execute_vs_score_vs_upper("full", method, best_name, out_dir)
    best_table = pd.DataFrame(rows)
    best_table.to_csv(ensure_dirs(out_dir)["tables"] / "best_execute_trigger_by_model.csv", index=False)
    return best_table


def plot_execute_method_comparison(overall: pd.DataFrame, out_dir: Path, prefix: str, title: str) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.sort_values("Spread_Improve", ascending=False).head(12)
    x = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.bar(x - 0.25, plot_df["Buy_Improve"], width=0.25, label="BUY", color="tab:green", alpha=0.82)
    ax.bar(x, plot_df["Sell_Improve"], width=0.25, label="SELL", color="tab:red", alpha=0.82)
    ax.bar(x + 0.25, plot_df["Spread_Improve"], width=0.25, label="SPREAD", color="tab:blue", alpha=0.82)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=28, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title(title)
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_report(
    validation_overall: pd.DataFrame,
    full_overall: pd.DataFrame,
    best_table: pd.DataFrame,
    validation_summary: pd.DataFrame,
) -> None:
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    lines = [
        "# ML Execute Test",
        "",
        "## Goal",
        "",
        "Convert score_test model scores into a causal sequential execution process. At each tick, the strategy only sees current and past information. It executes immediately when the current score crosses a pre-calibrated or causal threshold; otherwise it keeps waiting until fallback at the last tick.",
        "",
        "## Trigger Methods",
        "",
        "- `FixedQ80`: per asset/side/model train 80% score quantile.",
        "- `ProgressQ`: train progress-bucket thresholds. Early uses q90, middle uses q80, late uses q65.",
        "- `RollingQ85`: causal rolling 30-minute q85 threshold on past scores, filled by train q80 during warmup.",
        "",
        "## Headline",
        "",
        f"Best validation execute test: `{best['Experiment']}` with spread improvement `{best['Spread_Improve']:.6f}`.",
        "",
        "## Validation Overall",
        "",
        validation_overall.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Full Overall",
        "",
        full_overall.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Best Execute Trigger By Model",
        "",
        best_table.to_markdown(index=False),
        "",
        "## Score Test vs Execute Test Summary",
        "",
        validation_summary.sort_values(["TestType", "Spread_Improve"], ascending=[True, False]).to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- The execute_test results are the causal version: no within-minute argmax is allowed.",
        "- The gap between score_test and execute_test measures how much performance was coming from the oracle choice of the highest score after seeing the whole minute.",
        "- If a model has strong score_test performance but weak execute_test performance, the score can rank good ticks but the stopping threshold is not yet converting that score efficiently.",
        "- ProgressQ is designed to be more execution-aware: it is stricter early and easier to trigger late, reducing both premature trades and last-tick fallback.",
        "",
    ]
    (OUT_DIR / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    scored_frames = load_or_create_scored_frames()
    train_frames, validation_frames = split_asset_frames_by_minutes(scored_frames)

    thresholds = train_score_thresholds(train_frames)
    thresholds.to_csv(paths["tables"] / "execute_thresholds.csv", index=False)
    scored_frames = add_execute_threshold_columns(scored_frames, train_frames, thresholds)
    train_frames, validation_frames = split_asset_frames_by_minutes(scored_frames)

    log("running sequential execute tests")
    full_results = build_execute_results(scored_frames)
    validation_results = build_execute_results(validation_frames)

    full_overall, full_per_asset, full_trigger = comparison_tables(full_results, OUT_DIR, "full")
    validation_overall, validation_per_asset, validation_trigger = comparison_tables(validation_results, OUT_DIR, "validation")
    plot_execute_method_comparison(full_overall, OUT_DIR, "full_execute_method_comparison", "Execute Test Full-Sample Comparison")
    plot_execute_method_comparison(validation_overall, OUT_DIR, "validation_execute_method_comparison", "Execute Test Validation Comparison")

    full_upper = run_upper_line_experiment(scored_frames)
    validation_upper = run_upper_line_experiment(validation_frames)
    log("saving execute result bundles")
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

    best_table = save_best_execute_vs_score_plots(validation_overall, full_overall, OUT_DIR)
    validation_score = load_score_test_overall("validation")
    validation_summary = pd.concat(
        [validation_score, execute_overall_for_summary(validation_overall)],
        ignore_index=True,
    )
    validation_summary.to_csv(paths["tables"] / "validation_score_test_vs_execute_test_summary.csv", index=False)

    full_score = load_score_test_overall("full")
    full_summary = pd.concat(
        [full_score, execute_overall_for_summary(full_overall)],
        ignore_index=True,
    )
    full_summary.to_csv(paths["tables"] / "full_score_test_vs_execute_test_summary.csv", index=False)

    full_per_asset.to_csv(paths["tables"] / "full_per_asset_comparison.csv", index=False)
    validation_per_asset.to_csv(paths["tables"] / "validation_per_asset_comparison.csv", index=False)
    full_trigger.to_csv(paths["tables"] / "full_trigger_fallback.csv", index=False)
    validation_trigger.to_csv(paths["tables"] / "validation_trigger_fallback.csv", index=False)

    write_report(validation_overall, full_overall, best_table, validation_summary)
    print("ML execute test complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
