"""Plotting utilities for execution backtests."""

from __future__ import annotations

import os
import tempfile

# Avoid matplotlib cache permission warnings in restricted environments.
os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .backtest import SideBacktestResult
from .metrics import FullBacktestResult
from .experiment import AssetBacktestResult, MultiAssetBacktestResult


def plot_execution_curve(result: SideBacktestResult, title_prefix: str = ""):
    """Plot TWAP vs adaptive execution prices over trades."""
    side = result.side.upper()

    plt.figure(figsize=(14, 5))
    plt.plot(result.twap_prices.values, label=f"TWAP {side}", color="tab:blue")
    plt.plot(result.adaptive_prices.values, label=f"Adaptive {side}", color="tab:red")
    plt.title(f"{title_prefix}{side} Execution Price Over Time")
    plt.xlabel("Minute / Trade Number")
    plt.ylabel("Execution Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def plot_price_distribution(result: SideBacktestResult, bins: int = 40, title_prefix: str = ""):
    """Plot TWAP vs adaptive distribution."""
    side = result.side.upper()

    twap = result.twap_prices.values
    adaptive = result.adaptive_prices.values

    left = min(twap.min(), adaptive.min())
    right = max(twap.max(), adaptive.max())
    edges = np.linspace(left, right, bins)

    plt.figure(figsize=(8, 5))
    plt.hist(twap, bins=edges, label=f"TWAP {side}", color="tab:blue", alpha=0.7, rwidth=0.42, align="left")
    plt.hist(adaptive, bins=edges, label=f"Adaptive {side}", color="tab:red", alpha=0.7, rwidth=0.42, align="right")
    plt.axvline(np.mean(twap), color="tab:blue", linestyle="dashed", linewidth=2)
    plt.axvline(np.mean(adaptive), color="tab:red", linestyle="dashed", linewidth=2)
    plt.title(f"{title_prefix}{side} Price Distribution")
    plt.xlabel("Execution Price")
    plt.ylabel("Frequency")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def plot_improvement_hist(improvement, title: str, color: str = "purple", bins: int = 60):
    """Plot histogram of improvement series."""
    mean_val = improvement.mean()

    plt.figure(figsize=(8, 5))
    plt.hist(improvement, bins=bins, color=color, alpha=0.75)
    plt.axvline(mean_val, color="black", linestyle="dashed", linewidth=2)
    plt.title(title)
    plt.xlabel("Improvement")
    plt.ylabel("Frequency")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def plot_cumulative_improvement(improvement, title: str, color: str = "purple"):
    """Plot cumulative sum of improvement series."""
    cumulative = improvement.cumsum()

    plt.figure(figsize=(12, 5))
    plt.plot(range(1, len(cumulative) + 1), cumulative.values, color=color)
    plt.title(title)
    plt.xlabel("Minute / Trade Number")
    plt.ylabel("Cumulative Improvement")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def plot_spread_distribution(
    twap_spread,
    adaptive_spread,
    bins: int = 40,
    title: str = "Spread Distribution (BUY - SELL)",
):
    """Plot spread distributions for TWAP vs adaptive."""
    left = min(twap_spread.min(), adaptive_spread.min())
    right = max(twap_spread.max(), adaptive_spread.max())
    edges = np.linspace(left, right, bins)

    plt.figure(figsize=(8, 5))
    plt.hist(twap_spread, bins=edges, alpha=0.7, label="TWAP Spread", color="tab:blue")
    plt.hist(adaptive_spread, bins=edges, alpha=0.7, label="Adaptive Spread", color="tab:red")
    plt.axvline(twap_spread.mean(), color="tab:blue", linestyle="dashed", linewidth=2)
    plt.axvline(adaptive_spread.mean(), color="tab:red", linestyle="dashed", linewidth=2)
    plt.title(title)
    plt.xlabel("Spread")
    plt.ylabel("Frequency")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def plot_full_report(result: FullBacktestResult, title_prefix: str = ""):
    """Replicate full framework plots for buy/sell and spread."""
    plot_execution_curve(result.buy, title_prefix=title_prefix)
    plot_execution_curve(result.sell, title_prefix=title_prefix)

    plot_price_distribution(result.buy, title_prefix=title_prefix)
    plot_improvement_hist(
        result.buy.improvement,
        title=f"{title_prefix}BUY Improvement (TWAP - Adaptive)",
        color="purple",
    )

    plot_price_distribution(result.sell, title_prefix=title_prefix)
    plot_improvement_hist(
        result.sell.improvement,
        title=f"{title_prefix}SELL Improvement (Adaptive - TWAP)",
        color="green",
    )

    plot_cumulative_improvement(
        result.buy.improvement,
        title=f"{title_prefix}Cumulative BUY Improvement",
        color="purple",
    )
    plot_cumulative_improvement(
        result.sell.improvement,
        title=f"{title_prefix}Cumulative SELL Improvement",
        color="green",
    )

    plot_spread_distribution(
        result.twap_spread,
        result.adaptive_spread,
        title=f"{title_prefix}Spread Distribution (BUY - SELL)",
    )
    plot_improvement_hist(
        result.spread_improvement,
        title=f"{title_prefix}Spread Improvement (TWAP - Adaptive)",
        color="orange",
    )


def plot_compact_dashboard(
    result: MultiAssetBacktestResult,
    figsize=(12, 8),
    title: str | None = None,
):
    """Compact multi-asset dashboard for one factor experiment."""
    tbl = result.per_asset_table.copy()

    assets = tbl["Asset"].tolist()
    x = np.arange(len(assets))
    width = 0.25

    fig, axes = plt.subplots(2, 2, figsize=figsize)

    # (1) Per-asset improvement means
    ax = axes[0, 0]
    ax.bar(x - width, tbl["Buy_ImproveMean"], width=width, label="BUY", color="tab:green", alpha=0.85)
    ax.bar(x, tbl["Sell_ImproveMean"], width=width, label="SELL", color="tab:red", alpha=0.85)
    ax.bar(x + width, tbl["Spread_ImproveMean"], width=width, label="SPREAD", color="tab:blue", alpha=0.85)
    ax.axhline(0, color="black", linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(assets)
    ax.set_title("Per-Asset Mean Improvement")
    ax.set_ylabel("Price Units")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8)

    # (2) Trigger hit ratios
    ax = axes[0, 1]
    ax.bar(x - width / 2, tbl["Buy_TriggerHit"], width=width, label="BUY hit", color="tab:green", alpha=0.85)
    ax.bar(x + width / 2, tbl["Sell_TriggerHit"], width=width, label="SELL hit", color="tab:red", alpha=0.85)
    ax.set_xticks(x)
    ax.set_xticklabels(assets)
    ax.set_ylim(0, 1)
    ax.set_title("Minute Signal Hit Ratio")
    ax.set_ylabel("Hit Ratio")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8)

    # (3) Cumulative improvement over time (assets in parallel stacked rows)
    base_ax = axes[1, 0]
    sub_spec = base_ax.get_subplotspec().subgridspec(len(assets), 1, hspace=0.08)
    fig.delaxes(base_ax)

    cum_axes = []
    for i, asset in enumerate(assets):
        share = cum_axes[0] if cum_axes else None
        ax = fig.add_subplot(sub_spec[i, 0], sharex=share)
        cum_axes.append(ax)

        asset_res = result.by_asset[asset]
        xvals = np.arange(1, len(asset_res.buy.improvement) + 1)
        ax.plot(xvals, asset_res.buy.improvement.cumsum().values, color="tab:green", linewidth=1.5, label="BUY")
        ax.plot(xvals, asset_res.sell.improvement.cumsum().values, color="tab:red", linewidth=1.2, linestyle="--", label="SELL")
        ax.axhline(0, color="black", linewidth=0.9)
        ax.set_ylabel(asset, fontsize=8)
        ax.grid(True, axis="y", alpha=0.2)

        if i == 0:
            ax.set_title("Cumulative Improvement Over Time (stacked by asset)")
            ax.legend(fontsize=7, loc="upper left", ncol=2)
        if i != len(assets) - 1:
            ax.tick_params(labelbottom=False)
        else:
            ax.set_xlabel("Minute / Trade Number")

    # (4) Overall summary table in-panel
    ax = axes[1, 1]
    ax.axis("off")
    table_df = result.overall_table.copy()
    table_df = table_df.round(5)
    cell_text = table_df.values.tolist()
    col_labels = table_df.columns.tolist()
    table = ax.table(cellText=cell_text, colLabels=col_labels, loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.2)
    ax.set_title("Overall TWAP vs Adaptive")

    if title is None:
        title = f"{result.factor_name} | Compact Dashboard"
    fig.suptitle(title, fontsize=12, y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    plt.show()


def plot_cumulative_by_asset(
    result: MultiAssetBacktestResult,
    figsize=(10.5, 5),
):
    """Standalone cumulative panel with shared x-axis across assets."""
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=figsize)
    color_cycle = plt.cm.tab10.colors

    for i, asset in enumerate(sorted(result.by_asset.keys())):
        asset_res = result.by_asset[asset]
        color = color_cycle[i % len(color_cycle)]
        x = np.arange(1, len(asset_res.buy.improvement) + 1)
        axes[0].plot(x, asset_res.buy.improvement.cumsum().values, color=color, label=asset, linewidth=1.8)
        axes[1].plot(x, asset_res.sell.improvement.cumsum().values, color=color, label=asset, linewidth=1.8)

    for ax, ttl in zip(axes, ["BUY Cumulative Improvement", "SELL Cumulative Improvement"]):
        ax.axhline(0, color="black", linewidth=1)
        ax.set_title(ttl)
        ax.set_ylabel("Cumulative")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8, ncol=2)

    axes[1].set_xlabel("Minute / Trade Number")
    fig.tight_layout()
    plt.show()


