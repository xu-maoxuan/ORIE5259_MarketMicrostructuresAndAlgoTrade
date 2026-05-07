"""Run the standardized CancelDepletionPressure experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_cancel_depletion_pressure_factors,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="CancelDepletionPressure_30s",
        definition=(
            "`CancelDeleteFlag = max(PartialCancel, FullDelete)`. "
            "`CancelDepletionPressure_30s = rolling_30s_sum(-Direction * Size * CancelDeleteFlag) / "
            "rolling_30s_sum(Size * CancelDeleteFlag)`. Positive values mean ask-side liquidity "
            "depletion pressure; negative values mean bid-side depletion pressure. BUY triggers "
            "with `>=`; SELL triggers with `<=`. Fixed thresholds are `+0.10` and `-0.10`; "
            "dynamic thresholds are past-only shifted 30min q85/q15."
        ),
        factor_func=add_cancel_depletion_pressure_factors,
        factor_cols=["CancelDepletionPressure_30s"],
        threshold_cols=[
            "CancelDepletionPressure_BuyFixedThreshold",
            "CancelDepletionPressure_SellFixedThreshold",
            "CancelDepletionPressure_BuyDynThreshold",
            "CancelDepletionPressure_SellDynThreshold",
        ],
        export_cols=[
            "CancelDeleteFlag",
            "CancelDeleteSignedVol_30s",
            "CancelDeleteVol_30s",
            "CancelDeleteEventCount_30s",
            "CancelDepletionPressure_30s",
            "CancelDepletionPressure_BuyFixedThreshold",
            "CancelDepletionPressure_SellFixedThreshold",
            "CancelDepletionPressure_BuyDynThreshold",
            "CancelDepletionPressure_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="CancelDepletion Fixed",
                buy_signal_col="CancelDepletionPressure_30s",
                buy_threshold_col="CancelDepletionPressure_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="CancelDepletionPressure_30s",
                sell_threshold_col="CancelDepletionPressure_SellFixedThreshold",
                sell_op="<=",
            ),
            ExperimentSpec(
                name="CancelDepletion Dynamic",
                buy_signal_col="CancelDepletionPressure_30s",
                buy_threshold_col="CancelDepletionPressure_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="CancelDepletionPressure_30s",
                sell_threshold_col="CancelDepletionPressure_SellDynThreshold",
                sell_op="<=",
            ),
        ],
        prefix="cancel_depletion",
    )


if __name__ == "__main__":
    main()

