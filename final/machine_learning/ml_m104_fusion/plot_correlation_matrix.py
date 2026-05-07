"""Plot M10.4-vs-ML score correlation matrices.

Rows are ML models, columns are assets.  The figure is grouped by split
(Train/Validation/Full) and side (BUY/SELL).
"""

from __future__ import annotations

import os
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


OUT_DIR = Path(__file__).resolve().parent
TABLE_PATH = OUT_DIR / "tables" / "m104_ml_score_correlation.csv"
FIG_DIR = OUT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SPLITS = ["Train", "Validation", "Full"]
SIDES = ["BUY", "SELL"]
ASSETS = ["AMZN", "GOOG", "INTC", "MSFT"]
METHODS = [
    "ML1 Ridge FutureImprove Ranker",
    "ML2 HistGB FutureImprove Ranker",
    "ML3 RandomForest FutureImprove Ranker",
    "ML4 XGBoost FutureImprove Ranker",
]
METHOD_LABELS = ["ML1 Ridge", "ML2 HistGB", "ML3 RF", "ML4 XGB"]


def plot_matrix(metric: str, filename: str, title: str) -> None:
    corr = pd.read_csv(TABLE_PATH)
    fig, axes = plt.subplots(
        nrows=len(SIDES),
        ncols=len(SPLITS),
        figsize=(13.5, 7.4),
        sharex=True,
        sharey=True,
        constrained_layout=True,
    )
    image = None
    for row_idx, side in enumerate(SIDES):
        for col_idx, split in enumerate(SPLITS):
            ax = axes[row_idx, col_idx]
            subset = corr[(corr["Split"] == split) & (corr["Side"] == side)]
            mat = (
                subset.pivot(index="Method", columns="Asset", values=metric)
                .reindex(index=METHODS, columns=ASSETS)
                .to_numpy(dtype=float)
            )
            image = ax.imshow(mat, cmap="RdYlGn", vmin=0.0, vmax=1.0, aspect="auto")
            for i in range(mat.shape[0]):
                for j in range(mat.shape[1]):
                    value = mat[i, j]
                    label = "" if not np.isfinite(value) else f"{value:.2f}"
                    ax.text(j, i, label, ha="center", va="center", fontsize=9, color="black")
            ax.set_title(f"{split} | {side}", fontsize=11)
            ax.set_xticks(np.arange(len(ASSETS)))
            ax.set_xticklabels(ASSETS)
            ax.set_yticks(np.arange(len(METHODS)))
            ax.set_yticklabels(METHOD_LABELS)
            ax.tick_params(axis="x", labelrotation=0)
            ax.set_xticks(np.arange(-0.5, len(ASSETS), 1), minor=True)
            ax.set_yticks(np.arange(-0.5, len(METHODS), 1), minor=True)
            ax.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
            ax.tick_params(which="minor", bottom=False, left=False)
    fig.suptitle(title, fontsize=14)
    if image is not None:
        cbar = fig.colorbar(image, ax=axes, shrink=0.92, pad=0.015)
        cbar.set_label(metric)
    fig.savefig(FIG_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    plot_matrix(
        "PctSpearman",
        "m104_ml_correlation_matrix_pct_spearman.png",
        "M10.4 vs ML Score Correlation Matrix (Percentile Spearman)",
    )
    plot_matrix(
        "RawSpearman",
        "m104_ml_correlation_matrix_raw_spearman.png",
        "M10.4 vs ML Score Correlation Matrix (Raw Spearman)",
    )
    print(FIG_DIR / "m104_ml_correlation_matrix_pct_spearman.png")
    print(FIG_DIR / "m104_ml_correlation_matrix_raw_spearman.png")


if __name__ == "__main__":
    main()
