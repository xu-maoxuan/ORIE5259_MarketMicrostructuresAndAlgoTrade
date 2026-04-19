"""Execution evaluation framework package.

Provides reusable functions for:
- data loading and feature engineering
- TWAP vs adaptive backtests
- statistics and summary tables
- standard plotting reports
"""

from .data import (
    add_minute_bucket,
    add_obi,
    add_rolling_quantile_threshold,
    load_lob_data,
)
from .backtest import (
    SideBacktestResult,
    as_dict,
    compute_improvement,
    execute_threshold_strategy,
    execute_twap,
    run_side_backtest_threshold,
    side_performance_table,
)
from .metrics import (
    FullBacktestResult,
    build_full_backtest_result,
    describe_full_backtest,
    describe_series,
)
from .experiment import (
    AssetBacktestResult,
    FactorSpec,
    MultiAssetBacktestResult,
    compare_experiments_overall,
    compare_experiments_per_asset,
    run_factor_experiment,
    run_and_plot_factor_experiment,
    run_multi_asset_backtest,
    trigger_rate_table,
)
from .plotting import (
    plot_asset_buy_sell_distributions,
    plot_asset_trigger_timeline,
    plot_cumulative_improvement,
    plot_cumulative_by_asset,
    plot_compact_dashboard,
    plot_execution_curve,
    plot_experiment_comparison,
    plot_factor_distribution,
    plot_factor_price_panel,
    plot_full_report,
    plot_improvement_hist,
    plot_price_distribution,
    plot_spread_distribution,
)

__all__ = [
    "load_lob_data",
    "add_minute_bucket",
    "add_obi",
    "add_rolling_quantile_threshold",
    "execute_twap",
    "execute_threshold_strategy",
    "compute_improvement",
    "run_side_backtest_threshold",
    "side_performance_table",
    "as_dict",
    "SideBacktestResult",
    "build_full_backtest_result",
    "describe_series",
    "describe_full_backtest",
    "FullBacktestResult",
    "FactorSpec",
    "AssetBacktestResult",
    "MultiAssetBacktestResult",
    "run_multi_asset_backtest",
    "run_factor_experiment",
    "run_and_plot_factor_experiment",
    "compare_experiments_overall",
    "compare_experiments_per_asset",
    "trigger_rate_table",
    "plot_execution_curve",
    "plot_price_distribution",
    "plot_improvement_hist",
    "plot_cumulative_improvement",
    "plot_cumulative_by_asset",
    "plot_spread_distribution",
    "plot_full_report",
    "plot_compact_dashboard",
    "plot_experiment_comparison",
    "plot_asset_buy_sell_distributions",
    "plot_asset_trigger_timeline",
    "plot_factor_distribution",
    "plot_factor_price_panel",
]
