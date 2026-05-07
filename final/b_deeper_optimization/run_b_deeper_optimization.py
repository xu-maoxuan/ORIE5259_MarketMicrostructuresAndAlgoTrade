"""Direct optimization of combined-strategy B.

Strategy B routes AMZN/GOOG to SpreadCompression and INTC/MSFT to MPQ.
This script keeps that asset-aware structure, varies only those local ideas,
selects by first-2/3-minute train performance, and reports last-1/3 validation.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
from typing import Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from final.common.final_utils import (  # noqa: E402
    EPS,
    ExperimentSpec,
    TICKERS,
    add_book_slope_imbalance,
    add_microprice_queue_factors,
    causal_rolling_quantile,
    causal_zscore,
    ensure_dirs,
    export_factor_data,
    factor_sanity_table,
    load_assets,
    run_specs_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
)


OUT_DIR = Path(__file__).resolve().parent
SPREAD_ASSETS = {"AMZN", "GOOG"}
MPQ_ASSETS = {"INTC", "MSFT"}


def safe_name(name: str) -> str:
    return (
        name.lower()
        .replace(" ", "_")
        .replace("+", "plus")
        .replace("/", "_")
        .replace("%", "pct")
        .replace(".", "p")
        .replace("-", "_")
    )


def add_spread_variant(
    df: pd.DataFrame,
    median_window: str,
    dyn_quantile: float,
    fixed_threshold: float = 0.05,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    suffix = median_window.replace("s", "s")
    base = f"SpreadCompression_{suffix}"
    spread = out["Spread"].astype(float)
    past_median_col = f"PastMedianSpread_{suffix}"
    out[past_median_col] = spread.rolling(median_window, min_periods=1).median().shift(1)
    out[base] = ((out[past_median_col] - spread) / (out[past_median_col] + EPS)).replace(
        [np.inf, -np.inf], np.nan
    )
    out[f"{base}_FixedThreshold"] = fixed_threshold
    q_label = int(round(dyn_quantile * 100))
    dyn_col = f"{base}_Q{q_label}DynThreshold"
    out[dyn_col] = causal_rolling_quantile(out[base], "300s", dyn_quantile, 20)
    out[f"{base}_Z"] = causal_zscore(out[base], window="30min", min_periods=200)
    out[f"{base}_ZThreshold"] = 0.0
    return out


def add_mpq_variant(
    df: pd.DataFrame,
    fixed_abs: float,
    dyn_q: float,
    confirm: str,
    ensemble: bool,
) -> pd.DataFrame:
    out = df.copy().sort_index(kind="stable")
    label = f"T{int(round(fixed_abs * 100)):02d}_Q{int(round(dyn_q * 100))}_{confirm}"
    if ensemble:
        label += "_ENS"

    edge = out["MicropriceEdge_1"].astype(float)
    queue = out["QueuePressure_30s"].astype(float)

    if confirm == "strict":
        buy_edge = edge.where(queue >= 0.10)
        sell_edge = edge.where(queue <= -0.10)
    elif confirm == "soft":
        buy_edge = edge.where(queue >= 0.0)
        sell_edge = edge.where(queue <= 0.0)
    elif confirm == "none":
        buy_edge = edge
        sell_edge = edge
    else:
        raise ValueError(f"Unknown confirmation mode: {confirm}")

    buy_col = f"MPQ_{label}_BuySignal"
    sell_col = f"MPQ_{label}_SellSignal"
    out[buy_col] = buy_edge
    out[sell_col] = sell_edge

    if ensemble:
        z_edge = causal_zscore(edge, window="30min", min_periods=200).fillna(0.0)
        z_queue = causal_zscore(queue, window="30min", min_periods=200).fillna(0.0)
        z_book = causal_zscore(out["BookSlopeImbalance_5"], window="30min", min_periods=200).fillna(0.0)
        confirm_weight = {"strict": 0.60, "soft": 0.35, "none": 0.15}[confirm]
        out[buy_col] = z_edge + confirm_weight * z_queue + 0.25 * z_book
        out[sell_col] = -z_edge - confirm_weight * z_queue - 0.25 * z_book
        out[f"MPQ_{label}_BuyFixedThreshold"] = 0.0
        out[f"MPQ_{label}_SellFixedThreshold"] = 0.0
        out[f"MPQ_{label}_BuyDynThreshold"] = causal_rolling_quantile(out[buy_col], "8min", dyn_q, 100, True)
        out[f"MPQ_{label}_SellDynThreshold"] = causal_rolling_quantile(out[sell_col], "8min", dyn_q, 100, True)
    else:
        out[f"MPQ_{label}_BuyFixedThreshold"] = fixed_abs
        out[f"MPQ_{label}_SellFixedThreshold"] = -fixed_abs
        out[f"MPQ_{label}_BuyDynThreshold"] = causal_rolling_quantile(edge, "8min", dyn_q, 300, True)
        out[f"MPQ_{label}_SellDynThreshold"] = causal_rolling_quantile(edge, "8min", 1.0 - dyn_q, 300, True)
    return out


def prepare_frames() -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    spread_windows = ["30s", "60s", "120s"]
    spread_qs = [0.80, 0.85, 0.90, 0.95]
    mpq_settings = [
        (0.05, 0.85, "soft", False),
        (0.10, 0.85, "soft", False),
        (0.15, 0.85, "soft", False),
        (0.20, 0.85, "soft", False),
        (0.10, 0.80, "soft", False),
        (0.10, 0.90, "soft", False),
        (0.10, 0.85, "strict", False),
        (0.10, 0.85, "none", False),
        (0.10, 0.85, "soft", True),
        (0.10, 0.90, "soft", True),
    ]

    for ticker, df in load_assets().items():
        out = add_microprice_queue_factors(df)
        out = add_book_slope_imbalance(out)
        for window in spread_windows:
            for q in spread_qs:
                out = add_spread_variant(out, median_window=window, dyn_quantile=q)
        for setting in mpq_settings:
            out = add_mpq_variant(out, *setting)
        frames[ticker] = out
    return frames


def spread_spec(asset: str, mode: str, window: str = "60s", q: float = 0.90) -> ExperimentSpec:
    base = f"SpreadCompression_{window}"
    if mode == "dynamic":
        q_label = int(round(q * 100))
        threshold = f"{base}_Q{q_label}DynThreshold"
        signal = base
        op = ">="
    elif mode == "fixed":
        threshold = f"{base}_FixedThreshold"
        signal = base
        op = ">="
    elif mode == "zscore":
        threshold = f"{base}_ZThreshold"
        signal = f"{base}_Z"
        op = ">="
    else:
        raise ValueError(mode)
    return ExperimentSpec(
        name=f"{asset}_{mode}_{window}",
        buy_signal_col=signal,
        buy_threshold_col=threshold,
        buy_op=op,
        sell_signal_col=signal,
        sell_threshold_col=threshold,
        sell_op=op,
    )


def mpq_spec(asset: str, fixed_abs: float, q: float, confirm: str, ensemble: bool, dynamic: bool) -> ExperimentSpec:
    label = f"T{int(round(fixed_abs * 100)):02d}_Q{int(round(q * 100))}_{confirm}"
    if ensemble:
        label += "_ENS"
    if dynamic:
        buy_threshold = f"MPQ_{label}_BuyDynThreshold"
        sell_threshold = f"MPQ_{label}_SellDynThreshold"
        sell_op = ">=" if ensemble else "<="
    else:
        buy_threshold = f"MPQ_{label}_BuyFixedThreshold"
        sell_threshold = f"MPQ_{label}_SellFixedThreshold"
        sell_op = ">=" if ensemble else "<="
    return ExperimentSpec(
        name=f"{asset}_{label}_{'dyn' if dynamic else 'fixed'}",
        buy_signal_col=f"MPQ_{label}_BuySignal",
        buy_threshold_col=buy_threshold,
        buy_op=">=",
        sell_signal_col=f"MPQ_{label}_SellSignal",
        sell_threshold_col=sell_threshold,
        sell_op=sell_op,
    )


def build_candidate_specs() -> dict[str, dict[str, ExperimentSpec]]:
    candidates: dict[str, dict[str, ExperimentSpec]] = {}

    baseline: dict[str, ExperimentSpec] = {}
    for asset in TICKERS:
        if asset in SPREAD_ASSETS:
            baseline[asset] = spread_spec(asset, "dynamic", "60s", 0.90)
        else:
            baseline[asset] = ExperimentSpec(
                name=f"{asset}_baseline_mpq_fixed",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            )
    candidates["B Baseline AssetAware SpreadMPQ"] = baseline

    for window in ["30s", "60s", "120s"]:
        for q in [0.80, 0.85, 0.90, 0.95]:
            specs = baseline.copy()
            specs["AMZN"] = spread_spec("AMZN", "dynamic", window, q)
            specs["GOOG"] = spread_spec("GOOG", "dynamic", window, q)
            candidates[f"SpreadWin{window} Q{int(q * 100)} + MPQBase"] = specs

    for window in ["30s", "60s", "120s"]:
        specs = baseline.copy()
        specs["AMZN"] = spread_spec("AMZN", "fixed", window)
        specs["GOOG"] = spread_spec("GOOG", "fixed", window)
        candidates[f"SpreadWin{window} Fixed005 + MPQBase"] = specs

    specs = baseline.copy()
    specs["AMZN"] = spread_spec("AMZN", "zscore", "60s")
    specs["GOOG"] = spread_spec("GOOG", "zscore", "60s")
    candidates["SpreadZ60 Nonnegative + MPQBase"] = specs

    for fixed_abs in [0.05, 0.10, 0.15, 0.20]:
        specs = baseline.copy()
        specs["INTC"] = mpq_spec("INTC", fixed_abs, 0.85, "soft", False, False)
        specs["MSFT"] = mpq_spec("MSFT", fixed_abs, 0.85, "soft", False, False)
        candidates[f"SpreadBase + MPQSoft T{int(fixed_abs * 100):02d}"] = specs

    for q in [0.80, 0.85, 0.90]:
        specs = baseline.copy()
        specs["INTC"] = mpq_spec("INTC", 0.10, q, "soft", False, True)
        specs["MSFT"] = mpq_spec("MSFT", 0.10, q, "soft", False, True)
        candidates[f"SpreadBase + MPQSoft DynQ{int(q * 100)}"] = specs

    for confirm in ["strict", "none"]:
        specs = baseline.copy()
        specs["INTC"] = mpq_spec("INTC", 0.10, 0.85, confirm, False, False)
        specs["MSFT"] = mpq_spec("MSFT", 0.10, 0.85, confirm, False, False)
        candidates[f"SpreadBase + MPQ{confirm.title()} T10"] = specs

    for q in [0.85, 0.90]:
        specs = baseline.copy()
        specs["INTC"] = mpq_spec("INTC", 0.10, q, "soft", True, True)
        specs["MSFT"] = mpq_spec("MSFT", 0.10, q, "soft", True, True)
        candidates[f"SpreadBase + MPQQueueBook EnsQ{int(q * 100)}"] = specs

    return candidates


def run_candidates(
    frames: Mapping[str, pd.DataFrame],
    candidate_specs: Mapping[str, Mapping[str, ExperimentSpec]],
) -> dict[str, object]:
    return {
        name: run_specs_by_asset(frames, factor_name=name, specs_by_asset=specs)
        for name, specs in candidate_specs.items()
    }


def save_split_tables(results: Mapping[str, object], split_name: str, out_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    overall, per_asset, trigger = save_experiment_collection(results, out_dir)
    paths = ensure_dirs(out_dir)
    overall.to_csv(paths["tables"] / f"{split_name}_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / f"{split_name}_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / f"{split_name}_trigger_fallback.csv", index=False)
    save_comparison_plot(overall, split_name, out_dir)
    return overall, per_asset, trigger


def save_comparison_plot(overall: pd.DataFrame, split_name: str, out_dir: Path, top_n: int = 18) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.sort_values("Spread_Improve", ascending=False).head(top_n).iloc[::-1]
    y = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(10, max(5.0, 0.34 * len(plot_df))))
    ax.barh(y, plot_df["Spread_Improve"], color="tab:blue", alpha=0.75)
    ax.axvline(0, color="black", linewidth=0.9)
    ax.set_yticks(y)
    ax.set_yticklabels(plot_df["Experiment"], fontsize=8)
    ax.set_xlabel("Average BUY-SELL spread improvement")
    ax.set_title(f"{split_name.title()} Top Candidate Comparison")
    ax.grid(True, axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(fig_dir / f"{split_name}_top_candidate_comparison.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def candidate_manifest(candidate_specs: Mapping[str, Mapping[str, ExperimentSpec]]) -> pd.DataFrame:
    rows = []
    for candidate, specs in candidate_specs.items():
        for asset, spec in specs.items():
            rows.append(
                {
                    "Candidate": candidate,
                    "Asset": asset,
                    "BuySignal": spec.buy_signal_col,
                    "BuyThreshold": spec.buy_threshold_col,
                    "BuyOp": spec.buy_op,
                    "SellSignal": spec.sell_signal_col,
                    "SellThreshold": spec.sell_threshold_col,
                    "SellOp": spec.sell_op,
                    "Fallback": spec.fallback,
                }
            )
    return pd.DataFrame(rows)


def selected_names(train_overall: pd.DataFrame, validation_overall: pd.DataFrame) -> list[str]:
    names = ["B Baseline AssetAware SpreadMPQ"]
    for frame in [train_overall, validation_overall]:
        for name in frame.sort_values("Spread_Improve", ascending=False)["Experiment"].head(3):
            if name not in names:
                names.append(name)
    return names[:6]


def write_report(
    out_dir: Path,
    train_overall: pd.DataFrame,
    validation_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    validation_trigger: pd.DataFrame,
    selected: list[str],
) -> None:
    baseline_name = "B Baseline AssetAware SpreadMPQ"
    train_pick = train_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    val_pick = validation_overall[validation_overall["Experiment"] == train_pick["Experiment"]].iloc[0]
    baseline_val = validation_overall[validation_overall["Experiment"] == baseline_name].iloc[0]
    delta = float(val_pick["Spread_Improve"] - baseline_val["Spread_Improve"])
    top_val = validation_overall.sort_values("Spread_Improve", ascending=False).head(8)
    selected_per_asset = validation_per_asset[validation_per_asset["Experiment"].isin([baseline_name, train_pick["Experiment"]])]
    selected_trigger = validation_trigger[validation_trigger["Experiment"].isin([baseline_name, train_pick["Experiment"]])]

    lines = [
        "# B Deeper Optimization Report",
        "",
        "## Objective",
        "",
        "Directly optimize combined-strategy B while preserving its asset-aware structure: "
        "AMZN/GOOG use SpreadCompression variants; INTC/MSFT use MPQ variants.",
        "",
        "All rolling thresholds and z-scores are causal: current-tick decisions use shifted prior observations.",
        "",
        "## Candidate Search",
        "",
        "- Spread axis: 30s/60s/120s median windows, q80/q85/q90/q95 dynamic thresholds, fixed 0.05, and a 60s causal z-score variant.",
        "- MPQ axis: fixed 0.05/0.10/0.15/0.20, dynamic q80/q85/q90, strict/soft/no queue confirmation, and MPQ+Queue+BookSlope local ensembles.",
        "- Evaluation split: first 2/3 minutes train, last 1/3 validation for each asset.",
        "",
        "## Train Selection",
        "",
        f"Best train candidate: `{train_pick['Experiment']}` with train spread improvement `{train_pick['Spread_Improve']:.6f}`.",
        f"Validation spread improvement for that train-selected candidate: `{val_pick['Spread_Improve']:.6f}`.",
        f"Baseline B validation spread improvement: `{baseline_val['Spread_Improve']:.6f}`.",
        f"Validation delta versus B: `{delta:.6f}`.",
        "",
        "## Validation Top Candidates",
        "",
        top_val.to_markdown(index=False),
        "",
        "## Validation Per-Asset: Baseline vs Train Pick",
        "",
        selected_per_asset.to_markdown(index=False),
        "",
        "## Validation Trigger/Fallback: Baseline vs Train Pick",
        "",
        selected_trigger.to_markdown(index=False),
        "",
        "## Saved Candidate Bundles",
        "",
        "\n".join(f"- `{name}`" for name in selected),
        "",
        "## Interpretation Notes",
        "",
        "- Positive improvement is better: BUY = TWAP - Adaptive, SELL = Adaptive - TWAP, SPREAD = TWAP_spread - Adaptive_spread.",
        "- Candidate selection is deliberately train-first; validation is the honest out-of-sample check.",
        "- Trigger rates near zero or one should be inspected in `tables/validation_trigger_fallback.csv` before trusting a variant.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames = prepare_frames()
    candidate_specs = build_candidate_specs()
    candidate_manifest(candidate_specs).to_csv(paths["tables"] / "candidate_manifest.csv", index=False)

    factor_cols = [
        "SpreadCompression_30s",
        "SpreadCompression_60s",
        "SpreadCompression_120s",
        "SpreadCompression_60s_Z",
        "MicropriceEdge_1",
        "QueuePressure_30s",
        "BookSlopeImbalance_5",
        "MPQ_T10_Q85_soft_ENS_BuySignal",
        "MPQ_T10_Q85_soft_ENS_SellSignal",
    ]
    threshold_cols = [
        "SpreadCompression_60s_Q90DynThreshold",
        "SpreadCompression_60s_FixedThreshold",
        "MPQ_T10_Q85_soft_BuyFixedThreshold",
        "MPQ_T10_Q85_soft_SellFixedThreshold",
        "MPQ_T10_Q85_soft_BuyDynThreshold",
        "MPQ_T10_Q85_soft_SellDynThreshold",
        "MPQ_T10_Q85_soft_ENS_BuyDynThreshold",
        "MPQ_T10_Q85_soft_ENS_SellDynThreshold",
    ]
    factor_sanity_table(frames, factor_cols, threshold_cols).to_csv(paths["tables"] / "factor_sanity.csv", index=False)
    export_factor_data(frames, OUT_DIR, factor_cols + threshold_cols, prefix="b_deeper_core")

    train_frames, validation_frames = split_asset_frames_by_minutes(frames)
    train_results = run_candidates(train_frames, candidate_specs)
    validation_results = run_candidates(validation_frames, candidate_specs)
    full_results = run_candidates(frames, candidate_specs)

    train_overall, train_per_asset, train_trigger = save_split_tables(train_results, "train", OUT_DIR)
    validation_overall, validation_per_asset, validation_trigger = save_split_tables(validation_results, "validation", OUT_DIR)
    full_overall, full_per_asset, full_trigger = save_split_tables(full_results, "full", OUT_DIR)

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

    selected = selected_names(train_overall, validation_overall)
    full_upper = run_upper_line_experiment(frames)
    for name in selected:
        save_result_bundle(
            full_results[name],
            OUT_DIR,
            prefix=safe_name(name),
            save_dashboard=True,
            upper_result=full_upper,
            scope_label="Full sample",
        )

    write_report(OUT_DIR, train_overall, validation_overall, validation_per_asset, validation_trigger, selected)

    print("B deeper optimization complete.")
    print("Train selection:")
    print(train_overall.sort_values("Spread_Improve", ascending=False).head(3).to_string(index=False))
    print("\nValidation check:")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).head(5).to_string(index=False))


if __name__ == "__main__":
    main()
