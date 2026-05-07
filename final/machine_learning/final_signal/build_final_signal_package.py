"""Build a self-contained package for the final selected ML signal.

Final selected signal:
    Execute ML1 Ridge FutureImprove Ranker ProgressQ

This script does not retrain models or rerun execution.  It gathers the
already-generated Method 2 outputs, recomputes train/validation/full summary
metrics from saved execution details, and creates presentation-ready plots.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from exec_framework import plot_compact_dashboard
from exec_framework.backtest import SideBacktestResult
from exec_framework.experiment import AssetBacktestResult, FactorSpec
from exec_framework.metrics import build_full_backtest_result
from final.common.final_utils import make_multi_asset_result
from exec_framework.plotting import plot_cumulative_by_asset


SOURCE_DIR = PROJECT_ROOT / "final" / "machine_learning" / "future_improvement_label"
SUMMARY_DIR = PROJECT_ROOT / "final" / "machine_learning" / "summary_plots"
OUT_DIR = Path(__file__).resolve().parent
TICKERS = ["AMZN", "GOOG", "INTC", "MSFT"]
SIDES = ["BUY", "SELL"]
SPLITS = ["train", "validation", "full"]
PREFIX = "execute_ml1_ridge_futureimprove_ranker_progressq"
DISPLAY_NAME = "Execute ML1 Ridge FutureImprove Ranker ProgressQ"


def ensure_dirs() -> dict[str, Path]:
    paths = {
        "base": OUT_DIR,
        "tables": OUT_DIR / "tables",
        "figures": OUT_DIR / "figures",
        "data": OUT_DIR / "data",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def source_data_path(scope: str, asset: str, side: str) -> Path:
    side_l = side.lower()
    return SOURCE_DIR / "data" / f"execute_{scope}_{PREFIX}_{asset}_{side_l}_exec.csv"


def load_exec(scope: str, asset: str, side: str) -> pd.DataFrame:
    if scope == "train":
        full = pd.read_csv(source_data_path("full", asset, side), parse_dates=["minute", "exec_time"])
        split = int(len(full) * 2.0 / 3.0)
        return full.iloc[:split].copy().reset_index(drop=True)
    return pd.read_csv(source_data_path(scope, asset, side), parse_dates=["minute", "exec_time"])


def load_score_features(asset: str, scope: str) -> pd.DataFrame:
    df = pd.read_csv(
        OUT_DIR / "data" / f"final_signal_score_features_{asset}.csv.gz",
        compression="gzip",
        parse_dates=["Time_dt", "Minute"],
    )
    df = df.sort_values(["Minute", "Time_dt"], kind="stable").reset_index(drop=True)
    if scope == "full":
        out = df
    else:
        minutes = pd.Index(df["Minute"].drop_duplicates().sort_values())
        split_idx = int(len(minutes) * 2.0 / 3.0)
        minute_set = set(minutes[:split_idx] if scope == "train" else minutes[split_idx:])
        out = df[df["Minute"].isin(minute_set)].copy()
    return out.set_index("Time_dt", drop=False)


def add_progress_threshold_series(df: pd.DataFrame, asset: str, side: str) -> pd.Series:
    thresholds = pd.read_csv(OUT_DIR / "tables" / "final_signal_progressq_thresholds.csv")
    rows = thresholds[(thresholds["Asset"] == asset) & (thresholds["Side"] == side)]
    lookup = rows.set_index("Bucket")["Threshold"].to_dict()
    default = float(np.nanmean(list(lookup.values())))
    out = pd.Series(default, index=df.index, dtype=float)
    progress = df["MinuteProgress"].astype(float)
    out.loc[progress < 0.34] = float(lookup.get("early", default))
    out.loc[(progress >= 0.34) & (progress < 0.67)] = float(lookup.get("middle", default))
    out.loc[progress >= 0.67] = float(lookup.get("late", default))
    return out


def summarize_split(scope: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    per_asset_rows = []
    trigger_rows = []
    describe_rows = []
    all_buy_improve = []
    all_sell_improve = []
    all_spread_improve = []
    all_buy_twap = []
    all_sell_twap = []
    all_buy_adaptive = []
    all_sell_adaptive = []

    for asset in TICKERS:
        buy = load_exec(scope, asset, "BUY")
        sell = load_exec(scope, asset, "SELL")
        n = min(len(buy), len(sell))
        buy = buy.iloc[:n].copy()
        sell = sell.iloc[:n].copy()

        spread_twap = buy["twap_price"].astype(float) - sell["twap_price"].astype(float)
        spread_adaptive = buy["exec_price"].astype(float) - sell["exec_price"].astype(float)
        spread_improve = spread_twap - spread_adaptive

        all_buy_improve.append(buy["improvement"].astype(float))
        all_sell_improve.append(sell["improvement"].astype(float))
        all_spread_improve.append(spread_improve)
        all_buy_twap.append(buy["twap_price"].astype(float))
        all_sell_twap.append(sell["twap_price"].astype(float))
        all_buy_adaptive.append(buy["exec_price"].astype(float))
        all_sell_adaptive.append(sell["exec_price"].astype(float))

        buy_trigger = int(buy["trigger_hit"].astype(bool).sum())
        sell_trigger = int(sell["trigger_hit"].astype(bool).sum())
        per_asset_rows.append(
            {
                "Split": scope,
                "Asset": asset,
                "NTrades": n,
                "Buy_TWAP": float(buy["twap_price"].mean()),
                "Buy_Adaptive": float(buy["exec_price"].mean()),
                "Buy_ImproveMean": float(buy["improvement"].mean()),
                "Sell_TWAP": float(sell["twap_price"].mean()),
                "Sell_Adaptive": float(sell["exec_price"].mean()),
                "Sell_ImproveMean": float(sell["improvement"].mean()),
                "Spread_TWAP": float(spread_twap.mean()),
                "Spread_Adaptive": float(spread_adaptive.mean()),
                "Spread_ImproveMean": float(spread_improve.mean()),
                "Buy_TriggerHitCount": buy_trigger,
                "Buy_FallbackCount": int(n - buy_trigger),
                "Buy_TriggerRate": float(buy_trigger / n) if n else np.nan,
                "Buy_FallbackRate": float(1.0 - buy_trigger / n) if n else np.nan,
                "Sell_TriggerHitCount": sell_trigger,
                "Sell_FallbackCount": int(n - sell_trigger),
                "Sell_TriggerRate": float(sell_trigger / n) if n else np.nan,
                "Sell_FallbackRate": float(1.0 - sell_trigger / n) if n else np.nan,
            }
        )
        for side, df, trigger_count in [("BUY", buy, buy_trigger), ("SELL", sell, sell_trigger)]:
            trigger_rows.append(
                {
                    "Split": scope,
                    "Side": side,
                    "Asset": asset,
                    "NTrades": len(df),
                    "TriggerCount": trigger_count,
                    "FallbackCount": int(len(df) - trigger_count),
                    "TriggerRate": float(trigger_count / len(df)) if len(df) else np.nan,
                    "FallbackRate": float(1.0 - trigger_count / len(df)) if len(df) else np.nan,
                }
            )

        describe = pd.DataFrame(
            {
                "BUY": buy["improvement"].astype(float),
                "SELL": sell["improvement"].astype(float),
                "SPREAD": spread_improve.astype(float),
            }
        ).describe().reset_index(names="Statistic")
        describe.insert(0, "Asset", asset)
        describe.insert(0, "Split", scope)
        describe_rows.append(describe)

    buy_improve = pd.concat(all_buy_improve, ignore_index=True)
    sell_improve = pd.concat(all_sell_improve, ignore_index=True)
    spread_improve = pd.concat(all_spread_improve, ignore_index=True)
    buy_twap = pd.concat(all_buy_twap, ignore_index=True)
    sell_twap = pd.concat(all_sell_twap, ignore_index=True)
    buy_adaptive = pd.concat(all_buy_adaptive, ignore_index=True)
    sell_adaptive = pd.concat(all_sell_adaptive, ignore_index=True)
    overall = pd.DataFrame(
        [
            {
                "Split": scope,
                "Experiment": DISPLAY_NAME,
                "NTrades": int(len(buy_improve)),
                "Buy_TWAP": float(buy_twap.mean()),
                "Buy_Adaptive": float(buy_adaptive.mean()),
                "Buy_Improve": float(buy_improve.mean()),
                "Sell_TWAP": float(sell_twap.mean()),
                "Sell_Adaptive": float(sell_adaptive.mean()),
                "Sell_Improve": float(sell_improve.mean()),
                "Spread_TWAP": float((buy_twap - sell_twap).mean()),
                "Spread_Adaptive": float((buy_adaptive - sell_adaptive).mean()),
                "Spread_Improve": float(spread_improve.mean()),
            }
        ]
    )
    return overall, pd.DataFrame(per_asset_rows), pd.concat(describe_rows, ignore_index=True), pd.DataFrame(trigger_rows)


def side_result_from_exec(exec_df: pd.DataFrame, side: str) -> SideBacktestResult:
    twap = exec_df[["minute", "exec_time", "twap_price", "row_index"]].copy()
    twap = twap.rename(columns={"twap_price": "exec_price"})
    adaptive = exec_df[
        [
            "minute",
            "exec_time",
            "exec_price",
            "signal_value",
            "threshold_value",
            "trigger_hit",
            "trigger_type",
            "row_index",
        ]
    ].copy()
    improvement = exec_df["improvement"].astype(float).reset_index(drop=True)
    return SideBacktestResult(side=side, twap_exec=twap, adaptive_exec=adaptive, improvement=improvement)


def result_for_scope(scope: str):
    by_asset = {}
    for asset in TICKERS:
        buy_exec = load_exec(scope, asset, "BUY")
        sell_exec = load_exec(scope, asset, "SELL")
        n = min(len(buy_exec), len(sell_exec))
        buy = side_result_from_exec(buy_exec.iloc[:n].reset_index(drop=True), "BUY")
        sell = side_result_from_exec(sell_exec.iloc[:n].reset_index(drop=True), "SELL")
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    spec = FactorSpec(
        name=DISPLAY_NAME,
        buy_signal_col="ML1_Ridge_BUYScore",
        buy_threshold_col="ML1_Ridge_BUY_ProgressQThreshold",
        buy_op=">=",
        sell_signal_col="ML1_Ridge_SELLScore",
        sell_threshold_col="ML1_Ridge_SELL_ProgressQThreshold",
        sell_op=">=",
        fallback="last",
    )
    return make_multi_asset_result(DISPLAY_NAME, by_asset, spec=spec)


def read_cumulative(scope: str) -> pd.DataFrame:
    if scope == "train":
        full = pd.read_csv(SOURCE_DIR / "data" / f"execute_full_{PREFIX}_cumulative_vs_upper.csv")
        pieces = []
        for asset, group in full.groupby("Asset", sort=False):
            group = group.sort_values("Step").reset_index(drop=True)
            split = int(len(group) * 2.0 / 3.0)
            train = group.iloc[:split].copy().reset_index(drop=True)
            train["Step"] = range(1, len(train) + 1)
            pieces.append(train)
        return pd.concat(pieces, ignore_index=True)
    return pd.read_csv(SOURCE_DIR / "data" / f"execute_{scope}_{PREFIX}_cumulative_vs_upper.csv")


def copy_core_files(paths: dict[str, Path]) -> None:
    copy_map = {
        SOURCE_DIR / "REPORT.md": paths["base"] / "SOURCE_METHOD2_REPORT.md",
        SOURCE_DIR / "figures" / f"execute_validation_{PREFIX}_cumulative_vs_upper.png": paths["figures"]
        / "final_signal_validation_cumulative_vs_upper.png",
        SOURCE_DIR / "figures" / f"execute_full_{PREFIX}_cumulative_vs_upper.png": paths["figures"]
        / "final_signal_full_cumulative_vs_upper.png",
        SOURCE_DIR / "figures" / "validation_ml1_ridge_futureimprove_ranker_score_distribution.png": paths["figures"]
        / "final_signal_validation_score_distribution.png",
        SOURCE_DIR / "figures" / "score_validation_chosen_tick_progress.png": paths["figures"]
        / "method2_score_validation_chosen_tick_progress.png",
        SUMMARY_DIR / "selected_signals_validation_cumulative_comparison.png": paths["figures"]
        / "comparison_selected_signals_validation.png",
        SUMMARY_DIR / "selected_signals_full_cumulative_comparison.png": paths["figures"]
        / "comparison_selected_signals_full.png",
    }
    for src, dst in copy_map.items():
        if src.exists():
            shutil.copyfile(src, dst)

    for scope in ["validation", "full"]:
        for asset in TICKERS:
            for side in ["buy", "sell"]:
                src = SOURCE_DIR / "data" / f"execute_{scope}_{PREFIX}_{asset}_{side}_exec.csv"
                dst = paths["data"] / f"final_signal_{scope}_{asset}_{side}_exec.csv"
                shutil.copyfile(src, dst)

    for asset in TICKERS:
        src = SOURCE_DIR / "data" / f"future_improvement_score_signals_{asset}.csv.gz"
        if src.exists():
            shutil.copyfile(src, paths["data"] / f"final_signal_score_features_{asset}.csv.gz")


def build_diagnostic_tables(paths: dict[str, Path]) -> None:
    label = pd.read_csv(SOURCE_DIR / "tables" / "method2_label_distribution.csv")
    label.to_csv(paths["tables"] / "final_signal_label_distribution.csv", index=False)

    thresholds = pd.read_csv(SOURCE_DIR / "tables" / "method2_execute_thresholds.csv")
    final_thresholds = thresholds[
        (thresholds["Method"] == "ML1 Ridge FutureImprove Ranker") & (thresholds["Trigger"] == "ProgressQ")
    ].copy()
    final_thresholds.to_csv(paths["tables"] / "final_signal_progressq_thresholds.csv", index=False)

    score_diag = pd.read_csv(SOURCE_DIR / "tables" / "method2_score_diagnostics.csv")
    final_score_diag = score_diag[score_diag["Method"] == "ML1 Ridge FutureImprove Ranker"].copy()
    final_score_diag.to_csv(paths["tables"] / "final_signal_ml1_score_diagnostics.csv", index=False)

    feature_importance = pd.read_csv(SOURCE_DIR / "tables" / "method2_feature_importance.csv")
    feature_importance["Method"] = feature_importance["Method"].str.replace("NegativeRegret", "FutureImprove", regex=False)
    feature_importance = feature_importance[feature_importance["Method"] == "ML1 Ridge FutureImprove Ranker"].copy()
    if "TrainSpearmanToNegativeRegretLabel" in feature_importance.columns:
        feature_importance = feature_importance.rename(
            columns={"TrainSpearmanToNegativeRegretLabel": "TrainSpearmanToFutureImproveLabel"}
        )
    feature_importance = feature_importance.sort_values(["Asset", "Side", "AbsCoefficient"], ascending=[True, True, False])
    feature_importance.to_csv(paths["tables"] / "final_signal_ml1_feature_importance.csv", index=False)
    feature_importance.groupby(["Asset", "Side"]).head(15).to_csv(
        paths["tables"] / "final_signal_ml1_top15_features_by_asset_side.csv",
        index=False,
    )

    model_cmp = pd.read_csv(SOURCE_DIR / "tables" / "method2_execute_validation_overall.csv")
    model_cmp.to_csv(paths["tables"] / "method2_all_model_trigger_validation_comparison.csv", index=False)
    full_model_cmp = pd.read_csv(SOURCE_DIR / "tables" / "method2_execute_full_overall.csv")
    full_model_cmp.to_csv(paths["tables"] / "method2_all_model_trigger_full_comparison.csv", index=False)


def plot_cumulative(scope: str, paths: dict[str, Path]) -> None:
    df = read_cumulative(scope)
    df.to_csv(paths["data"] / f"final_signal_{scope}_cumulative_vs_upper.csv", index=False)
    metrics = [
        ("Buy", "BUY cumulative improvement"),
        ("Sell", "SELL cumulative improvement"),
        ("Spread", "BUY-SELL spread cumulative improvement"),
    ]
    fig, axes = plt.subplots(len(metrics), len(TICKERS), figsize=(17, 9), sharex=False, sharey=False)
    for row_idx, (metric, ylabel) in enumerate(metrics):
        for col_idx, asset in enumerate(TICKERS):
            ax = axes[row_idx, col_idx]
            tmp = df[df["Asset"] == asset].sort_values("Step")
            ax.plot(tmp["Step"], tmp[f"{metric}_TWAP_CumImprove"], color="black", linewidth=1.0, label="TWAP")
            ax.plot(tmp["Step"], tmp[f"{metric}_Adaptive_CumImprove"], color="tab:blue", linewidth=1.55, label="Final ML signal")
            ax.plot(tmp["Step"], tmp[f"{metric}_Upper_CumImprove"], color="tab:green", linewidth=1.45, label="Upper line")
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
    fig.suptitle(f"Final Signal | {scope.title()} cumulative improvement vs TWAP and upper line")
    fig.tight_layout()
    fig.savefig(paths["figures"] / f"final_signal_{scope}_cumulative_vs_upper.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def plot_per_asset(per_asset: pd.DataFrame, paths: dict[str, Path]) -> None:
    plot_df = per_asset.copy()
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), sharey=False)
    metrics = [
        ("Buy_ImproveMean", "BUY improvement"),
        ("Sell_ImproveMean", "SELL improvement"),
        ("Spread_ImproveMean", "SPREAD improvement"),
    ]
    colors = {"train": "tab:gray", "validation": "tab:blue", "full": "tab:green"}
    width = 0.24
    x = np.arange(len(TICKERS))
    for ax, (metric, title) in zip(axes, metrics):
        for idx, split in enumerate(SPLITS):
            tmp = plot_df[plot_df["Split"] == split].set_index("Asset").reindex(TICKERS)
            ax.bar(x + (idx - 1) * width, tmp[metric], width=width, label=split.title(), color=colors[split], alpha=0.85)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(TICKERS)
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.24)
    axes[0].set_ylabel("Mean improvement")
    axes[-1].legend()
    fig.suptitle("Final Signal | Per-asset improvement")
    fig.tight_layout()
    fig.savefig(paths["figures"] / "final_signal_per_asset_improvement.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def plot_trigger_rates(trigger: pd.DataFrame, paths: dict[str, Path]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), sharey=True)
    width = 0.24
    x = np.arange(len(TICKERS))
    colors = {"train": "tab:gray", "validation": "tab:blue", "full": "tab:green"}
    for ax, side in zip(axes, SIDES):
        tmp_side = trigger[trigger["Side"] == side]
        for idx, split in enumerate(SPLITS):
            tmp = tmp_side[tmp_side["Split"] == split].set_index("Asset").reindex(TICKERS)
            ax.bar(x + (idx - 1) * width, tmp["TriggerRate"], width=width, label=split.title(), color=colors[split], alpha=0.85)
        ax.set_title(f"{side} trigger rate")
        ax.set_xticks(x)
        ax.set_xticklabels(TICKERS)
        ax.set_ylim(0, 1.05)
        ax.grid(True, axis="y", alpha=0.24)
    axes[0].set_ylabel("Trigger rate")
    axes[-1].legend()
    fig.suptitle("Final Signal | Trigger and fallback check")
    fig.tight_layout()
    fig.savefig(paths["figures"] / "final_signal_trigger_rates.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def plot_score_diagnostics(paths: dict[str, Path]) -> None:
    diag = pd.read_csv(paths["tables"] / "final_signal_ml1_score_diagnostics.csv")
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), sharey=True)
    width = 0.24
    x = np.arange(len(TICKERS))
    colors = {"Train": "tab:gray", "Validation": "tab:blue", "Full": "tab:green"}
    for ax, side in zip(axes, SIDES):
        tmp_side = diag[diag["Side"] == side]
        for idx, split in enumerate(["Train", "Validation", "Full"]):
            tmp = tmp_side[tmp_side["Split"] == split].set_index("Asset").reindex(TICKERS)
            ax.bar(
                x + (idx - 1) * width,
                tmp["ScoreSpearmanToLabel"],
                width=width,
                label=split,
                color=colors[split],
                alpha=0.85,
            )
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_title(f"{side} score-label Spearman")
        ax.set_xticks(x)
        ax.set_xticklabels(TICKERS)
        ax.grid(True, axis="y", alpha=0.24)
    axes[0].set_ylabel("Spearman correlation")
    axes[-1].legend()
    fig.suptitle("Final Signal | ML1 score predictive diagnostics")
    fig.tight_layout()
    fig.savefig(paths["figures"] / "final_signal_score_label_spearman.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def plot_label_distribution(paths: dict[str, Path]) -> None:
    label = pd.read_csv(paths["tables"] / "final_signal_label_distribution.csv")
    validation = label[label["Split"] == "Validation"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), sharey=False)
    width = 0.35
    x = np.arange(len(TICKERS))
    for idx, side in enumerate(SIDES):
        tmp = validation[validation["Side"] == side].set_index("Asset").reindex(TICKERS)
        axes[0].bar(x + (idx - 0.5) * width, tmp["LabelMean"], width=width, label=side, alpha=0.85)
        axes[1].bar(x + (idx - 0.5) * width, tmp["NearUpperLooseRate"], width=width, label=side, alpha=0.85)
    for ax, title, ylabel in [
        (axes[0], "Validation label mean", "Mean label"),
        (axes[1], "Validation near-upper loose rate", "Rate"),
    ]:
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(TICKERS)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.grid(True, axis="y", alpha=0.24)
        ax.legend()
    fig.suptitle("Final Signal | Label distribution checks")
    fig.tight_layout()
    fig.savefig(paths["figures"] / "final_signal_label_distribution_checks.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def sampled_time_series(df: pd.DataFrame, max_points: int = 6000) -> pd.DataFrame:
    if len(df) <= max_points:
        return df
    idx = np.linspace(0, len(df) - 1, max_points, dtype=int)
    return df.iloc[idx].copy()


def plot_signal_time_distribution(scope: str, asset: str, side: str, paths: dict[str, Path]) -> None:
    df = load_score_features(asset, scope)
    score_col = f"ML1_Ridge_{side}Score"
    label_col = f"ML_{side}Label"
    threshold_col = f"ML1_Ridge_{side}_ProgressQThreshold"
    price_col = "AskPrice_1" if side == "BUY" else "BidPrice_1"
    df[threshold_col] = add_progress_threshold_series(df, asset, side)
    plot_df = sampled_time_series(df)

    fig, axes = plt.subplots(3, 1, figsize=(13, 8.2), sharex=False)

    ax = axes[0]
    ax.plot(plot_df["Time_dt"], plot_df[price_col], color="tab:blue", linewidth=0.85)
    ax.set_title(f"{asset} {side} price timeline")
    ax.set_ylabel(price_col)
    ax.grid(True, alpha=0.24)

    ax = axes[1]
    ax.plot(plot_df["Time_dt"], plot_df[score_col], color="tab:purple", linewidth=0.8, label="ML1 score")
    ax.plot(plot_df["Time_dt"], plot_df[threshold_col], color="tab:orange", linewidth=0.95, linestyle="--", label="ProgressQ threshold")
    ax.axhline(0, color="black", linewidth=0.7, alpha=0.3)
    ax.set_title("Signal value over time")
    ax.set_ylabel("Score")
    ax.grid(True, alpha=0.24)
    ax.legend(fontsize=8)

    ax = axes[2]
    values = df[score_col].replace([np.inf, -np.inf], np.nan).dropna()
    thresholds = df[threshold_col].replace([np.inf, -np.inf], np.nan).dropna()
    labels = df[label_col].replace([np.inf, -np.inf], np.nan).dropna()
    ax.hist(values, bins=70, density=True, color="tab:purple", alpha=0.48, label="ML1 score")
    ax.hist(thresholds, bins=40, density=True, color="tab:orange", alpha=0.28, label="ProgressQ threshold")
    ax.axvline(values.mean(), color="tab:purple", linestyle="--", linewidth=1.3, label=f"score mean={values.mean():.3f}")
    if not labels.empty:
        scaled_label = labels.clip(values.quantile(0.01), values.quantile(0.99))
        ax.hist(scaled_label, bins=70, density=True, color="tab:green", alpha=0.18, label="label clipped")
    ax.set_title("Signal distribution")
    ax.set_xlabel("Value")
    ax.set_ylabel("Density")
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend(fontsize=8)

    fig.suptitle(f"Final Signal | {scope.title()} | {asset} {side} signal time series and distribution", fontsize=13)
    fig.tight_layout()
    out_dir = paths["figures"] / "signal_time_distribution"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"final_signal_{scope}_{asset}_{side.lower()}_signal_time_distribution.png", dpi=165, bbox_inches="tight")
    plt.close(fig)


def plot_price_trigger_fallback_timeline(scope: str, asset: str, paths: dict[str, Path]) -> None:
    df = load_score_features(asset, scope)
    plot_df = sampled_time_series(df)
    buy = load_exec(scope, asset, "BUY")
    sell = load_exec(scope, asset, "SELL")
    fig, axes = plt.subplots(2, 1, figsize=(13.5, 7.4), sharex=True)

    configs = [
        ("BUY", "AskPrice_1", buy, axes[0], "tab:blue"),
        ("SELL", "BidPrice_1", sell, axes[1], "tab:blue"),
    ]
    for side, price_col, exec_df, ax, line_color in configs:
        signal = exec_df[exec_df["trigger_hit"].astype(bool)].copy()
        fallback = exec_df[~exec_df["trigger_hit"].astype(bool)].copy()
        ax.plot(plot_df["Time_dt"], plot_df[price_col], color=line_color, linewidth=0.85, alpha=0.9, label=price_col)
        if not signal.empty:
            ax.scatter(
                signal["exec_time"],
                signal["exec_price"],
                color="tab:green",
                s=22,
                alpha=0.86,
                label="Signal trigger",
                zorder=3,
            )
        if not fallback.empty:
            for t in fallback["minute"]:
                ax.axvspan(pd.Timestamp(t), pd.Timestamp(t) + pd.Timedelta(minutes=1), color="tab:orange", alpha=0.08, linewidth=0)
            ax.scatter(
                fallback["exec_time"],
                fallback["exec_price"],
                color="tab:orange",
                marker="x",
                s=46,
                linewidth=1.5,
                label="Fallback",
                zorder=4,
            )
        ax.set_title(f"{asset} {side} price with execution trigger/fallback points")
        ax.set_ylabel("Price")
        ax.grid(True, alpha=0.24)
        ax.legend(fontsize=8, loc="best")
    axes[-1].set_xlabel("Time")
    fig.suptitle(f"Final Signal | {scope.title()} | {asset} price timeline with trigger/fallback markers", fontsize=13)
    fig.tight_layout()
    out_dir = paths["figures"] / "price_trigger_fallback"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"final_signal_{scope}_{asset}_price_trigger_fallback.png", dpi=165, bbox_inches="tight")
    plt.close(fig)


def plot_signal_and_trigger_templates(paths: dict[str, Path]) -> None:
    for scope in SPLITS:
        for asset in TICKERS:
            plot_price_trigger_fallback_timeline(scope, asset, paths)
            for side in SIDES:
                plot_signal_time_distribution(scope, asset, side, paths)


def plot_framework_asset_panel(asset_result: AssetBacktestResult, scope: str, paths: dict[str, Path]) -> None:
    asset = asset_result.asset
    buy = asset_result.buy
    sell = asset_result.sell
    full = asset_result.full

    fig, axes = plt.subplots(3, 2, figsize=(14, 10.5))

    ax = axes[0, 0]
    ax.plot(buy.twap_prices.values, label="TWAP BUY", color="tab:blue", linewidth=1.2)
    ax.plot(buy.adaptive_prices.values, label="Adaptive BUY", color="tab:red", linewidth=1.2)
    ax.set_title("BUY Execution Price")
    ax.set_ylabel("Price")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[0, 1]
    ax.plot(sell.twap_prices.values, label="TWAP SELL", color="tab:blue", linewidth=1.2)
    ax.plot(sell.adaptive_prices.values, label="Adaptive SELL", color="tab:red", linewidth=1.2)
    ax.set_title("SELL Execution Price")
    ax.set_ylabel("Price")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[1, 0]
    ax.hist(buy.improvement, bins=35, color="tab:green", alpha=0.75)
    ax.axvline(buy.improvement.mean(), color="black", linestyle="--", linewidth=1.5)
    ax.set_title(f"BUY Improvement Histogram | mean={buy.improvement.mean():.5f}")
    ax.set_xlabel("TWAP - Adaptive")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[1, 1]
    ax.hist(sell.improvement, bins=35, color="tab:red", alpha=0.75)
    ax.axvline(sell.improvement.mean(), color="black", linestyle="--", linewidth=1.5)
    ax.set_title(f"SELL Improvement Histogram | mean={sell.improvement.mean():.5f}")
    ax.set_xlabel("Adaptive - TWAP")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2, 0]
    x = np.arange(1, len(buy.improvement) + 1)
    ax.plot(x, buy.improvement.cumsum().values, color="tab:green", linewidth=1.4, label="BUY")
    ax.plot(x, sell.improvement.cumsum().values, color="tab:red", linewidth=1.3, label="SELL")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Cumulative Improvement")
    ax.set_xlabel("Minute / Trade Number")
    ax.set_ylabel("Cumulative")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    ax = axes[2, 1]
    ax.hist(full.twap_spread, bins=35, color="tab:blue", alpha=0.55, label="TWAP spread")
    ax.hist(full.adaptive_spread, bins=35, color="tab:orange", alpha=0.55, label="Adaptive spread")
    ax.axvline(full.twap_spread.mean(), color="tab:blue", linestyle="--", linewidth=1.3)
    ax.axvline(full.adaptive_spread.mean(), color="tab:orange", linestyle="--", linewidth=1.3)
    ax.set_title(f"Spread Distribution | improve={full.spread_improvement.mean():.5f}")
    ax.set_xlabel("BUY - SELL spread")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8)

    fig.suptitle(f"Final Signal | {scope.title()} | {asset} framework diagnostics", fontsize=13)
    fig.tight_layout()
    out_dir = paths["figures"] / "framework_diagnostics"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"final_signal_{scope}_{asset}_framework_diagnostics.png", dpi=165, bbox_inches="tight")
    plt.close(fig)


def plot_framework_dashboard_suite(paths: dict[str, Path]) -> None:
    for scope in SPLITS:
        result = result_for_scope(scope)

        plot_compact_dashboard(result, title=f"{DISPLAY_NAME} | {scope.title()} Compact Dashboard")
        fig = plt.gcf()
        fig.savefig(
            paths["figures"] / f"final_signal_{scope}_compact_dashboard.png",
            dpi=170,
            bbox_inches="tight",
        )
        plt.close(fig)

        plot_cumulative_by_asset(result, figsize=(11, 5.5))
        fig = plt.gcf()
        fig.suptitle(f"Final Signal | {scope.title()} cumulative by asset", y=1.02)
        fig.savefig(
            paths["figures"] / f"final_signal_{scope}_framework_cumulative_by_asset.png",
            dpi=170,
            bbox_inches="tight",
        )
        plt.close(fig)

        for asset_result in result.by_asset.values():
            plot_framework_asset_panel(asset_result, scope, paths)


def write_report(overall: pd.DataFrame, per_asset: pd.DataFrame, trigger: pd.DataFrame, paths: dict[str, Path]) -> None:
    validation = overall[overall["Split"] == "validation"].iloc[0]
    full = overall[overall["Split"] == "full"].iloc[0]
    train = overall[overall["Split"] == "train"].iloc[0]
    val_asset = per_asset[per_asset["Split"] == "validation"][
        ["Asset", "Buy_ImproveMean", "Sell_ImproveMean", "Spread_ImproveMean", "Buy_TriggerRate", "Sell_TriggerRate"]
    ]
    lines = [
        "# Final Signal Package",
        "",
        "## 最终信号",
        "",
        f"- Signal: `{DISPLAY_NAME}`",
        "- Folder source: `final/machine_learning/future_improvement_label/`",
        "- Label idea: current-vs-wait value。BUY 学习当前 ask 是否优于本分钟后续 median ask；SELL 学习当前 bid 是否优于本分钟后续 median bid。",
        "- Model: per-asset/per-side Ridge regression ranker。",
        "- Trigger: `ProgressQ`，每个 tick 如果 score 超过该分钟进度分段对应的 train threshold 就立即成交，否则继续等待；本分钟都不触发则 fallback 到最后一个 tick。",
        "",
        "## ProgressQ 触发规则",
        "",
        "- Early: `MinuteProgress < 0.34`，使用 train score q90。",
        "- Middle: `0.34 <= MinuteProgress < 0.67`，使用 train score q80。",
        "- Late: `MinuteProgress >= 0.67`，使用 train score q65。",
        "- `MinuteProgress` 已修复为真实分钟内时间进度，不再使用本分钟最终 tick 总数。",
        "",
        "## 总体表现",
        "",
        "| Split | Buy Improve | Sell Improve | Spread Improve | N Trades |",
        "|---|---:|---:|---:|---:|",
        f"| Train | {train['Buy_Improve']:.6f} | {train['Sell_Improve']:.6f} | {train['Spread_Improve']:.6f} | {int(train['NTrades'])} |",
        f"| Validation | {validation['Buy_Improve']:.6f} | {validation['Sell_Improve']:.6f} | {validation['Spread_Improve']:.6f} | {int(validation['NTrades'])} |",
        f"| Full | {full['Buy_Improve']:.6f} | {full['Sell_Improve']:.6f} | {full['Spread_Improve']:.6f} | {int(full['NTrades'])} |",
        "",
        "## Validation per-asset 表现",
        "",
        val_asset.to_markdown(index=False),
        "",
        "## 关键输出",
        "",
        "- `tables/final_signal_overall_metrics.csv`: train / validation / full 总体指标。",
        "- `tables/final_signal_per_asset_metrics.csv`: 每只股票的 buy / sell / spread improvement。",
        "- `tables/final_signal_trigger_fallback.csv`: 触发率和 fallback 检查。",
        "- `tables/final_signal_progressq_thresholds.csv`: 最终 ProgressQ 阈值。",
        "- `tables/final_signal_ml1_score_diagnostics.csv`: score-label Spearman 等诊断。",
        "- `tables/final_signal_ml1_feature_importance.csv`: Ridge 系数和重要特征。",
        "- `data/final_signal_*_exec.csv`: 每个资产、方向的实际成交明细。",
        "- `data/final_signal_*_cumulative_vs_upper.csv`: 累积曲线数据。",
        "- `figures/final_signal_validation_cumulative_vs_upper.png`: validation 累积曲线。",
        "- `figures/final_signal_full_cumulative_vs_upper.png`: full sample 累积曲线。",
        "- `figures/final_signal_per_asset_improvement.png`: per-asset improvement。",
        "- `figures/final_signal_trigger_rates.png`: trigger/fallback 检查图。",
        "- `figures/final_signal_score_label_spearman.png`: ML score 与 label 的预测性诊断。",
        "- `figures/final_signal_*_compact_dashboard.png`: exec framework compact dashboard。",
        "- `figures/final_signal_*_framework_cumulative_by_asset.png`: exec framework cumulative-by-asset 图。",
        "- `figures/framework_diagnostics/final_signal_*_*_framework_diagnostics.png`: 每个 split / asset 的执行价格、分布、累计和 spread 诊断图。",
        "- `figures/signal_time_distribution/final_signal_*_*_*_signal_time_distribution.png`: 最终 ML score 的价格+信号时序和分布图。",
        "- `figures/price_trigger_fallback/final_signal_*_*_price_trigger_fallback.png`: 股票价格时间序列，并标明 signal trigger 与 fallback 执行点。",
        "",
        "## 可信性说明",
        "",
        "- 这里的 execute result 是 causal sequential execution：每个 tick 只看当前 score 和 train/历史阈值。",
        "- `score_test` 中的 argmax 只作为模型打分能力诊断，不作为最终可交易表现。",
        "- 当前 validation 是现有样本后 1/3 分钟切分，不等同于课程最后可能提供的 external out-of-sample。",
        "",
    ]
    (paths["base"] / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs()
    copy_core_files(paths)
    build_diagnostic_tables(paths)

    overall_frames = []
    per_asset_frames = []
    describe_frames = []
    trigger_frames = []
    for split in SPLITS:
        overall, per_asset, describe, trigger = summarize_split(split)
        overall_frames.append(overall)
        per_asset_frames.append(per_asset)
        describe_frames.append(describe)
        trigger_frames.append(trigger)
        plot_cumulative(split, paths)

    overall_all = pd.concat(overall_frames, ignore_index=True)
    per_asset_all = pd.concat(per_asset_frames, ignore_index=True)
    describe_all = pd.concat(describe_frames, ignore_index=True)
    trigger_all = pd.concat(trigger_frames, ignore_index=True)

    overall_all.to_csv(paths["tables"] / "final_signal_overall_metrics.csv", index=False)
    per_asset_all.to_csv(paths["tables"] / "final_signal_per_asset_metrics.csv", index=False)
    describe_all.to_csv(paths["tables"] / "final_signal_improvement_describe.csv", index=False)
    trigger_all.to_csv(paths["tables"] / "final_signal_trigger_fallback.csv", index=False)

    plot_per_asset(per_asset_all, paths)
    plot_trigger_rates(trigger_all, paths)
    plot_score_diagnostics(paths)
    plot_label_distribution(paths)
    plot_framework_dashboard_suite(paths)
    plot_signal_and_trigger_templates(paths)
    write_report(overall_all, per_asset_all, trigger_all, paths)

    print(paths["base"] / "REPORT.md")
    print(paths["figures"] / "final_signal_validation_cumulative_vs_upper.png")
    print(paths["figures"] / "final_signal_full_cumulative_vs_upper.png")


if __name__ == "__main__":
    main()
