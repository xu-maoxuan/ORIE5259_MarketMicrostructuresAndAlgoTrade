"""Run the standardized Microprice + Queue confirmation experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_microprice_queue_factors,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="MPQ: MicropriceEdge_1 with QueuePressure_30s confirmation",
        definition=(
            "`Microprice_1 = (AskPrice_1 * BidSize_1 + BidPrice_1 * AskSize_1) / "
            "(BidSize_1 + AskSize_1)`.\n\n"
            "`MicropriceEdge_1 = (Microprice_1 - MidPrice) / Spread`.\n\n"
            "`QueuePressure_30s` is the rolling top-book replenishment/depletion pressure. "
            "BUY keeps `MicropriceEdge_1` only when `QueuePressure_30s >= 0` and triggers "
            "with `>=`; SELL keeps it only when `QueuePressure_30s <= 0` and triggers with `<=`. "
            "Fixed thresholds are `+0.10` and `-0.10`; dynamic thresholds are past-only shifted "
            "8min q85/q15 with expanding warm-up."
        ),
        factor_func=add_microprice_queue_factors,
        factor_cols=["MicropriceEdge_1", "QueuePressure_30s"],
        threshold_cols=[
            "MicropriceEdge_1_BuyFixedThreshold",
            "MicropriceEdge_1_SellFixedThreshold",
            "MicropriceEdge_1_BuyDynThreshold",
            "MicropriceEdge_1_SellDynThreshold",
        ],
        export_cols=[
            "Microprice_1",
            "MicropriceEdge_1",
            "QueuePressure_30s",
            "MPQ_BuySignal",
            "MPQ_SellSignal",
            "MicropriceEdge_1_BuyFixedThreshold",
            "MicropriceEdge_1_SellFixedThreshold",
            "MicropriceEdge_1_BuyDynThreshold",
            "MicropriceEdge_1_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="MPQ Fixed",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellFixedThreshold",
                sell_op="<=",
            ),
            ExperimentSpec(
                name="MPQ Dynamic",
                buy_signal_col="MPQ_BuySignal",
                buy_threshold_col="MicropriceEdge_1_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="MPQ_SellSignal",
                sell_threshold_col="MicropriceEdge_1_SellDynThreshold",
                sell_op="<=",
            ),
        ],
        prefix="mpq",
    )


if __name__ == "__main__":
    main()