def plot_experiment_comparison(
    comparison_df,
    metric_col: str = "Buy_Improve",
    figsize=(8, 4.5),
    title: str = "Experiment Comparison",
):
    """Simple compact bar chart for comparing multiple experiments."""
    if "Experiment" not in comparison_df.columns:
        raise KeyError("comparison_df must contain 'Experiment' column")
    if metric_col not in comparison_df.columns:
        raise KeyError(f"comparison_df must contain '{metric_col}' column")

    x = np.arange(len(comparison_df))
    vals = comparison_df[metric_col].values

    plt.figure(figsize=figsize)
    colors = ["tab:blue" if v >= 0 else "tab:orange" for v in vals]
    plt.bar(x, vals, color=colors, alpha=0.85)
    plt.axhline(0, color="black", linewidth=1)
    plt.xticks(x, comparison_df["Experiment"].tolist())
    plt.ylabel(metric_col)
    plt.title(title)
    plt.grid(True, axis="y", alpha=0.25)
    plt.tight_layout()
    plt.show()


def _plot_side_distribution(ax, side_result: SideBacktestResult, side_label: str):
    twap = side_result.twap_prices.values
    adaptive = side_result.adaptive_prices.values
    left = min(twap.min(), adaptive.min())
    right = max(twap.max(), adaptive.max())
    bins = np.linspace(left, right, 35)

    ax.hist(twap, bins=bins, density=True, alpha=0.35, color="tab:blue", label="TWAP")
    ax.hist(adaptive, bins=bins, density=True, alpha=0.35, color="tab:red", label="Adaptive")

    ax.set_title(f"{side_label} Price Distribution")
    ax.set_xlabel("Execution Price")
    ax.set_ylabel("Density")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)


