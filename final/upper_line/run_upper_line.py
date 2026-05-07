"""Run the future-looking upper-line execution benchmark.

BUY uses the minimum AskPrice_1 inside each minute.
SELL uses the maximum BidPrice_1 inside each minute.
This is intentionally non-causal and should only be used as a ceiling.
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from final.common.final_utils import (  # noqa: E402
    ensure_dirs,
    load_assets,
    run_upper_line_experiment,
    save_result_bundle,
    split_asset_frames_by_minutes,
    trigger_rate_table,
)


OUT_DIR = Path(__file__).resolve().parent


def write_report(out_dir: Path, result) -> None:
    overall = result.overall_table.copy()
    per_asset = result.per_asset_table.copy()
    trigger = trigger_rate_table(result)
    winner_spread = float(overall.loc[overall["Metric"] == "Average BUY-SELL Spread", "Improvement"].iloc[0])
    lines = [
        "# Upper Line Benchmark",
        "",
        "This benchmark is intentionally non-causal. It assumes perfect within-minute foresight.",
        "",
        "## Definition",
        "",
        "- BUY executes at the minimum `AskPrice_1` observed inside the minute.",
        "- SELL executes at the maximum `BidPrice_1` observed inside the minute.",
        "- TWAP baseline remains the first tick of the minute.",
        "- Improvement uses the project convention: higher is better.",
        "",
        "## Overall Ceiling",
        "",
        f"Upper-line spread improvement over TWAP: `{winner_spread:.6f}`.",
        "",
        overall.to_markdown(index=False),
        "",
        "## Per-Asset Ceiling",
        "",
        per_asset[
            [
                "Asset",
                "Buy_ImproveMean",
                "Sell_ImproveMean",
                "Spread_ImproveMean",
                "Buy_TriggerHit",
                "Sell_TriggerHit",
            ]
        ].to_markdown(index=False),
        "",
        "## Trigger / Fallback",
        "",
        trigger.to_markdown(index=False),
        "",
        "## Outputs",
        "",
        "- `data/`: per-minute upper-line execution detail and cumulative-vs-upper table.",
        "- `tables/`: full-sample and validation-split overall, per-asset, trigger/fallback, and describe tables.",
        "- `figures/`: full-sample and validation-split compact dashboard and cumulative-vs-upper plots.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames = load_assets()
    result = run_upper_line_experiment(frames)
    save_result_bundle(
        result,
        OUT_DIR,
        prefix="upper_line",
        save_dashboard=True,
        upper_result=result,
        scope_label="Full sample",
    )

    _, validation_frames = split_asset_frames_by_minutes(frames)
    validation_result = run_upper_line_experiment(validation_frames, factor_name="Upper Line Validation Split")
    save_result_bundle(
        validation_result,
        OUT_DIR,
        prefix="upper_line_validation",
        save_dashboard=True,
        upper_result=validation_result,
        scope_label="Validation split",
    )

    result.overall_table.to_csv(paths["tables"] / "upper_line_overall.csv", index=False)
    result.per_asset_table.to_csv(paths["tables"] / "upper_line_per_asset.csv", index=False)
    trigger_rate_table(result).to_csv(paths["tables"] / "upper_line_trigger_fallback.csv", index=False)
    result.overall_describe.to_csv(paths["tables"] / "upper_line_improvement_describe.csv")
    validation_result.overall_table.to_csv(paths["tables"] / "upper_line_validation_overall.csv", index=False)
    validation_result.per_asset_table.to_csv(paths["tables"] / "upper_line_validation_per_asset.csv", index=False)
    trigger_rate_table(validation_result).to_csv(paths["tables"] / "upper_line_validation_trigger_fallback.csv", index=False)

    ceiling_rows = []
    for asset, asset_result in result.by_asset.items():
        detail = pd.DataFrame(
            {
                "minute": asset_result.buy.twap_exec["minute"],
                "buy_twap": asset_result.buy.twap_prices,
                "buy_upper": asset_result.buy.adaptive_prices,
                "buy_upper_improvement": asset_result.buy.improvement,
                "sell_twap": asset_result.sell.twap_prices,
                "sell_upper": asset_result.sell.adaptive_prices,
                "sell_upper_improvement": asset_result.sell.improvement,
                "twap_spread": asset_result.full.twap_spread,
                "upper_spread": asset_result.full.adaptive_spread,
                "spread_upper_improvement": asset_result.full.spread_improvement,
            }
        )
        detail.to_csv(paths["data"] / f"upper_line_{asset}_minute_ceiling.csv", index=False)
        ceiling_rows.append(
            {
                "Asset": asset,
                "UpperBuyImproveMean": float(asset_result.buy.improvement.mean()),
                "UpperSellImproveMean": float(asset_result.sell.improvement.mean()),
                "UpperSpreadImproveMean": float(asset_result.full.spread_improvement.mean()),
            }
        )
    pd.DataFrame(ceiling_rows).to_csv(paths["tables"] / "upper_line_ceiling_by_asset.csv", index=False)

    write_report(OUT_DIR, result)
    print("Upper-line benchmark complete.")
    print(result.overall_table.to_string(index=False))


if __name__ == "__main__":
    main()
