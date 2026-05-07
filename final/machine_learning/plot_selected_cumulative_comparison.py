"""Overlay selected cumulative execution curves.

The plot compares the current best ML/fusion signals against M-series and
early single-factor signals.  Existing cumulative-vs-upper CSV files are used;
no backtest is rerun.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

OUT_DIR = Path(__file__).resolve().parent / "summary_plots"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TICKERS = ["AMZN", "GOOG", "INTC", "MSFT"]
METRICS = [
    ("Buy", "BUY cumulative improvement"),
    ("Sell", "SELL cumulative improvement"),
    ("Spread", "BUY-SELL spread cumulative improvement"),
]

SELECTED = [
    {
        "label": "ML1 FutureImprove ProgressQ",
        "full": "final/machine_learning/future_improvement_label/data/execute_full_execute_ml1_ridge_futureimprove_ranker_progressq_cumulative_vs_upper.csv",
        "validation": "final/machine_learning/future_improvement_label/data/execute_validation_execute_ml1_ridge_futureimprove_ranker_progressq_cumulative_vs_upper.csv",
        "color": "#1f77b4",
        "linewidth": 1.8,
    },
    {
        "label": "Fusion M10.4+ML1 RollingQ85",
        "full": "final/machine_learning/ml_m104_fusion/data/full_fusion_m10.4_plus_ml1_ridge_futureimprove_ranker_rollingq85_cumulative_vs_upper.csv",
        "validation": "final/machine_learning/ml_m104_fusion/data/validation_fusion_m10.4_plus_ml1_ridge_futureimprove_ranker_rollingq85_cumulative_vs_upper.csv",
        "color": "#9467bd",
        "linewidth": 1.8,
    },
    {
        "label": "M10.4 Context Fusion",
        "full": "final/m9_improvement/data/full_m10.4_context_aware_conflict_fusion_cumulative_vs_upper.csv",
        "validation": "final/m9_improvement/data/validation_m10.4_context_aware_conflict_fusion_cumulative_vs_upper.csv",
        "color": "#d62728",
        "linewidth": 1.5,
    },
    {
        "label": "M10.2 ConflictAware",
        "full": "final/m9_improvement/data/full_m10.2_conflictaware_opportunityurgency_cumulative_vs_upper.csv",
        "validation": "final/m9_improvement/data/validation_m10.2_conflictaware_opportunityurgency_cumulative_vs_upper.csv",
        "color": "#ff7f0e",
        "linewidth": 1.35,
    },
    {
        "label": "M9 PredictiveUrgency",
        "full": "final/m9_improvement/data/full_m9_trainic_predictiveurgency_rescue_cumulative_vs_upper.csv",
        "validation": "final/m9_improvement/data/validation_m9_trainic_predictiveurgency_rescue_cumulative_vs_upper.csv",
        "color": "#8c564b",
        "linewidth": 1.3,
    },
    {
        "label": "SpreadCompression Dyn",
        "full": "final/single_factor/spread_compression/data/spreadcompression_dynamic_cumulative_vs_upper.csv",
        "validation_from_full_tail": True,
        "color": "#2ca02c",
        "linewidth": 1.3,
    },
    {
        "label": "BookSlope Dyn",
        "full": "final/single_factor/book_slope/data/bookslope_dynamic_cumulative_vs_upper.csv",
        "validation_from_full_tail": True,
        "color": "#17becf",
        "linewidth": 1.2,
    },
    {
        "label": "MPQ Fixed",
        "full": "final/single_factor/mpq/data/mpq_fixed_cumulative_vs_upper.csv",
        "validation_from_full_tail": True,
        "color": "#bcbd22",
        "linewidth": 1.2,
    },
    {
        "label": "QueuePressure Fixed",
        "full": "final/single_factor/queue_pressure/data/queuepressure_fixed_cumulative_vs_upper.csv",
        "validation_from_full_tail": True,
        "color": "#7f7f7f",
        "linewidth": 1.15,
    },
]


def read_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(PROJECT_ROOT / path)


def validation_tail_from_full(full_df: pd.DataFrame, train_frac: float = 2.0 / 3.0) -> pd.DataFrame:
    pieces = []
    cumulative_cols = [c for c in full_df.columns if c.endswith("_CumImprove")]
    for asset, group in full_df.groupby("Asset", sort=False):
        group = group.sort_values("Step").reset_index(drop=True)
        split = int(len(group) * train_frac)
        tail = group.iloc[split:].copy().reset_index(drop=True)
        if tail.empty:
            continue
        for col in cumulative_cols:
            tail[col] = tail[col] - float(group[col].iloc[split - 1])
        tail["Step"] = range(1, len(tail) + 1)
        tail["Asset"] = asset
        pieces.append(tail)
    return pd.concat(pieces, ignore_index=True)


def load_selected(scope: str) -> list[dict[str, object]]:
    loaded = []
    for spec in SELECTED:
        if scope == "full":
            df = read_csv(str(spec["full"]))
        elif spec.get("validation_from_full_tail"):
            df = validation_tail_from_full(read_csv(str(spec["full"])))
        else:
            df = read_csv(str(spec["validation"]))
        loaded.append({**spec, "df": df})
    return loaded


def plot_scope(scope: str) -> Path:
    loaded = load_selected(scope)
    fig, axes = plt.subplots(len(METRICS), len(TICKERS), figsize=(20, 10), sharex=False, sharey=False)
    for row_idx, (metric, ylabel) in enumerate(METRICS):
        adaptive_col = f"{metric}_Adaptive_CumImprove"
        upper_col = f"{metric}_Upper_CumImprove"
        twap_col = f"{metric}_TWAP_CumImprove"
        for col_idx, asset in enumerate(TICKERS):
            ax = axes[row_idx, col_idx]
            reference = None
            for item in loaded:
                tmp = item["df"][item["df"]["Asset"] == asset].sort_values("Step")
                if tmp.empty:
                    continue
                if reference is None:
                    reference = tmp
                ax.plot(
                    tmp["Step"],
                    tmp[adaptive_col],
                    label=str(item["label"]),
                    color=str(item["color"]),
                    linewidth=float(item["linewidth"]),
                    alpha=0.92,
                )
            if reference is not None:
                ax.plot(reference["Step"], reference[upper_col], color="black", linewidth=1.25, linestyle="--", label="Upper line")
                ax.plot(reference["Step"], reference[twap_col], color="black", linewidth=0.9, alpha=0.55, label="TWAP")
            ax.axhline(0, color="black", linewidth=0.7, alpha=0.25)
            ax.grid(True, alpha=0.22)
            if row_idx == 0:
                ax.set_title(asset)
            if col_idx == 0:
                ax.set_ylabel(ylabel)
            if row_idx == len(METRICS) - 1:
                ax.set_xlabel(f"{scope.title()} minute trade count")
            if row_idx == 0 and col_idx == 0:
                ax.legend(fontsize=7.2, ncol=1, loc="best")
    fig.suptitle(f"Selected Execution Signals | {scope.title()} cumulative improvement", fontsize=14)
    fig.tight_layout()
    out_path = OUT_DIR / f"selected_signals_{scope}_cumulative_comparison.png"
    fig.savefig(out_path, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main() -> None:
    for scope in ["validation", "full"]:
        print(plot_scope(scope))


if __name__ == "__main__":
    main()