def plot_asset_buy_sell_distributions(
    asset_result: AssetBacktestResult,
    figsize=(10.5, 3.8),
):
    """Compact buy/sell distribution panel."""
    fig, axes = plt.subplots(1, 2, figsize=figsize)
    _plot_side_distribution(axes[0], asset_result.buy, side_label=f"{asset_result.asset} BUY")
    _plot_side_distribution(axes[1], asset_result.sell, side_label=f"{asset_result.asset} SELL")
    fig.tight_layout()
    plt.show()


def plot_asset_trigger_timeline(
    asset_df,
    asset_result: AssetBacktestResult,
    minute_col: str = "Minute",
    figsize=(11.5, 4.6),
):
    """Price timeline with minute trigger vs fallback markers for BUY/SELL."""
    minute_df = asset_df.groupby(minute_col, sort=True).first().reset_index()

    fig, axes = plt.subplots(2, 1, sharex=True, figsize=figsize)

    # BUY timeline
    ax = axes[0]
    ax.plot(minute_df[minute_col], minute_df["AskPrice_1"], color="tab:blue", linewidth=1.2, label="AskPrice_1")
    buy_exec = asset_result.buy.adaptive_exec
    buy_signal = buy_exec[buy_exec["trigger_hit"]]
    buy_fallback = buy_exec[~buy_exec["trigger_hit"]]

    # Highlight fallback minutes with vertical shading so they stand out.
    for t in buy_fallback["minute"]:
        t0 = pd.Timestamp(t) - pd.Timedelta(seconds=20)
        t1 = pd.Timestamp(t) + pd.Timedelta(seconds=20)
        ax.axvspan(t0, t1, color="tab:orange", alpha=0.2, linewidth=0)

    ax.scatter(buy_signal["minute"], buy_signal["exec_price"], color="tab:green", s=20, label="Signal Trigger")
    ax.scatter(buy_fallback["minute"], buy_fallback["exec_price"], color="tab:orange", s=28, marker="x", label="Fallback")
    ax.set_title(f"{asset_result.asset} BUY | Signal vs Fallback")
    ax.set_ylabel("Price")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    # SELL timeline
    ax = axes[1]
    ax.plot(minute_df[minute_col], minute_df["BidPrice_1"], color="tab:blue", linewidth=1.2, label="BidPrice_1")
    sell_exec = asset_result.sell.adaptive_exec
    sell_signal = sell_exec[sell_exec["trigger_hit"]]
    sell_fallback = sell_exec[~sell_exec["trigger_hit"]]

    for t in sell_fallback["minute"]:
        t0 = pd.Timestamp(t) - pd.Timedelta(seconds=20)
        t1 = pd.Timestamp(t) + pd.Timedelta(seconds=20)
        ax.axvspan(t0, t1, color="tab:orange", alpha=0.2, linewidth=0)

    ax.scatter(sell_signal["minute"], sell_signal["exec_price"], color="tab:green", s=20, label="Signal Trigger")
    ax.scatter(sell_fallback["minute"], sell_fallback["exec_price"], color="tab:orange", s=28, marker="x", label="Fallback")
    ax.set_title(f"{asset_result.asset} SELL | Signal vs Fallback")
    ax.set_xlabel("Minute")
    ax.set_ylabel("Price")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)

    fig.tight_layout()
    plt.show()


