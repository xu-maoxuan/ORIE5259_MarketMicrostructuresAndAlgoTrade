"""Run the standardized SpreadCompression single-factor experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_spread_compression_factor,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="SpreadCompression_60s",
        definition=(
            "`PastMedianSpread_60s = rolling_60s_median(Spread).shift(1)`.\n\n"
            "`SpreadCompression_60s = (PastMedianSpread_60s - Spread) / PastMedianSpread_60s`.\n\n"
            "BUY and SELL both trigger when current spread is tighter than the threshold. "
            "Fixed threshold is `0.05`; dynamic threshold is past-only shifted 300s q90."
        ),
        factor_func=add_spread_compression_factor,
        factor_cols=["SpreadCompression_60s"],
        threshold_cols=[
            "SpreadCompression_60s_BuyFixedThreshold",
            "SpreadCompression_60s_SellFixedThreshold",
            "SpreadCompression_60s_BuyDynThreshold",
            "SpreadCompression_60s_SellDynThreshold",
        ],
        export_cols=[
            "PastMedianSpread_60s",
            "SpreadCompression_60s",
            "SpreadCompression_60s_BuyFixedThreshold",
            "SpreadCompression_60s_SellFixedThreshold",
            "SpreadCompression_60s_BuyDynThreshold",
            "SpreadCompression_60s_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="SpreadCompression Fixed",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_SellFixedThreshold",
                sell_op=">=",
            ),
            ExperimentSpec(
                name="SpreadCompression Dynamic",
                buy_signal_col="SpreadCompression_60s",
                buy_threshold_col="SpreadCompression_60s_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="SpreadCompression_60s",
                sell_threshold_col="SpreadCompression_60s_SellDynThreshold",
                sell_op=">=",
            ),
        ],
        prefix="spread_compression",
    )


if __name__ == "__main__":
    main()

