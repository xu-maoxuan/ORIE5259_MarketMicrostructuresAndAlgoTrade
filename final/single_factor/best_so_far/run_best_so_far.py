"""Run the standardized Best-So-Far opportunity experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_best_so_far_edge_factors,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="Best-So-Far Edge",
        definition=(
            "Within each minute, `PrevBestAskSoFar` is the previous cumulative minimum ask and "
            "`PrevBestBidSoFar` is the previous cumulative maximum bid. "
            "`BuyBestSoFarEdge = PrevBestAskSoFar - AskPrice_1`; "
            "`SellBestSoFarEdge = BidPrice_1 - PrevBestBidSoFar`. "
            "The first tick in each minute is NaN, so it cannot trigger. Fixed thresholds use `> 0`; "
            "dynamic thresholds are past-only shifted 1000-tick q99.7."
        ),
        factor_func=add_best_so_far_edge_factors,
        factor_cols=["BuyBestSoFarEdge", "SellBestSoFarEdge"],
        threshold_cols=[
            "BuyBestSoFarEdge_BuyFixedThreshold",
            "SellBestSoFarEdge_SellFixedThreshold",
            "BuyBestSoFarEdge_BuyDynThreshold",
            "SellBestSoFarEdge_SellDynThreshold",
        ],
        export_cols=[
            "PrevBestAskSoFar",
            "PrevBestBidSoFar",
            "BuyBestSoFarEdge",
            "SellBestSoFarEdge",
            "BuyBestSoFarEdge_BuyFixedThreshold",
            "SellBestSoFarEdge_SellFixedThreshold",
            "BuyBestSoFarEdge_BuyDynThreshold",
            "SellBestSoFarEdge_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="BestSoFar Fixed",
                buy_signal_col="BuyBestSoFarEdge",
                buy_threshold_col="BuyBestSoFarEdge_BuyFixedThreshold",
                buy_op=">",
                sell_signal_col="SellBestSoFarEdge",
                sell_threshold_col="SellBestSoFarEdge_SellFixedThreshold",
                sell_op=">",
            ),
            ExperimentSpec(
                name="BestSoFar Dynamic",
                buy_signal_col="BuyBestSoFarEdge",
                buy_threshold_col="BuyBestSoFarEdge_BuyDynThreshold",
                buy_op=">",
                sell_signal_col="SellBestSoFarEdge",
                sell_threshold_col="SellBestSoFarEdge_SellDynThreshold",
                sell_op=">",
            ),
        ],
        prefix="best_so_far",
    )


if __name__ == "__main__":
    main()

