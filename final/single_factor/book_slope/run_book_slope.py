"""Run the standardized BookSlopeImbalance single-factor experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_book_slope_imbalance,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="BookSlopeImbalance_5",
        definition=(
            "`AskSlope_5` and `BidSlope_5` are visible-size weighted average distances from "
            "the best ask/bid to deeper book levels. "
            "`BookSlopeImbalance_5 = (AskSlope_5 - BidSlope_5) / (AskSlope_5 + BidSlope_5)`. "
            "Positive values mean the ask ladder is relatively steeper/thinner. BUY triggers "
            "with `>=`; SELL triggers with `<=`. Fixed thresholds are `+0.05` and `-0.05`; "
            "dynamic thresholds are past-only shifted 1000-tick q85/q15."
        ),
        factor_func=add_book_slope_imbalance,
        factor_cols=["BookSlopeImbalance_5"],
        threshold_cols=[
            "BookSlopeImbalance_5_BuyFixedThreshold",
            "BookSlopeImbalance_5_SellFixedThreshold",
            "BookSlopeImbalance_5_BuyDynThreshold",
            "BookSlopeImbalance_5_SellDynThreshold",
        ],
        export_cols=[
            "AskSlope_5",
            "BidSlope_5",
            "BookSlopeImbalance_5",
            "BookSlopeImbalance_5_BuyFixedThreshold",
            "BookSlopeImbalance_5_SellFixedThreshold",
            "BookSlopeImbalance_5_BuyDynThreshold",
            "BookSlopeImbalance_5_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="BookSlope Fixed",
                buy_signal_col="BookSlopeImbalance_5",
                buy_threshold_col="BookSlopeImbalance_5_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="BookSlopeImbalance_5",
                sell_threshold_col="BookSlopeImbalance_5_SellFixedThreshold",
                sell_op="<=",
            ),
            ExperimentSpec(
                name="BookSlope Dynamic",
                buy_signal_col="BookSlopeImbalance_5",
                buy_threshold_col="BookSlopeImbalance_5_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="BookSlopeImbalance_5",
                sell_threshold_col="BookSlopeImbalance_5_SellDynThreshold",
                sell_op="<=",
            ),
        ],
        prefix="book_slope",
    )


if __name__ == "__main__":
    main()

