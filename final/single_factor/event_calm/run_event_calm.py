"""Run the standardized EventCalmScore experiment."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from final.common.final_utils import (  # noqa: E402
    ExperimentSpec,
    add_event_calm_factor,
    standard_single_factor_run,
)


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    standard_single_factor_run(
        out_dir=OUT_DIR,
        title="EventCalmScore",
        definition=(
            "`CurrentEventIntensity_10s = rolling_10s_sum(Size * any_event_flag)`. "
            "`PastMedianEventIntensity_60s = rolling_60s_median(CurrentEventIntensity_10s).shift(1)`. "
            "`EventCalmScore = log1p(PastMedianEventIntensity_60s) - log1p(CurrentEventIntensity_10s)`. "
            "It is a non-directional calmness gate: BUY and SELL both trigger with `>=`. "
            "Fixed threshold is `0.0`; dynamic threshold is past-only shifted 60min q95."
        ),
        factor_func=add_event_calm_factor,
        factor_cols=["EventCalmScore"],
        threshold_cols=[
            "EventCalmScore_BuyFixedThreshold",
            "EventCalmScore_SellFixedThreshold",
            "EventCalmScore_BuyDynThreshold",
            "EventCalmScore_SellDynThreshold",
        ],
        export_cols=[
            "EventSize",
            "CurrentEventIntensity_10s",
            "PastMedianEventIntensity_60s",
            "EventCalmScore",
            "EventCalmScore_BuyFixedThreshold",
            "EventCalmScore_SellFixedThreshold",
            "EventCalmScore_BuyDynThreshold",
            "EventCalmScore_SellDynThreshold",
        ],
        specs=[
            ExperimentSpec(
                name="EventCalm Fixed",
                buy_signal_col="EventCalmScore",
                buy_threshold_col="EventCalmScore_BuyFixedThreshold",
                buy_op=">=",
                sell_signal_col="EventCalmScore",
                sell_threshold_col="EventCalmScore_SellFixedThreshold",
                sell_op=">=",
            ),
            ExperimentSpec(
                name="EventCalm Dynamic",
                buy_signal_col="EventCalmScore",
                buy_threshold_col="EventCalmScore_BuyDynThreshold",
                buy_op=">=",
                sell_signal_col="EventCalmScore",
                sell_threshold_col="EventCalmScore_SellDynThreshold",
                sell_op=">=",
            ),
        ],
        prefix="event_calm",
    )


if __name__ == "__main__":
    main()

