"""Run the standardized QueuePressure single-factor experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_queue_pressure_factors,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="QueuePressure_30s",
        definition=(
            "`QueuePressure_30s = rolling_30s_sum(DeltaBidSize_1 - DeltaAskSize_1) / "
            "rolling_30s_sum(abs(DeltaBidSize_1) + abs(DeltaAskSize_1))`, with top-book "
            "queue resets set to zero on price changes. BUY triggers with `>=`; SELL triggers "
            "with `<=`. Fixed thresholds are `+0.10` and `-0.10`; dynamic thresholds are "
            "past-only shifted 8min q85/q15."
        ),
        factor_func=add_queue_pressure_factors,
        factor_cols=["QueuePressure_30s"],
        threshold_cols=[
            "QueuePressure_BuyFixedThreshold",
            "QueuePressure_SellFixedThreshold",
            "QueuePressure_BuyDynThreshold",
            "QueuePressure_SellDynThreshold",
        ],
        export_cols=[
            "DeltaBidSize_1",
            "DeltaAskSize_1",
            "QueuePressure_Numerator_30s",
            "QueuePressure_Denominator_30s",
            "QueuePressure_30s",
            "QueuePressure_BuyFixedThreshold",
            "QueuePressure_SellFixedThreshold",
            "QueuePressure_BuyDynThreshold",
            "QueuePressure_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="QueuePressure Fixed",
                buy_signal_col="QueuePressure_30s",
                buy_threshold_col="QueuePressure_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="QueuePressure_30s",
                sell_threshold_col="QueuePressure_SellFixedThreshold",
                sell_op="<=",
            ),
            ExperimentSpec(
                name="QueuePressure Dynamic",
                buy_signal_col="QueuePressure_30s",
                buy_threshold_col="QueuePressure_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="QueuePressure_30s",
                sell_threshold_col="QueuePressure_SellDynThreshold",
                sell_op="<=",
            ),
        ],
        prefix="queue_pressure",
    )


if __name__ == "__main__":
    main()

