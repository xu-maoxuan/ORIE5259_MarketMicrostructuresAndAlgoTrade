"""M9 improvement research: opportunity/urgency and regime-aware urgency.

This folder isolates the next line of work after M9. The goal is not to tune
minor thresholds, but to test two structural upgrades:

1. combine current execution opportunity with adverse-move urgency;
2. let the urgency factor weights change by simple market regimes.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Mapping, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from final.common.final_utils import (
    ExperimentSpec,
    TICKERS,
    causal_rolling_quantile,
    ensure_dirs,
    export_factor_data,
    factor_sanity_table,
    load_assets,
    run_priority_by_asset,
    run_specs_by_asset,
    run_upper_line_experiment,
    save_experiment_collection,
    save_result_bundle,
    split_asset_frames_by_minutes,
)
from final.deep_fusion_research.run_deep_fusion_research import (
    PREDICTIVE_FACTOR_COLS,
    add_adverse_move_targets,
    add_predictive_urgency_columns,
    add_rich_factor_library,
    baseline_b_result,
    b_anchor_small_mpq_wdi_rescue_result,
    causal_rank_score,
    run_predictive_urgency_rescue,
    safe_name,
    select_predictive_urgency_components,
)


OUT_DIR = Path(__file__).resolve().parent
REGIMES = ["extreme_imbalance", "wide_spread", "active_flow", "normal"]


def prepare_frames() -> dict[str, pd.DataFrame]:
    return {asset: add_rich_factor_library(df) for asset, df in load_assets().items()}


def add_opportunity_urgency_columns(
    frames: Mapping[str, pd.DataFrame],
    urgency_prefix: str = "PredictiveUrgency",
    output_prefix: str = "OpportunityUrgency",
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        opportunity_components = {
            "BUY": [
                ("SpreadCompression_60s", True),
                ("BuyBestSoFarEdge", True),
                ("BuyRollingAskEdge_60s", True),
            ],
            "SELL": [
                ("SpreadCompression_60s", True),
                ("SellBestSoFarEdge", True),
                ("SellRollingBidEdge_60s", True),
            ],
        }
        for side in ["BUY", "SELL"]:
            opportunity_parts = [
                causal_rank_score(out[col], window="8min", min_periods=120, high=high).fillna(0.0)
                for col, high in opportunity_components[side]
            ]
            opportunity = pd.concat(opportunity_parts, axis=1).mean(axis=1)
            urgency = out[f"{urgency_prefix}_{side}Score"].fillna(0.0)
            score = 0.50 * opportunity + 0.50 * urgency
            out[f"{output_prefix}_{side}OpportunityScore"] = opportunity
            out[f"{output_prefix}_{side}Score"] = score
            out[f"{output_prefix}_{side}Q80"] = causal_rolling_quantile(
                score, "8min", 0.80, 120, expanding_fallback=True
            )
            boost_score = (urgency + 0.25 * opportunity.where(opportunity >= 0.60, 0.0)).clip(upper=1.0)
            out[f"{output_prefix}Boost_{side}Score"] = boost_score
            out[f"{output_prefix}Boost_{side}Q80"] = causal_rolling_quantile(
                boost_score, "8min", 0.80, 120, expanding_fallback=True
            )
            conflict_score = urgency.copy()
            conflict_score = conflict_score.where(~((urgency < 0.70) & (opportunity < 0.40)), urgency - 0.15)
            conflict_score = conflict_score.where(~((urgency >= 0.70) & (opportunity >= 0.60)), urgency + 0.10)
            conflict_score = conflict_score.clip(lower=0.0, upper=1.0)
            out[f"{output_prefix}Conflict_{side}Score"] = conflict_score
            out[f"{output_prefix}Conflict_{side}Q80"] = causal_rolling_quantile(
                conflict_score, "8min", 0.80, 120, expanding_fallback=True
            )
            base_urgency_threshold = causal_rolling_quantile(
                urgency, "8min", 0.80, 120, expanding_fallback=True
            )
            assisted_threshold = (base_urgency_threshold - 0.10 * (opportunity >= 0.65).astype(float)).clip(lower=0.0)
            out[f"{output_prefix}Assist_{side}Score"] = urgency
            out[f"{output_prefix}Assist_{side}Q80"] = assisted_threshold
        out_frames[asset] = out
    return out_frames


def add_market_regime_columns(frames: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        abs_wdi = out["WeightedDepthImbalance_5"].abs()
        out["Spread_Q70_Regime"] = causal_rolling_quantile(
            out["Spread"], "30min", 0.70, 200, expanding_fallback=True
        )
        out["AbsWDI_Q80_Regime"] = causal_rolling_quantile(
            abs_wdi, "8min", 0.80, 120, expanding_fallback=True
        )
        out["EventCalm_Q30_Regime"] = causal_rolling_quantile(
            out["EventCalmScore"], "60min", 0.30, 200, expanding_fallback=True
        )
        conditions = [
            abs_wdi >= out["AbsWDI_Q80_Regime"],
            out["Spread"] >= out["Spread_Q70_Regime"],
            out["EventCalmScore"] <= out["EventCalm_Q30_Regime"],
        ]
        choices = ["extreme_imbalance", "wide_spread", "active_flow"]
        out["MarketRegime"] = np.select(conditions, choices, default="normal")
        out_frames[asset] = out
    return out_frames


def add_decision_context_columns(
    frames: Mapping[str, pd.DataFrame],
    predictive_components: Mapping[tuple[str, str], Sequence[tuple[str, str, float, float]]],
    base_prefix: str = "OpportunityUrgencyConflict",
    output_prefix: str = "ContextOpportunityUrgency",
) -> dict[str, pd.DataFrame]:
    """Add normalized task-context scores for deciding whether urgency is actionable."""
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        total_depth = out[[f"BidSize_{i}" for i in range(1, 6)] + [f"AskSize_{i}" for i in range(1, 6)]].astype(float).sum(axis=1)
        past_depth = total_depth.shift(1).rolling("60s", min_periods=1).median()
        liquidity_thin_raw = ((past_depth - total_depth) / past_depth.replace(0.0, np.nan)).replace([np.inf, -np.inf], np.nan)
        liquidity_thin = causal_rank_score(liquidity_thin_raw, window="8min", min_periods=120, high=True).fillna(0.0)
        activity = causal_rank_score(out["EventCalmScore"], window="60min", min_periods=200, high=False).fillna(0.0)
        out["DecisionContext_LiquidityThinScore"] = liquidity_thin
        out["DecisionContext_ActivityScore"] = activity

        minute_first_ask = out.groupby("Minute", sort=True)["AskPrice_1"].transform("first")
        minute_first_bid = out.groupby("Minute", sort=True)["BidPrice_1"].transform("first")
        side_trend = {
            "BUY": out["AskPrice_1"].astype(float) - minute_first_ask.astype(float),
            "SELL": minute_first_bid.astype(float) - out["BidPrice_1"].astype(float),
        }
        for side in ["BUY", "SELL"]:
            component_scores = []
            for factor, direction, _, _ in predictive_components[(asset, side)]:
                score = causal_rank_score(out[factor], window="8min", min_periods=120, high=(direction == "high")).fillna(0.0)
                component_scores.append(score)
            component_matrix = pd.concat(component_scores, axis=1)
            agreement = (component_matrix >= 0.70).mean(axis=1)
            trend_risk = causal_rank_score(side_trend[side], window="8min", min_periods=120, high=True).fillna(0.0)
            time_pressure = out["MinuteProgress"].clip(lower=0.0, upper=1.0).fillna(0.0)
            context = (
                0.30 * time_pressure
                + 0.25 * agreement
                + 0.20 * trend_risk
                + 0.15 * liquidity_thin
                + 0.10 * activity
            ).clip(lower=0.0, upper=1.0)
            out[f"DecisionContext_{side}AgreementScore"] = agreement
            out[f"DecisionContext_{side}TrendRiskScore"] = trend_risk
            out[f"DecisionContext_{side}Score"] = context

            base_score = out[f"{base_prefix}_{side}Score"].fillna(0.0)
            urgency = out[f"PredictiveUrgency_{side}Score"].fillna(0.0)
            opportunity = out[f"OpportunityUrgency_{side}OpportunityScore"].fillna(0.0)
            context_score = base_score.copy()
            context_score = context_score + 0.12 * ((context >= 0.65) & (urgency >= 0.60)).astype(float)
            context_score = context_score - 0.10 * ((context <= 0.35) & (opportunity <= 0.45) & (urgency < 0.80)).astype(float)
            context_score = context_score.clip(lower=0.0, upper=1.0)
            out[f"{output_prefix}_{side}Score"] = context_score
            out[f"{output_prefix}_{side}Q80"] = causal_rolling_quantile(
                context_score, "8min", 0.80, 120, expanding_fallback=True
            )

            base_urgency_threshold = causal_rolling_quantile(urgency, "8min", 0.80, 120, expanding_fallback=True)
            context_assisted_threshold = (
                base_urgency_threshold
                - 0.08 * ((context >= 0.65) & (opportunity >= 0.55)).astype(float)
                - 0.05 * ((time_pressure >= 0.80) & (agreement >= 0.50)).astype(float)
            ).clip(lower=0.0)
            out[f"{output_prefix}Assist_{side}Score"] = urgency
            out[f"{output_prefix}Assist_{side}Q80"] = context_assisted_threshold
        out_frames[asset] = out
    return out_frames


def select_regime_urgency_components(
    train_frames: Mapping[str, pd.DataFrame],
    global_components: Mapping[tuple[str, str], Sequence[tuple[str, str, float, float]]],
    max_components: int = 4,
    min_abs_ic: float = 0.03,
    min_rows: int = 150,
) -> tuple[dict[tuple[str, str, str], list[tuple[str, str, float, float]]], pd.DataFrame, pd.DataFrame]:
    rows = []
    components: dict[tuple[str, str, str], list[tuple[str, str, float, float]]] = {}
    for asset in TICKERS:
        train = add_adverse_move_targets(train_frames[asset])
        for side, target in [("BUY", "BuyAdverseMoveToMinuteEnd"), ("SELL", "SellAdverseMoveToMinuteEnd")]:
            for regime in REGIMES:
                regime_train = train.loc[train["MarketRegime"] == regime]
                for factor in PREDICTIVE_FACTOR_COLS:
                    pair = regime_train[[factor, target]].replace([np.inf, -np.inf], np.nan).dropna()
                    if len(pair) < min_rows or pair[factor].nunique() < 3:
                        ic = np.nan
                    else:
                        ic = float(pair[factor].corr(pair[target], method="spearman"))
                    rows.append(
                        {
                            "Asset": asset,
                            "Side": side,
                            "Regime": regime,
                            "Factor": factor,
                            "Rows": len(pair),
                            "SpearmanIC": ic,
                            "AbsIC": abs(ic) if pd.notna(ic) else np.nan,
                        }
                    )
    ic_table = pd.DataFrame(rows)
    component_rows = []
    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            for regime in REGIMES:
                subset = ic_table[
                    (ic_table["Asset"] == asset)
                    & (ic_table["Side"] == side)
                    & (ic_table["Regime"] == regime)
                    & (ic_table["AbsIC"] >= min_abs_ic)
                ].copy()
                if subset.empty:
                    selected = list(global_components[(asset, side)])
                    source = "global_fallback"
                else:
                    subset = subset.sort_values("AbsIC", ascending=False).head(max_components)
                    total = float(subset["AbsIC"].sum())
                    selected = []
                    source = "regime_ic"
                    for _, row in subset.iterrows():
                        weight = float(row["AbsIC"] / total) if total > 0 else 1.0 / len(subset)
                        direction = "high" if row["SpearmanIC"] >= 0 else "low"
                        selected.append((str(row["Factor"]), direction, weight, float(row["SpearmanIC"])))
                components[(asset, side, regime)] = selected
                for factor, direction, weight, ic in selected:
                    component_rows.append(
                        {
                            "Asset": asset,
                            "Side": side,
                            "Regime": regime,
                            "Factor": factor,
                            "DirectionForUrgency": direction,
                            "Weight": weight,
                            "SpearmanIC": ic,
                            "Source": source,
                        }
                    )
    return components, ic_table, pd.DataFrame(component_rows)


def add_regime_urgency_columns(
    frames: Mapping[str, pd.DataFrame],
    regime_components: Mapping[tuple[str, str, str], Sequence[tuple[str, str, float, float]]],
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        for side in ["BUY", "SELL"]:
            score = pd.Series(0.0, index=out.index)
            for regime in REGIMES:
                regime_score = pd.Series(0.0, index=out.index)
                total_weight = 0.0
                for factor, direction, weight, _ in regime_components[(asset, side, regime)]:
                    rank = causal_rank_score(out[factor], window="8min", min_periods=120, high=(direction == "high"))
                    regime_score = regime_score + float(weight) * rank.fillna(0.0)
                    total_weight += float(weight)
                if total_weight > 0:
                    regime_score = regime_score / total_weight
                mask = out["MarketRegime"] == regime
                score.loc[mask] = regime_score.loc[mask]
            out[f"RegimeUrgency_{side}Score"] = score
            out[f"RegimeUrgency_{side}Q80"] = causal_rolling_quantile(
                score, "8min", 0.80, 120, expanding_fallback=True
            )
        out_frames[asset] = out
    return out_frames


def run_opportunity_urgency_rescue(
    frames: Mapping[str, pd.DataFrame],
    prefix: str,
    name: str,
):
    rules = {}
    for asset in TICKERS:
        if asset in {"AMZN", "GOOG"}:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    },
                    {
                        "name": "opportunity_urgency",
                        "signal_col": f"{prefix}_BUYScore",
                        "threshold_col": f"{prefix}_BUYQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                ],
                "SELL": [
                    {
                        "name": "spread_anchor",
                        "signal_col": "SpreadCompression_60s",
                        "threshold_col": "SpreadCompression_60s_Q90",
                        "op": ">=",
                    },
                    {
                        "name": "opportunity_urgency",
                        "signal_col": f"{prefix}_SELLScore",
                        "threshold_col": f"{prefix}_SELLQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                ],
            }
        else:
            rules[asset] = {
                "BUY": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_BuySignal",
                        "threshold_col": "MPQSoft_BuyQ90",
                        "op": ">=",
                    },
                    {
                        "name": "opportunity_urgency",
                        "signal_col": f"{prefix}_BUYScore",
                        "threshold_col": f"{prefix}_BUYQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_BuyQ90",
                        "op": ">=",
                        "min_progress": 0.67,
                    },
                ],
                "SELL": [
                    {
                        "name": "small_mpqsoft",
                        "signal_col": "MPQSoft_SellSignal",
                        "threshold_col": "MPQSoft_SellQ10",
                        "op": "<=",
                    },
                    {
                        "name": "opportunity_urgency",
                        "signal_col": f"{prefix}_SELLScore",
                        "threshold_col": f"{prefix}_SELLQ80",
                        "op": ">=",
                        "min_progress": 0.50,
                    },
                    {
                        "name": "late_wdi",
                        "signal_col": "WeightedDepthImbalance_5",
                        "threshold_col": "WeightedDepthImbalance_5_SellQ10",
                        "op": "<=",
                        "min_progress": 0.67,
                    },
                ],
            }
    return run_priority_by_asset(frames, name, rules)


def build_results(frames: Mapping[str, pd.DataFrame]):
    return {
        "B Baseline AssetAware SpreadMPQ": baseline_b_result(frames),
        "M9 TrainIC PredictiveUrgency Rescue": run_predictive_urgency_rescue(frames),
        "M10 Opportunity + Urgency Rescue": run_opportunity_urgency_rescue(
            frames, "OpportunityUrgency", "M10 Opportunity + Urgency Rescue"
        ),
        "M10.1 Urgency + Opportunity Boost": run_opportunity_urgency_rescue(
            frames, "OpportunityUrgencyBoost", "M10.1 Urgency + Opportunity Boost"
        ),
        "M10.2 ConflictAware OpportunityUrgency": run_opportunity_urgency_rescue(
            frames, "OpportunityUrgencyConflict", "M10.2 ConflictAware OpportunityUrgency"
        ),
        "M10.3 Opportunity-Assisted Urgency Threshold": run_opportunity_urgency_rescue(
            frames, "OpportunityUrgencyAssist", "M10.3 Opportunity-Assisted Urgency Threshold"
        ),
        "M10.4 Context-Aware Conflict Fusion": run_opportunity_urgency_rescue(
            frames, "ContextOpportunityUrgency", "M10.4 Context-Aware Conflict Fusion"
        ),
        "M10.5 Context-Assisted Urgency Threshold": run_opportunity_urgency_rescue(
            frames, "ContextOpportunityUrgencyAssist", "M10.5 Context-Assisted Urgency Threshold"
        ),
        "M11 Regime Opportunity + Urgency Rescue": run_opportunity_urgency_rescue(
            frames, "RegimeOpportunityUrgency", "M11 Regime Opportunity + Urgency Rescue"
        ),
    }


def save_comparison_plot(overall: pd.DataFrame, out_dir: Path, prefix: str, title: str) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.copy()
    x = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.bar(x - 0.25, plot_df["Buy_Improve"], width=0.25, label="BUY", color="tab:green", alpha=0.82)
    ax.bar(x, plot_df["Sell_Improve"], width=0.25, label="SELL", color="tab:red", alpha=0.82)
    ax.bar(x + 0.25, plot_df["Spread_Improve"], width=0.25, label="SPREAD", color="tab:blue", alpha=0.82)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(plot_df["Experiment"], rotation=25, ha="right")
    ax.set_ylabel("Improvement")
    ax.set_title(title)
    ax.grid(True, axis="y", alpha=0.24)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_report(
    out_dir: Path,
    validation_overall: pd.DataFrame,
    full_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    predictive_components: pd.DataFrame,
    regime_components: pd.DataFrame,
) -> None:
    b_val = float(validation_overall.loc[validation_overall["Experiment"] == "B Baseline AssetAware SpreadMPQ", "Spread_Improve"].iloc[0])
    m9_val = float(validation_overall.loc[validation_overall["Experiment"] == "M9 TrainIC PredictiveUrgency Rescue", "Spread_Improve"].iloc[0])
    m10_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10 Opportunity + Urgency Rescue", "Spread_Improve"].iloc[0])
    m101_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10.1 Urgency + Opportunity Boost", "Spread_Improve"].iloc[0])
    m102_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10.2 ConflictAware OpportunityUrgency", "Spread_Improve"].iloc[0])
    m103_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10.3 Opportunity-Assisted Urgency Threshold", "Spread_Improve"].iloc[0])
    m104_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10.4 Context-Aware Conflict Fusion", "Spread_Improve"].iloc[0])
    m105_val = float(validation_overall.loc[validation_overall["Experiment"] == "M10.5 Context-Assisted Urgency Threshold", "Spread_Improve"].iloc[0])
    m11_val = float(validation_overall.loc[validation_overall["Experiment"] == "M11 Regime Opportunity + Urgency Rescue", "Spread_Improve"].iloc[0])
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    lines = [
        "# M9 Improvement Research",
        "",
        "## Methods",
        "",
        "M10 Opportunity + Urgency Rescue: keeps M9's main routing, but replaces pure urgency rescue with a 50/50 blend of current opportunity and predictive urgency.",
        "",
        "M10.1 Urgency + Opportunity Boost: keeps urgency as the main score and only lets opportunity add a small boost when the current execution opportunity is strong.",
        "",
        "M10.2 ConflictAware OpportunityUrgency: starts from urgency, penalizes weak-urgency/weak-opportunity conflicts, and boosts ticks where both urgency and opportunity are strong.",
        "",
        "M10.3 Opportunity-Assisted Urgency Threshold: keeps the M9 urgency score unchanged, but lowers the rescue threshold when current opportunity is strong.",
        "",
        "M10.4 Context-Aware Conflict Fusion: extends M10.2 with normalized decision context: time pressure, urgency agreement, adverse trend, liquidity thinness, and event activity.",
        "",
        "M10.5 Context-Assisted Urgency Threshold: keeps M9 urgency unchanged, but lowers the rescue threshold when decision context and opportunity are both supportive.",
        "",
        "M11 Regime Opportunity + Urgency Rescue: keeps M10's opportunity layer, but switches urgency factor weights by market regime: extreme imbalance, wide spread, active flow, or normal.",
        "",
        "## Headline",
        "",
        f"B validation spread improvement: `{b_val:.6f}`.",
        f"M9 validation spread improvement: `{m9_val:.6f}`.",
        f"M10 validation spread improvement: `{m10_val:.6f}`.",
        f"M10.1 validation spread improvement: `{m101_val:.6f}`.",
        f"M10.2 validation spread improvement: `{m102_val:.6f}`.",
        f"M10.3 validation spread improvement: `{m103_val:.6f}`.",
        f"M10.4 validation spread improvement: `{m104_val:.6f}`.",
        f"M10.5 validation spread improvement: `{m105_val:.6f}`.",
        f"M11 validation spread improvement: `{m11_val:.6f}`.",
        f"Best validation method: `{best['Experiment']}` with `{best['Spread_Improve']:.6f}`.",
        "",
        "## Validation Overall",
        "",
        validation_overall.to_markdown(index=False),
        "",
        "## Full Overall",
        "",
        full_overall.to_markdown(index=False),
        "",
        "## Validation Per-Asset Spread Improvement",
        "",
        validation_per_asset.pivot(index="Asset", columns="Experiment", values="Spread_ImproveMean").to_markdown(),
        "",
        "## Predictive Urgency Components",
        "",
        predictive_components.to_markdown(index=False),
        "",
        "## Regime Urgency Components",
        "",
        regime_components.to_markdown(index=False),
        "",
        "## Interpretation",
        "",
        "- M10 beats B but does not beat M9 on validation. Adding opportunity as a flat 50/50 blend helps AMZN and INTC slightly, but it weakens GOOG because the extra opportunity requirement filters out some useful urgency rescues.",
        "- M10.1/M10.2/M10.3 test softer multi-feature fusion: opportunity can boost, moderate, or lower the threshold of urgency, while urgency remains the primary adverse-move signal.",
        "- M10.4/M10.5 add task-context features on a normalized 0-1 scale. This checks whether urgency/opportunity should be trusted more when time pressure, signal agreement, adverse trend, liquidity thinness, and event activity line up.",
        "- M10.4 is the best validation result in this branch. The improvement is still modest, but it is directionally meaningful because the context features improve both AMZN/GOOG and preserve INTC/MSFT.",
        "- M11 is close to M9 on the full sample, but weaker on validation. The regime-specific IC weights fit train sub-states, yet the regime partitions are still too noisy to transfer cleanly.",
        "- For this branch, the best path is M10.4-style context-aware fusion rather than flat averaging or hard regime partitioning.",
        "",
        "## Outputs",
        "",
        "- `tables/`: full/validation comparisons, component tables, trigger/fallback tables.",
        "- `figures/`: full and validation compact dashboards plus cumulative-vs-upper plots.",
        "- `data/`: factor exports and execution details.",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    frames = prepare_frames()
    train_frames, _ = split_asset_frames_by_minutes(frames)

    predictive_components, predictive_ic_table, predictive_component_table = select_predictive_urgency_components(train_frames)
    predictive_ic_table.to_csv(paths["tables"] / "predictive_urgency_ic.csv", index=False)
    predictive_component_table.to_csv(paths["tables"] / "predictive_urgency_components.csv", index=False)

    frames = add_predictive_urgency_columns(frames, predictive_components)
    frames = add_opportunity_urgency_columns(frames, urgency_prefix="PredictiveUrgency", output_prefix="OpportunityUrgency")
    frames = add_decision_context_columns(frames, predictive_components)
    frames = add_market_regime_columns(frames)
    train_frames, _ = split_asset_frames_by_minutes(frames)
    regime_components, regime_ic_table, regime_component_table = select_regime_urgency_components(
        train_frames, predictive_components
    )
    regime_ic_table.to_csv(paths["tables"] / "regime_urgency_ic.csv", index=False)
    regime_component_table.to_csv(paths["tables"] / "regime_urgency_components.csv", index=False)

    frames = add_regime_urgency_columns(frames, regime_components)
    frames = add_opportunity_urgency_columns(frames, urgency_prefix="RegimeUrgency", output_prefix="RegimeOpportunityUrgency")
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    factor_cols = [
        "PredictiveUrgency_BUYScore",
        "PredictiveUrgency_SELLScore",
        "OpportunityUrgency_BUYOpportunityScore",
        "OpportunityUrgency_SELLOpportunityScore",
        "OpportunityUrgency_BUYScore",
        "OpportunityUrgency_SELLScore",
        "OpportunityUrgencyBoost_BUYScore",
        "OpportunityUrgencyBoost_SELLScore",
        "OpportunityUrgencyConflict_BUYScore",
        "OpportunityUrgencyConflict_SELLScore",
        "OpportunityUrgencyAssist_BUYScore",
        "OpportunityUrgencyAssist_SELLScore",
        "DecisionContext_LiquidityThinScore",
        "DecisionContext_ActivityScore",
        "DecisionContext_BUYAgreementScore",
        "DecisionContext_SELLAgreementScore",
        "DecisionContext_BUYTrendRiskScore",
        "DecisionContext_SELLTrendRiskScore",
        "DecisionContext_BUYScore",
        "DecisionContext_SELLScore",
        "ContextOpportunityUrgency_BUYScore",
        "ContextOpportunityUrgency_SELLScore",
        "ContextOpportunityUrgencyAssist_BUYScore",
        "ContextOpportunityUrgencyAssist_SELLScore",
        "RegimeUrgency_BUYScore",
        "RegimeUrgency_SELLScore",
        "RegimeOpportunityUrgency_BUYScore",
        "RegimeOpportunityUrgency_SELLScore",
        "MarketRegime",
    ]
    threshold_cols = [
        "PredictiveUrgency_BUYQ80",
        "PredictiveUrgency_SELLQ80",
        "OpportunityUrgency_BUYQ80",
        "OpportunityUrgency_SELLQ80",
        "OpportunityUrgencyBoost_BUYQ80",
        "OpportunityUrgencyBoost_SELLQ80",
        "OpportunityUrgencyConflict_BUYQ80",
        "OpportunityUrgencyConflict_SELLQ80",
        "OpportunityUrgencyAssist_BUYQ80",
        "OpportunityUrgencyAssist_SELLQ80",
        "ContextOpportunityUrgency_BUYQ80",
        "ContextOpportunityUrgency_SELLQ80",
        "ContextOpportunityUrgencyAssist_BUYQ80",
        "ContextOpportunityUrgencyAssist_SELLQ80",
        "RegimeUrgency_BUYQ80",
        "RegimeUrgency_SELLQ80",
        "RegimeOpportunityUrgency_BUYQ80",
        "RegimeOpportunityUrgency_SELLQ80",
    ]
    numeric_factor_cols = [col for col in factor_cols if col != "MarketRegime"]
    factor_sanity_table(frames, numeric_factor_cols, threshold_cols).to_csv(paths["tables"] / "factor_sanity.csv", index=False)
    export_factor_data(frames, OUT_DIR, factor_cols + threshold_cols, prefix="m9_improvement")

    full_results = build_results(frames)
    validation_results = build_results(validation_frames)

    full_overall, full_per_asset, full_trigger = save_experiment_collection(full_results, OUT_DIR)
    validation_overall, validation_per_asset, validation_trigger = save_experiment_collection(validation_results, OUT_DIR)
    full_overall.to_csv(paths["tables"] / "full_overall_comparison.csv", index=False)
    full_per_asset.to_csv(paths["tables"] / "full_per_asset_comparison.csv", index=False)
    full_trigger.to_csv(paths["tables"] / "full_trigger_fallback.csv", index=False)
    validation_overall.to_csv(paths["tables"] / "validation_overall_comparison.csv", index=False)
    validation_per_asset.to_csv(paths["tables"] / "validation_per_asset_comparison.csv", index=False)
    validation_trigger.to_csv(paths["tables"] / "validation_trigger_fallback.csv", index=False)

    save_comparison_plot(full_overall, OUT_DIR, "full_method_comparison", "M9 Improvement Full-Sample Comparison")
    save_comparison_plot(validation_overall, OUT_DIR, "validation_method_comparison", "M9 Improvement Validation Comparison")

    full_upper = run_upper_line_experiment(frames)
    validation_upper = run_upper_line_experiment(validation_frames)
    for name, result in full_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"full_{safe_name(name)}",
            save_dashboard=True,
            upper_result=full_upper,
            scope_label="Full sample",
        )
    for name, result in validation_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"validation_{safe_name(name)}",
            save_dashboard=True,
            upper_result=validation_upper,
            scope_label="Validation split",
        )

    write_report(
        OUT_DIR,
        validation_overall,
        full_overall,
        validation_per_asset,
        predictive_component_table,
        regime_component_table,
    )
    print("M9 improvement research complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
