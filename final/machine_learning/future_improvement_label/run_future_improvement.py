"""Method 2 ML experiment: learn whether executing now beats waiting.

Compared with negative_regret_label, this label is closer to a sequential
execution problem.  For each tick, it asks whether the current price is better
than the typical remaining price in this minute:

BUY label  = (remaining median ask - current ask) / train median spread
SELL label = (current bid - remaining median bid) / train median spread

Higher score means "execute now is attractive".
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
    build_baseline_results,
    chosen_progress_table,
    comparison_tables as score_comparison_tables,
    fit_models_and_score,
    plot_chosen_progress,
    plot_comparison,
    plot_score_distribution,
    prepare_frames,
    raw_feature_distribution_table,
    score_diagnostics_table,
    split_summary_table,
    upper_capture_ratio_table,
)


OUT_DIR = Path(__file__).resolve().parent
TRIGGER_SPECS = ["FixedQ80", "ProgressQ", "RollingQ85"]
SCORE_CACHE_PREFIX = "future_improvement_score_signals"
METHOD2_MODEL_SPECS = {method.replace("NegativeRegret", "FutureImprove"): prefix for method, prefix in MODEL_SPECS.items()}


def log(message: str) -> None:
    print(f"[future_improvement] {message}", flush=True)


def _remaining_median(series: pd.Series, minute: pd.Series) -> pd.Series:
    """Median from the current tick through the end of its minute."""
    pieces = []
    for _, group in series.groupby(minute, sort=True):
        rev = group.iloc[::-1].expanding(min_periods=1).median().iloc[::-1]
        pieces.append(rev)
    return pd.concat(pieces).sort_index()


def _remaining_min(series: pd.Series, minute: pd.Series) -> pd.Series:
    pieces = []
    for _, group in series.groupby(minute, sort=True):
        rev = group.iloc[::-1].cummin().iloc[::-1]
        pieces.append(rev)
    return pd.concat(pieces).sort_index()


def _remaining_max(series: pd.Series, minute: pd.Series) -> pd.Series:
    pieces = []
    for _, group in series.groupby(minute, sort=True):
        rev = group.iloc[::-1].cummax().iloc[::-1]
        pieces.append(rev)
    return pd.concat(pieces).sort_index()


def add_future_improvement_labels(
    frames: Mapping[str, pd.DataFrame],
    train_frames: Mapping[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        if "Time_dt" in out.index.names:
            out = out.reset_index(drop=True)
        out = out.sort_values(["Minute", "Time_dt"], kind="stable")
        train_spread = train_frames[asset]["Spread"].replace([np.inf, -np.inf], np.nan).dropna()
        spread_scale = float(train_spread.median()) if not train_spread.empty else 1.0
        spread_scale = max(spread_scale, EPS)

        ask = out["AskPrice_1"].astype(float)
        bid = out["BidPrice_1"].astype(float)
        minute = out["Minute"]
        remaining_median_ask = _remaining_median(ask, minute)
        remaining_median_bid = _remaining_median(bid, minute)
        remaining_min_ask = _remaining_min(ask, minute)
        remaining_max_bid = _remaining_max(bid, minute)

        buy_label = (remaining_median_ask - ask) / spread_scale
        sell_label = (bid - remaining_median_bid) / spread_scale
        buy_future_best_regret = ask - remaining_min_ask
        sell_future_best_regret = remaining_max_bid - bid

        out["ML_BUYLabel"] = buy_label
        out["ML_SELLLabel"] = sell_label
        out["ML_BUYRegret"] = -buy_label
        out["ML_SELLRegret"] = -sell_label
        out["FutureMedianAskFromNow"] = remaining_median_ask
        out["FutureMedianBidFromNow"] = remaining_median_bid
        out["FutureBestAskFromNow"] = remaining_min_ask
        out["FutureBestBidFromNow"] = remaining_max_bid
        out["ML_BUYFutureBestRegret"] = buy_future_best_regret
        out["ML_SELLFutureBestRegret"] = sell_future_best_regret
        out["ML_BUYNearUpperExact"] = buy_future_best_regret <= EPS
        out["ML_SELLNearUpperExact"] = sell_future_best_regret <= EPS
        out["ML_BUYNearUpperLoose"] = buy_future_best_regret <= 0.10 * spread_scale
        out["ML_SELLNearUpperLoose"] = sell_future_best_regret <= 0.10 * spread_scale
        out["ML_LabelSpreadScale"] = spread_scale
        out_frames[asset] = out
    return out_frames


def prepare_future_frames() -> dict[str, pd.DataFrame]:
    frames, _, _ = prepare_frames()
    train_frames, _ = split_asset_frames_by_minutes(frames)
    frames = add_future_improvement_labels(frames, train_frames)
    return frames


def score_columns() -> list[str]:
    out = []
    for prefix in METHOD2_MODEL_SPECS.values():
        out.extend([f"{prefix}_BUYScore", f"{prefix}_SELLScore"])
    return out


def cache_score_signals(frames: Mapping[str, pd.DataFrame]) -> None:
    data_dir = ensure_dirs(OUT_DIR)["data"]
    base_cols = [
        "Time",
        "Time_dt",
        "Minute",
        "BidPrice_1",
        "AskPrice_1",
        "Spread",
        "MidPrice",
        "MinuteProgress",
        "ContextOpportunityUrgency_BUYScore",
        "ContextOpportunityUrgency_SELLScore",
        "ML_BUYLabel",
        "ML_SELLLabel",
        "ML_BUYRegret",
        "ML_SELLRegret",
        "ML_BUYFutureBestRegret",
        "ML_SELLFutureBestRegret",
        "ML_BUYNearUpperExact",
        "ML_SELLNearUpperExact",
        "ML_BUYNearUpperLoose",
        "ML_SELLNearUpperLoose",
    ]
    for asset, df in frames.items():
        cols = [col for col in base_cols + score_columns() if col in df.columns]
        df[cols].to_csv(
            data_dir / f"{SCORE_CACHE_PREFIX}_{asset}.csv.gz",
            index=False,
            compression="gzip",
        )


def train_score_thresholds(train_frames: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    progress_bins = [
        ("early", 0.0, 0.34, 0.90),
        ("middle", 0.34, 0.67, 0.80),
        ("late", 0.67, 1.01, 0.65),
    ]
    for asset, train in train_frames.items():
        for method, prefix in METHOD2_MODEL_SPECS.items():
            for side in ["BUY", "SELL"]:
                score_col = f"{prefix}_{side}Score"
                score = train[score_col].replace([np.inf, -np.inf], np.nan).dropna()
                fixed = float(score.quantile(0.80)) if not score.empty else np.nan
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
                        "Rows": int(score.shape[0]),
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
                        "Threshold": fixed,
                        "Rows": int(score.shape[0]),
                    }
                )
    return pd.DataFrame(rows)


def add_execute_threshold_columns(
    frames: Mapping[str, pd.DataFrame],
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
        for method, prefix in METHOD2_MODEL_SPECS.items():
            for side in ["BUY", "SELL"]:
                score_col = f"{prefix}_{side}Score"
                fixed = float(fixed_lookup.loc[(asset, prefix, side)])
                out[f"{prefix}_{side}_FixedQ80Threshold"] = fixed

                progress_threshold = pd.Series(fixed, index=out.index, dtype=float)
                progress = out["MinuteProgress"].astype(float)
                progress_threshold.loc[progress < 0.34] = float(progress_lookup.loc[(asset, prefix, side, "early")])
                progress_threshold.loc[(progress >= 0.34) & (progress < 0.67)] = float(
                    progress_lookup.loc[(asset, prefix, side, "middle")]
                )
                progress_threshold.loc[progress >= 0.67] = float(progress_lookup.loc[(asset, prefix, side, "late")])
                out[f"{prefix}_{side}_ProgressQThreshold"] = progress_threshold
                out[f"{prefix}_{side}_RollingQ85Threshold"] = causal_rolling_quantile(
                    out[score_col],
                    window="30min",
                    quantile=0.85,
                    min_periods=200,
                    expanding_fallback=True,
                ).fillna(fixed)
        out_frames[asset] = out
    return out_frames


def run_execute_result(frames: Mapping[str, pd.DataFrame], method: str, prefix: str, trigger: str):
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
    for method, prefix in METHOD2_MODEL_SPECS.items():
        for trigger in TRIGGER_SPECS:
            result = run_execute_result(frames, method, prefix, trigger)
            results[result.factor_name] = result
    return results


def execute_comparison_tables(results: Mapping[str, object], out_dir: Path, prefix: str):
    paths = ensure_dirs(out_dir)
    overall = compare_experiments_overall(results)
    per_asset = compare_experiments_per_asset(results)
    trigger = pd.concat(
        [trigger_rate_table(result).assign(Experiment=name) for name, result in results.items()],
        ignore_index=True,
    )
    overall.to_csv(paths["tables"] / f"{prefix}_execute_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / f"{prefix}_execute_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / f"{prefix}_execute_trigger_fallback.csv", index=False)
    return overall, per_asset, trigger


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


def best_execute_table(validation_overall: pd.DataFrame, full_overall: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for method in METHOD2_MODEL_SPECS:
        candidates = validation_overall[validation_overall["Experiment"].str.startswith(f"Execute {method}")]
        if candidates.empty:
            continue
        best = candidates.sort_values("Spread_Improve", ascending=False).iloc[0]
        full_match = full_overall[full_overall["Experiment"] == best["Experiment"]]
        rows.append(
            {
                "Method": method,
                "BestValidationExecuteExperiment": best["Experiment"],
                "ValidationSpreadImprove": float(best["Spread_Improve"]),
                "FullSpreadImprove": float(full_match["Spread_Improve"].iloc[0]) if not full_match.empty else np.nan,
            }
        )
    return pd.DataFrame(rows)


def write_report(
    score_validation: pd.DataFrame,
    execute_validation: pd.DataFrame,
    score_full: pd.DataFrame,
    execute_full: pd.DataFrame,
    best_execute: pd.DataFrame,
) -> None:
    best_score = score_validation.sort_values("Spread_Improve", ascending=False).iloc[0]
    best_execute_row = execute_validation.sort_values("Spread_Improve", ascending=False).iloc[0]
    lines = [
        "# Future Improvement Label ML",
        "",
        "## Label",
        "",
        "This method changes the supervised target from absolute upper-line regret to a now-vs-wait value.",
        "",
        "- BUY label = `(remaining median ask from current tick - current ask) / train median spread`.",
        "- SELL label = `(current bid - remaining median bid from current tick) / train median spread`.",
        "- Higher score means current execution is better than the typical remaining opportunity in the minute.",
        "",
        "All model features are still current/past tick features; future prices are used only as supervised labels.",
        "",
        "## Headline",
        "",
        f"Best score-test validation method: `{best_score['Experiment']}` with `{best_score['Spread_Improve']:.6f}`.",
        f"Best execute-test validation method: `{best_execute_row['Experiment']}` with `{best_execute_row['Spread_Improve']:.6f}`.",
        "",
        "## Score Test Validation",
        "",
        score_validation.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Execute Test Validation",
        "",
        execute_validation.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Score Test Full",
        "",
        score_full.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Execute Test Full",
        "",
        execute_full.sort_values("Spread_Improve", ascending=False).to_markdown(index=False),
        "",
        "## Best Execute Trigger By Model",
        "",
        best_execute.to_markdown(index=False),
        "",
    ]
    (OUT_DIR / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    log("preparing future-improvement labels")
    frames = prepare_future_frames()
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    label_dist = pd.concat(
        [split_summary_table(train_frames, "Train"), split_summary_table(validation_frames, "Validation")],
        ignore_index=True,
    )
    label_dist.to_csv(paths["tables"] / "method2_label_distribution.csv", index=False)
    raw_feature_distribution_table(train_frames, validation_frames).to_csv(
        paths["tables"] / "method2_feature_distribution.csv",
        index=False,
    )

    log("training four ML models and scoring all ticks")
    scored_frames, transform_stats, feature_importance = fit_models_and_score(frames, train_frames)
    transform_stats.to_csv(paths["tables"] / "method2_feature_transform_stats.csv", index=False)
    feature_importance.to_csv(paths["tables"] / "method2_feature_importance.csv", index=False)
    cache_score_signals(scored_frames)

    scored_train_frames, scored_validation_frames = split_asset_frames_by_minutes(scored_frames)
    frames_by_split = {"Train": scored_train_frames, "Validation": scored_validation_frames, "Full": scored_frames}
    score_diagnostics_table(frames_by_split, METHOD2_MODEL_SPECS).to_csv(paths["tables"] / "method2_score_diagnostics.csv", index=False)

    log("running score-test argmax diagnostics")
    score_full_results = {method: __import__(
        "final.machine_learning.negative_regret_label.score_test.run_score_test",
        fromlist=["run_ml_result"],
    ).run_ml_result(scored_frames, method, prefix) for method, prefix in METHOD2_MODEL_SPECS.items()}
    score_validation_results = {method: __import__(
        "final.machine_learning.negative_regret_label.score_test.run_score_test",
        fromlist=["run_ml_result"],
    ).run_ml_result(scored_validation_frames, method, prefix) for method, prefix in METHOD2_MODEL_SPECS.items()}
    score_full_all = {**build_baseline_results(scored_frames), **score_full_results}
    score_validation_all = {**build_baseline_results(scored_validation_frames), **score_validation_results}
    score_full_overall, score_full_per_asset, _ = score_comparison_tables(score_full_all, OUT_DIR, "score_full")
    score_validation_overall, score_validation_per_asset, _ = score_comparison_tables(score_validation_all, OUT_DIR, "score_validation")
    plot_comparison(score_validation_overall, OUT_DIR, "score_validation_method_comparison", "Method2 Score-Test Validation")
    plot_comparison(score_full_overall, OUT_DIR, "score_full_method_comparison", "Method2 Score-Test Full")
    plot_score_distribution(scored_validation_frames, METHOD2_MODEL_SPECS, OUT_DIR)

    score_full_upper = run_upper_line_experiment(scored_frames)
    score_validation_upper = run_upper_line_experiment(scored_validation_frames)
    for name, result in score_full_results.items():
        save_result_bundle(result, OUT_DIR, f"score_full_{safe_name(name)}", save_dashboard=False, upper_result=score_full_upper, scope_label="Full sample")
    for name, result in score_validation_results.items():
        save_result_bundle(result, OUT_DIR, f"score_validation_{safe_name(name)}", save_dashboard=False, upper_result=score_validation_upper, scope_label="Validation split")

    score_capture = pd.concat(
        [
            upper_capture_ratio_table(score_full_results, score_full_upper, "Full"),
            upper_capture_ratio_table(score_validation_results, score_validation_upper, "Validation"),
        ],
        ignore_index=True,
    )
    score_capture.to_csv(paths["tables"] / "method2_score_upper_capture_ratio.csv", index=False)

    full_progress = chosen_progress_table(score_full_results, {"Upper Line": score_full_upper}, scope="Full")
    validation_progress = chosen_progress_table(score_validation_results, {"Upper Line": score_validation_upper}, scope="Validation")
    pd.concat([full_progress, validation_progress], ignore_index=True).to_csv(paths["tables"] / "method2_score_chosen_tick_progress.csv", index=False)
    plot_chosen_progress(validation_progress, OUT_DIR, "score_validation")

    log("running causal execute tests")
    thresholds = train_score_thresholds(scored_train_frames)
    thresholds.to_csv(paths["tables"] / "method2_execute_thresholds.csv", index=False)
    execute_frames = add_execute_threshold_columns(scored_frames, thresholds)
    _, execute_validation_frames = split_asset_frames_by_minutes(execute_frames)
    execute_full_results = build_execute_results(execute_frames)
    execute_validation_results = build_execute_results(execute_validation_frames)
    execute_full_overall, execute_full_per_asset, execute_full_trigger = execute_comparison_tables(execute_full_results, OUT_DIR, "full")
    execute_validation_overall, execute_validation_per_asset, execute_validation_trigger = execute_comparison_tables(execute_validation_results, OUT_DIR, "validation")
    plot_execute_method_comparison(execute_validation_overall, OUT_DIR, "execute_validation_method_comparison", "Method2 Execute-Test Validation")
    plot_execute_method_comparison(execute_full_overall, OUT_DIR, "execute_full_method_comparison", "Method2 Execute-Test Full")

    execute_full_upper = run_upper_line_experiment(execute_frames)
    execute_validation_upper = run_upper_line_experiment(execute_validation_frames)
    for name, result in execute_full_results.items():
        save_result_bundle(result, OUT_DIR, f"execute_full_{safe_name(name)}", save_dashboard=False, upper_result=execute_full_upper, scope_label="Full sample")
    for name, result in execute_validation_results.items():
        save_result_bundle(result, OUT_DIR, f"execute_validation_{safe_name(name)}", save_dashboard=False, upper_result=execute_validation_upper, scope_label="Validation split")

    best_execute = best_execute_table(execute_validation_overall, execute_full_overall)
    best_execute.to_csv(paths["tables"] / "method2_best_execute_trigger_by_model.csv", index=False)
    score_validation_overall.assign(TestType="Method2ScoreTest").to_csv(paths["tables"] / "method2_score_validation_overall.csv", index=False)
    execute_validation_overall.assign(TestType="Method2ExecuteTest").to_csv(paths["tables"] / "method2_execute_validation_overall.csv", index=False)
    score_full_overall.to_csv(paths["tables"] / "method2_score_full_overall.csv", index=False)
    execute_full_overall.to_csv(paths["tables"] / "method2_execute_full_overall.csv", index=False)
    score_validation_per_asset.to_csv(paths["tables"] / "method2_score_validation_per_asset.csv", index=False)
    execute_validation_per_asset.to_csv(paths["tables"] / "method2_execute_validation_per_asset.csv", index=False)
    execute_validation_trigger.to_csv(paths["tables"] / "method2_execute_validation_trigger_fallback.csv", index=False)

    write_report(
        score_validation_overall,
        execute_validation_overall,
        score_full_overall,
        execute_full_overall,
        best_execute,
    )
    print("Future improvement label ML complete.")
    print(execute_validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