def plot_factor_price_panel(
    asset_df,
    factor_col: str,
    threshold_cols=None,
    price_col: str = "MidPrice",
    title: str = "",
    max_points: int = 5000,
):
    """Stacked price/factor plot with shared time axis."""
    if threshold_cols is None:
        threshold_cols = []

    cols = [price_col, factor_col] + list(threshold_cols)
    data = asset_df[cols].copy()

    if len(data) > max_points:
        idx = np.linspace(0, len(data) - 1, max_points, dtype=int)
        data = data.iloc[idx]

    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(11.5, 4.8))

    axes[0].plot(data.index, data[price_col], color="tab:blue", linewidth=1.2)
    axes[0].set_ylabel(price_col)
    axes[0].grid(True, alpha=0.25)
    axes[0].set_title(title if title else f"Price + {factor_col}")

    axes[1].plot(data.index, data[factor_col], color="tab:purple", linewidth=1.2, label=factor_col)
    for c in threshold_cols:
        axes[1].plot(data.index, data[c], linewidth=1.1, linestyle="--", label=c)
    axes[1].set_xlabel("Time")
    axes[1].set_ylabel("Factor")
    axes[1].grid(True, alpha=0.25)
    axes[1].legend(fontsize=8)

    fig.tight_layout()
    plt.show()


def plot_factor_distribution(
    asset_df,
    factor_col: str,
    threshold_cols=None,
    bins: int = 60,
    title: str = "",
):
    """Factor value distribution with optional threshold value distributions."""
    if threshold_cols is None:
        threshold_cols = []

    plt.figure(figsize=(8.5, 4))
    plt.hist(asset_df[factor_col].dropna().values, bins=bins, density=True, alpha=0.55, color="tab:purple", label=factor_col)

    colors = ["tab:green", "tab:red", "tab:orange", "tab:blue"]
    for i, c in enumerate(threshold_cols):
        if c in asset_df.columns:
            plt.hist(
                asset_df[c].dropna().values,
                bins=bins,
                density=True,
                alpha=0.25,
                color=colors[i % len(colors)],
                label=c,
            )

    plt.title(title if title else f"{factor_col} Distribution")
    plt.xlabel("Value")
    plt.ylabel("Density")
    plt.grid(True, alpha=0.25)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.show()
