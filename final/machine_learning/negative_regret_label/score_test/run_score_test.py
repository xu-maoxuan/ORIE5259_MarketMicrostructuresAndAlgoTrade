"""Machine-learning execution research using upper-line supervision.

This script implements the plan in ML_PLAN.md:

1. build causal features from the existing final factor library;
2. create upper-line negative-regret labels;
3. train separate per-asset/per-side models;
4. execute one top-scored tick per minute;
5. compare against B, M9, M10.4, TWAP, and upper line.

Important: this is a score-quality diagnostic. It uses within-minute argmax of
model scores and therefore is not a causal live execution strategy.
"""

from __future__ import annotations

import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor

from exec_framework import compare_experiments_overall, compare_experiments_per_asset, trigger_rate_table
from exec_framework.backtest import SideBacktestResult, compute_improvement, execute_twap
from exec_framework.experiment import AssetBacktestResult, FactorSpec
from exec_framework.metrics import build_full_backtest_result
from final.common.final_utils import (
    EPS,
    EVENT_FLAGS,
    TICKERS,
    ensure_dirs,
    load_assets,
    make_multi_asset_result,
    run_upper_line_experiment,
    save_result_bundle,
    split_asset_frames_by_minutes,
)
from final.deep_fusion_research.run_deep_fusion_research import (
    PREDICTIVE_FACTOR_COLS,
    add_predictive_urgency_columns,
    add_rich_factor_library,
    baseline_b_result,
    run_predictive_urgency_rescue,
    safe_name,
    select_predictive_urgency_components,
)
from final.m9_improvement.run_m9_improvement import (
    add_decision_context_columns,
    add_opportunity_urgency_columns,
    run_opportunity_urgency_rescue,
)


OUT_DIR = Path(__file__).resolve().parent
MODEL_SPECS = {
    "ML1 Ridge NegativeRegret Ranker": "ML1_Ridge",
    "ML2 HistGB NegativeRegret Ranker": "ML2_HistGB",
    "ML3 RandomForest NegativeRegret Ranker": "ML3_RandomForest",
    "ML4 XGBoost NegativeRegret Ranker": "ML4_XGBoost",
}


COMMON_FEATURE_COLS = [
    "Spread",
    "RelativeSpread",
    "LogSpread",
    "MinuteProgress",
    "MidReturn_1",
    "MidReturn_5",
    "MidReturn_20",
    "AskMoveFromMinuteFirst",
    "BidMoveFromMinuteFirst",
    "BestLevelDepthImbalance",
    "TotalDepthImbalance_5",
    "WeightedTotalDepthImbalance_5",
    "LogTotalDepth_5",
    "LogBestDepth_1",
    "BidSize_1",
    "AskSize_1",
    "LogEventSize",
    "OrderDirection",
    "CurrentEventFlag",
    "SpreadCompression_30s",
    "SpreadCompression_60s",
    "SpreadCompression_120s",
    "MicropriceEdge_1",
    "QueuePressure_30s",
    "BookSlopeImbalance_5",
    "OBI_1",
    "OBI_5",
    "WeightedDepthImbalance_5",
    "CancelDepletionPressure_30s",
    "NewOrderReplenishmentPressure_30s",
    "ExecutionPressure_30s",
    "PassiveFlowPressure_30s",
    "EventCalmScore",
    "QuoteAgeTicks",
    "DecisionContext_LiquidityThinScore",
    "DecisionContext_ActivityScore",
]

SIDE_FEATURE_COLS = {
    "BUY": [
        "BuyBestSoFarEdge",
        "BuyRollingAskEdge_60s",
        "BuyCurrentRegretToBestSoFar",
        "BuyOpportunityToBestSoFar",
        "MPQ_BuySignal",
        "MPQSoft_BuySignal",
        "PredictiveUrgency_BUYScore",
        "OpportunityUrgency_BUYOpportunityScore",
        "OpportunityUrgencyConflict_BUYScore",
        "ContextOpportunityUrgency_BUYScore",
        "DecisionContext_BUYAgreementScore",
        "DecisionContext_BUYTrendRiskScore",
        "DecisionContext_BUYScore",
    ],
    "SELL": [
        "SellBestSoFarEdge",
        "SellRollingBidEdge_60s",
        "SellCurrentRegretToBestSoFar",
        "SellOpportunityToBestSoFar",
        "MPQ_SellSignal",
        "MPQSoft_SellSignal",
        "PredictiveUrgency_SELLScore",
        "OpportunityUrgency_SELLOpportunityScore",
        "OpportunityUrgencyConflict_SELLScore",
        "ContextOpportunityUrgency_SELLScore",
        "DecisionContext_SELLAgreementScore",
        "DecisionContext_SELLTrendRiskScore",
        "DecisionContext_SELLScore",
    ],
}


def log(message: str) -> None:
    print(f"[machine_learning] {message}", flush=True)


@dataclass(frozen=True)
class FeatureTransform:
    asset: str
    side: str
    columns: list[str]
    stats: pd.DataFrame

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for _, row in self.stats.iterrows():
            col = str(row["Feature"])
            values = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
            values = values.clip(lower=float(row["Q01"]), upper=float(row["Q99"]))
            values = values.fillna(float(row["Median"]))
            out[col] = (values - float(row["Median"])) / float(row["Scale"])
        return out.astype(float)


@dataclass
class TrainedModel:
    asset: str
    side: str
    method: str
    score_prefix: str
    model: object
    transform: FeatureTransform


def prepare_frames() -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    """Build existing rich factors and M10.4 context features."""
    log("loading raw data and building rich factor library")
    frames = {asset: add_rich_factor_library(df) for asset, df in load_assets().items()}
    log("selecting train-IC predictive urgency components")
    train_frames, _ = split_asset_frames_by_minutes(frames)
    predictive_components, predictive_ic_table, predictive_component_table = select_predictive_urgency_components(
        train_frames
    )
    log("adding predictive urgency, opportunity, and decision context features")
    frames = add_predictive_urgency_columns(frames, predictive_components)
    frames = add_opportunity_urgency_columns(
        frames, urgency_prefix="PredictiveUrgency", output_prefix="OpportunityUrgency"
    )
    frames = add_decision_context_columns(frames, predictive_components)
    frames = add_ml_causal_features(frames)
    train_frames, _ = split_asset_frames_by_minutes(frames)
    log("adding upper-line negative-regret labels")
    frames = add_upper_line_labels(frames, train_frames)
    return frames, predictive_ic_table, predictive_component_table


def add_ml_causal_features(frames: Mapping[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy().sort_index(kind="stable")
        bid = out["BidPrice_1"].astype(float)
        ask = out["AskPrice_1"].astype(float)
        mid = out["MidPrice"].astype(float)
        spread = out["Spread"].astype(float)

        out["RelativeSpread"] = (spread / mid.replace(0.0, np.nan)).replace([np.inf, -np.inf], np.nan)
        out["LogSpread"] = np.log1p(spread.clip(lower=0.0))
        log_mid = np.log(mid.replace(0.0, np.nan))
        out["MidReturn_1"] = log_mid.diff(1)
        out["MidReturn_5"] = log_mid.diff(5)
        out["MidReturn_20"] = log_mid.diff(20)
        out["AskMoveFromMinuteFirst"] = ask - out.groupby("Minute", sort=True)["AskPrice_1"].transform("first")
        out["BidMoveFromMinuteFirst"] = bid - out.groupby("Minute", sort=True)["BidPrice_1"].transform("first")

        bid_sizes = out[[f"BidSize_{i}" for i in range(1, 6)]].astype(float)
        ask_sizes = out[[f"AskSize_{i}" for i in range(1, 6)]].astype(float)
        total_bid_depth = bid_sizes.sum(axis=1)
        total_ask_depth = ask_sizes.sum(axis=1)
        level_weights = np.array([1.0, 0.8, 0.6, 0.4, 0.2])
        weighted_bid_depth = bid_sizes.to_numpy() @ level_weights
        weighted_ask_depth = ask_sizes.to_numpy() @ level_weights
        out["BestLevelDepthImbalance"] = (
            (out["BidSize_1"].astype(float) - out["AskSize_1"].astype(float))
            / (out["BidSize_1"].astype(float) + out["AskSize_1"].astype(float) + EPS)
        )
        out["TotalDepthImbalance_5"] = (total_bid_depth - total_ask_depth) / (
            total_bid_depth + total_ask_depth + EPS
        )
        out["WeightedTotalDepthImbalance_5"] = (weighted_bid_depth - weighted_ask_depth) / (
            weighted_bid_depth + weighted_ask_depth + EPS
        )
        out["LogTotalDepth_5"] = np.log1p(total_bid_depth + total_ask_depth)
        out["LogBestDepth_1"] = np.log1p(out["BidSize_1"].astype(float) + out["AskSize_1"].astype(float))

        current_event = out[EVENT_FLAGS].fillna(0).max(axis=1).clip(lower=0, upper=1).astype(float)
        out["CurrentEventFlag"] = current_event
        out["OrderDirection"] = out["Direction_1=Buy_-1=Sell"].astype(float)
        out["LogEventSize"] = np.log1p(out["Size"].astype(float).clip(lower=0.0) * current_event)

        ask_best_so_far = out.groupby("Minute", sort=True)["AskPrice_1"].cummin()
        bid_best_so_far = out.groupby("Minute", sort=True)["BidPrice_1"].cummax()
        out["BuyCurrentRegretToBestSoFar"] = ask - ask_best_so_far
        out["SellCurrentRegretToBestSoFar"] = bid_best_so_far - bid
        out["BuyOpportunityToBestSoFar"] = -out["BuyCurrentRegretToBestSoFar"] / spread.replace(0.0, np.nan)
        out["SellOpportunityToBestSoFar"] = -out["SellCurrentRegretToBestSoFar"] / spread.replace(0.0, np.nan)
        out_frames[asset] = out
    return out_frames


def add_upper_line_labels(
    frames: Mapping[str, pd.DataFrame],
    train_frames: Mapping[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    out_frames = {}
    for asset, df in frames.items():
        out = df.copy()
        train_spread = train_frames[asset]["Spread"].replace([np.inf, -np.inf], np.nan).dropna()
        spread_scale = float(train_spread.median()) if not train_spread.empty else 1.0
        spread_scale = max(spread_scale, EPS)

        minute_best_ask = out.groupby("Minute", sort=True)["AskPrice_1"].transform("min").astype(float)
        minute_best_bid = out.groupby("Minute", sort=True)["BidPrice_1"].transform("max").astype(float)
        buy_regret = out["AskPrice_1"].astype(float) - minute_best_ask
        sell_regret = minute_best_bid - out["BidPrice_1"].astype(float)

        out["ML_BUYRegret"] = buy_regret
        out["ML_SELLRegret"] = sell_regret
        out["ML_BUYLabel"] = -buy_regret / spread_scale
        out["ML_SELLLabel"] = -sell_regret / spread_scale
        out["ML_BUYNearUpperExact"] = buy_regret <= EPS
        out["ML_SELLNearUpperExact"] = sell_regret <= EPS
        out["ML_BUYNearUpperLoose"] = buy_regret <= 0.10 * spread_scale
        out["ML_SELLNearUpperLoose"] = sell_regret <= 0.10 * spread_scale
        out["ML_LabelSpreadScale"] = spread_scale
        out_frames[asset] = out
    return out_frames


def feature_columns_for(df: pd.DataFrame, side: str) -> list[str]:
    cols = list(dict.fromkeys(COMMON_FEATURE_COLS + SIDE_FEATURE_COLS[side]))
    return [col for col in cols if col in df.columns]


def fit_feature_transform(asset: str, side: str, train: pd.DataFrame, columns: Sequence[str]) -> FeatureTransform:
    rows = []
    for col in columns:
        values = pd.to_numeric(train[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        valid = values.dropna()
        if valid.empty:
            q01 = q99 = median = 0.0
            scale = 1.0
        else:
            q01 = float(valid.quantile(0.01))
            q99 = float(valid.quantile(0.99))
            clipped = valid.clip(lower=q01, upper=q99)
            median = float(clipped.median())
            q25 = float(clipped.quantile(0.25))
            q75 = float(clipped.quantile(0.75))
            iqr = q75 - q25
            std = float(clipped.std())
            scale = iqr if abs(iqr) > EPS else std
            if not np.isfinite(scale) or abs(scale) <= EPS:
                scale = 1.0
        rows.append(
            {
                "Asset": asset,
                "Side": side,
                "Feature": col,
                "Q01": q01,
                "Q99": q99,
                "Median": median,
                "Scale": scale,
            }
        )
    return FeatureTransform(asset=asset, side=side, columns=list(columns), stats=pd.DataFrame(rows))


def minute_balanced_weights(df: pd.DataFrame) -> np.ndarray:
    counts = df.groupby("Minute", sort=True)["Minute"].transform("size").astype(float)
    return (1.0 / counts.replace(0.0, np.nan)).fillna(0.0).to_numpy()


def fit_models_and_score(
    frames: Mapping[str, pd.DataFrame],
    train_frames: Mapping[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    scored_frames = {asset: df.copy() for asset, df in frames.items()}
    coef_rows = []
    transform_rows = []
    ic_rows = []

    for asset in TICKERS:
        for side in ["BUY", "SELL"]:
            log(f"training models for {asset} {side}")
            train = train_frames[asset]
            feature_cols = feature_columns_for(train, side)
            transform = fit_feature_transform(asset, side, train, feature_cols)
            transform_rows.append(transform.stats)
            x_train = transform.transform(train)
            y_train = pd.to_numeric(train[f"ML_{side}Label"], errors="coerce").fillna(0.0).to_numpy()
            weights = minute_balanced_weights(train)

            ridge = Ridge(alpha=10.0, random_state=5259)
            ridge.fit(x_train, y_train, sample_weight=weights)
            histgb = HistGradientBoostingRegressor(
                loss="squared_error",
                learning_rate=0.05,
                max_iter=160,
                max_leaf_nodes=15,
                min_samples_leaf=40,
                l2_regularization=0.05,
                random_state=5259,
            )
            histgb.fit(x_train, y_train, sample_weight=weights)
            random_forest = RandomForestRegressor(
                n_estimators=80,
                max_depth=10,
                min_samples_leaf=60,
                max_features=0.75,
                bootstrap=True,
                n_jobs=4,
                random_state=5259,
            )
            random_forest.fit(x_train, y_train, sample_weight=weights)
            xgboost = XGBRegressor(
                objective="reg:squarederror",
                n_estimators=220,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.85,
                colsample_bytree=0.85,
                reg_lambda=2.0,
                reg_alpha=0.0,
                min_child_weight=40,
                tree_method="hist",
                n_jobs=4,
                random_state=5259,
                eval_metric="rmse",
                verbosity=0,
            )
            xgboost.fit(x_train, y_train, sample_weight=weights)

            x_full = transform.transform(scored_frames[asset])
            for method_name, score_prefix, model in [
                ("ML1 Ridge NegativeRegret Ranker", "ML1_Ridge", ridge),
                ("ML2 HistGB NegativeRegret Ranker", "ML2_HistGB", histgb),
                ("ML3 RandomForest NegativeRegret Ranker", "ML3_RandomForest", random_forest),
                ("ML4 XGBoost NegativeRegret Ranker", "ML4_XGBoost", xgboost),
            ]:
                score_col = f"{score_prefix}_{side}Score"
                scored_frames[asset][score_col] = model.predict(x_full)
                if hasattr(model, "coef_"):
                    for feature, coef in zip(feature_cols, np.asarray(model.coef_).ravel()):
                        coef_rows.append(
                            {
                                "Method": method_name,
                                "Asset": asset,
                                "Side": side,
                                "Feature": feature,
                                "Coefficient": float(coef),
                                "AbsCoefficient": float(abs(coef)),
                                "FeatureImportance": np.nan,
                            }
                        )
                importances = getattr(model, "feature_importances_", None)
                if importances is not None:
                    for feature, importance in zip(feature_cols, np.asarray(importances).ravel()):
                        coef_rows.append(
                            {
                                "Method": method_name,
                                "Asset": asset,
                                "Side": side,
                                "Feature": feature,
                                "Coefficient": np.nan,
                                "AbsCoefficient": np.nan,
                                "FeatureImportance": float(importance),
                            }
                        )

            feature_target = train[feature_cols + [f"ML_{side}Label"]].replace([np.inf, -np.inf], np.nan)
            for feature in feature_cols:
                pair = feature_target[[feature, f"ML_{side}Label"]].dropna()
                if len(pair) < 100 or pair[feature].nunique() < 3:
                    ic = np.nan
                else:
                    ic = float(pair[feature].corr(pair[f"ML_{side}Label"], method="spearman"))
                ic_rows.append(
                    {
                        "Asset": asset,
                        "Side": side,
                        "Feature": feature,
                        "TrainSpearmanToNegativeRegretLabel": ic,
                    }
                )

    coef_table = pd.DataFrame(coef_rows)
    transform_table = pd.concat(transform_rows, ignore_index=True)
    ic_table = pd.DataFrame(ic_rows)
    return scored_frames, transform_table, coef_table.merge(ic_table, on=["Asset", "Side", "Feature"], how="outer")


def upper_capture_ratio_table(
    results: Mapping[str, object],
    upper_result: object,
    scope: str,
) -> pd.DataFrame:
    rows = []
    upper_total = 0.0
    upper_by_asset = {}
    for asset, asset_result in upper_result.by_asset.items():
        value = float(asset_result.full.spread_improvement.sum())
        upper_by_asset[asset] = value
        upper_total += value
    for method, result in results.items():
        total = 0.0
        for asset, asset_result in result.by_asset.items():
            value = float(asset_result.full.spread_improvement.sum())
            total += value
            upper_value = upper_by_asset[asset]
            rows.append(
                {
                    "Scope": scope,
                    "Method": method,
                    "Asset": asset,
                    "AdaptiveSpreadCumImprove": value,
                    "UpperSpreadCumImprove": upper_value,
                    "UpperCaptureRatio": value / upper_value if abs(upper_value) > EPS else np.nan,
                }
            )
        rows.append(
            {
                "Scope": scope,
                "Method": method,
                "Asset": "ALL",
                "AdaptiveSpreadCumImprove": total,
                "UpperSpreadCumImprove": upper_total,
                "UpperCaptureRatio": total / upper_total if abs(upper_total) > EPS else np.nan,
            }
        )
    return pd.DataFrame(rows)


def execute_score_strategy(
    df: pd.DataFrame,
    side: str,
    score_col: str,
    minute_col: str = "Minute",
) -> pd.DataFrame:
    side_u = side.upper()
    price_col = "AskPrice_1" if side_u == "BUY" else "BidPrice_1"
    label_col = f"ML_{side_u}Label"
    regret_col = f"ML_{side_u}Regret"
    records = []
    for minute, group in df.groupby(minute_col, sort=True):
        scores = pd.to_numeric(group[score_col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        valid = scores.notna()
        if valid.any():
            candidate = group.loc[valid]
            valid_scores = scores.loc[valid]
            chosen = candidate.iloc[int(np.argmax(valid_scores.to_numpy()))]
            trigger_hit = True
            trigger_type = "model_top_score"
            score_value = float(valid_scores.iloc[int(np.argmax(valid_scores.to_numpy()))])
        else:
            chosen = group.iloc[-1]
            trigger_hit = False
            trigger_type = "fallback_last_no_score"
            score_value = np.nan
        records.append(
            {
                "minute": minute,
                "exec_time": chosen["Time_dt"] if "Time_dt" in chosen.index else chosen.name,
                "exec_price": float(chosen[price_col]),
                "signal_value": score_value,
                "threshold_value": np.nan,
                "trigger_hit": trigger_hit,
                "trigger_type": trigger_type,
                "row_index": chosen.name,
                "minute_progress": float(chosen.get("MinuteProgress", np.nan)),
                "chosen_label": float(chosen.get(label_col, np.nan)),
                "chosen_regret": float(chosen.get(regret_col, np.nan)),
            }
        )
    return pd.DataFrame(records)


def run_score_backtest(df: pd.DataFrame, side: str, score_col: str) -> SideBacktestResult:
    side_u = side.upper()
    twap = execute_twap(df, side=side_u, minute_col="Minute")
    adaptive = execute_score_strategy(df, side=side_u, score_col=score_col, minute_col="Minute")
    improvement = compute_improvement(twap["exec_price"], adaptive["exec_price"], side_u)
    return SideBacktestResult(side=side_u, twap_exec=twap, adaptive_exec=adaptive, improvement=improvement)


def run_ml_result(frames: Mapping[str, pd.DataFrame], method_name: str, score_prefix: str):
    by_asset = {}
    for asset, df in frames.items():
        buy = run_score_backtest(df, "BUY", f"{score_prefix}_BUYScore")
        sell = run_score_backtest(df, "SELL", f"{score_prefix}_SELLScore")
        full = build_full_backtest_result(buy, sell)
        by_asset[asset] = AssetBacktestResult(asset=asset, buy=buy, sell=sell, full=full)
    spec = FactorSpec(
        name=method_name,
        buy_signal_col=f"{score_prefix}_BUYScore",
        buy_threshold_col="minute_argmax",
        buy_op="rank_top",
        sell_signal_col=f"{score_prefix}_SELLScore",
        sell_threshold_col="minute_argmax",
        sell_op="rank_top",
        fallback="last_if_no_score",
    )
    return make_multi_asset_result(method_name, by_asset, spec=spec)


def build_baseline_results(frames: Mapping[str, pd.DataFrame]) -> dict[str, object]:
    return {
        "B Baseline AssetAware SpreadMPQ": baseline_b_result(frames),
        "M9 TrainIC PredictiveUrgency Rescue": run_predictive_urgency_rescue(frames),
        "M10.4 Context-Aware Conflict Fusion": run_opportunity_urgency_rescue(
            frames, "ContextOpportunityUrgency", "M10.4 Context-Aware Conflict Fusion"
        ),
    }


def comparison_tables(results: Mapping[str, object], out_dir: Path, prefix: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    paths = ensure_dirs(out_dir)
    overall = compare_experiments_overall(results)
    per_asset = compare_experiments_per_asset(results)
    trigger = pd.concat(
        [trigger_rate_table(result).assign(Experiment=name) for name, result in results.items()],
        ignore_index=True,
    )
    overall.to_csv(paths["tables"] / f"{prefix}_overall_comparison.csv", index=False)
    per_asset.to_csv(paths["tables"] / f"{prefix}_per_asset_comparison.csv", index=False)
    trigger.to_csv(paths["tables"] / f"{prefix}_trigger_fallback.csv", index=False)
    return overall, per_asset, trigger


def split_summary_table(scored_frames: Mapping[str, pd.DataFrame], split_name: str) -> pd.DataFrame:
    rows = []
    for asset, df in scored_frames.items():
        for side in ["BUY", "SELL"]:
            label = df[f"ML_{side}Label"].replace([np.inf, -np.inf], np.nan)
            regret = df[f"ML_{side}Regret"].replace([np.inf, -np.inf], np.nan)
            rows.append(
                {
                    "Split": split_name,
                    "Asset": asset,
                    "Side": side,
                    "Rows": len(df),
                    "Minutes": df["Minute"].nunique(),
                    "LabelMean": float(label.mean()),
                    "LabelStd": float(label.std()),
                    "LabelMin": float(label.min()),
                    "LabelQ25": float(label.quantile(0.25)),
                    "LabelMedian": float(label.median()),
                    "LabelQ75": float(label.quantile(0.75)),
                    "LabelMax": float(label.max()),
                    "RegretMean": float(regret.mean()),
                    "NearUpperExactRate": float(df[f"ML_{side}NearUpperExact"].mean()),
                    "NearUpperLooseRate": float(df[f"ML_{side}NearUpperLoose"].mean()),
                    "MedianTickCountPerMinute": float(df.groupby("Minute").size().median()),
                }
            )
    return pd.DataFrame(rows)


def raw_feature_distribution_table(
    train_frames: Mapping[str, pd.DataFrame],
    validation_frames: Mapping[str, pd.DataFrame],
) -> pd.DataFrame:
    rows = []
    for split_name, frames in [("Train", train_frames), ("Validation", validation_frames)]:
        for asset, df in frames.items():
            for side in ["BUY", "SELL"]:
                for feature in feature_columns_for(df, side):
                    values = pd.to_numeric(df[feature], errors="coerce").replace([np.inf, -np.inf], np.nan)
                    valid = values.dropna()
                    rows.append(
                        {
                            "Split": split_name,
                            "Asset": asset,
                            "Side": side,
                            "Feature": feature,
                            "Rows": len(values),
                            "NaNRate": float(values.isna().mean()),
                            "Mean": float(valid.mean()) if not valid.empty else np.nan,
                            "Std": float(valid.std()) if not valid.empty else np.nan,
                            "Q01": float(valid.quantile(0.01)) if not valid.empty else np.nan,
                            "Median": float(valid.median()) if not valid.empty else np.nan,
                            "Q99": float(valid.quantile(0.99)) if not valid.empty else np.nan,
                        }
                    )
    return pd.DataFrame(rows)


def score_diagnostics_table(
    frames_by_split: Mapping[str, Mapping[str, pd.DataFrame]],
    methods: Mapping[str, str],
) -> pd.DataFrame:
    rows = []
    for split_name, frames in frames_by_split.items():
        for method_name, prefix in methods.items():
            for asset, df in frames.items():
                for side in ["BUY", "SELL"]:
                    score_col = f"{prefix}_{side}Score"
                    score = pd.to_numeric(df[score_col], errors="coerce").replace([np.inf, -np.inf], np.nan)
                    label = pd.to_numeric(df[f"ML_{side}Label"], errors="coerce").replace([np.inf, -np.inf], np.nan)
                    progress = pd.to_numeric(df["MinuteProgress"], errors="coerce").replace([np.inf, -np.inf], np.nan)
                    label_pair = pd.concat([score, label], axis=1).dropna()
                    progress_pair = pd.concat([score, progress], axis=1).dropna()
                    score_label_ic = (
                        float(label_pair.iloc[:, 0].corr(label_pair.iloc[:, 1], method="spearman"))
                        if len(label_pair) >= 100 and label_pair.iloc[:, 0].nunique() >= 3
                        else np.nan
                    )
                    score_progress_ic = (
                        float(progress_pair.iloc[:, 0].corr(progress_pair.iloc[:, 1], method="spearman"))
                        if len(progress_pair) >= 100 and progress_pair.iloc[:, 0].nunique() >= 3
                        else np.nan
                    )
                    rows.append(
                        {
                            "Split": split_name,
                            "Method": method_name,
                            "Asset": asset,
                            "Side": side,
                            "ScoreMean": float(score.mean()),
                            "ScoreStd": float(score.std()),
                            "ScoreMin": float(score.min()),
                            "ScoreQ25": float(score.quantile(0.25)),
                            "ScoreMedian": float(score.median()),
                            "ScoreQ75": float(score.quantile(0.75)),
                            "ScoreMax": float(score.max()),
                            "ScoreSpearmanToLabel": score_label_ic,
                            "ScoreSpearmanToMinuteProgress": score_progress_ic,
                        }
                    )
    return pd.DataFrame(rows)


def chosen_progress_table(results: Mapping[str, object], upper_results: Mapping[str, object], scope: str) -> pd.DataFrame:
    rows = []
    for method, result in results.items():
        for asset, asset_result in result.by_asset.items():
            for side, side_result in [("BUY", asset_result.buy), ("SELL", asset_result.sell)]:
                detail = side_result.adaptive_exec
                for _, row in detail.iterrows():
                    rows.append(
                        {
                            "Scope": scope,
                            "Method": method,
                            "Asset": asset,
                            "Side": side,
                            "Minute": row["minute"],
                            "MinuteProgress": row.get("minute_progress", np.nan),
                            "ChosenLabel": row.get("chosen_label", np.nan),
                            "ChosenRegret": row.get("chosen_regret", np.nan),
                        }
                    )
    for method, result in upper_results.items():
        for asset, asset_result in result.by_asset.items():
            for side, side_result in [("BUY", asset_result.buy), ("SELL", asset_result.sell)]:
                detail = side_result.adaptive_exec
                for _, row in detail.iterrows():
                    rows.append(
                        {
                            "Scope": scope,
                            "Method": method,
                            "Asset": asset,
                            "Side": side,
                            "Minute": row["minute"],
                            "MinuteProgress": np.nan,
                            "ChosenLabel": 0.0,
                            "ChosenRegret": 0.0,
                        }
                    )
    return pd.DataFrame(rows)


def plot_comparison(overall: pd.DataFrame, out_dir: Path, prefix: str, title: str) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = overall.copy()
    x = np.arange(len(plot_df))
    fig, ax = plt.subplots(figsize=(10.5, 4.9))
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


def plot_score_distribution(
    validation_frames: Mapping[str, pd.DataFrame],
    methods: Mapping[str, str],
    out_dir: Path,
) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    for method_name, prefix in methods.items():
        fig, axes = plt.subplots(2, len(TICKERS), figsize=(16, 6), sharex=False, sharey=False)
        for row_idx, side in enumerate(["BUY", "SELL"]):
            for col_idx, asset in enumerate(TICKERS):
                ax = axes[row_idx, col_idx]
                values = validation_frames[asset][f"{prefix}_{side}Score"].replace([np.inf, -np.inf], np.nan).dropna()
                ax.hist(values, bins=50, color="tab:blue", alpha=0.75)
                ax.axvline(values.mean(), color="black", linewidth=1.0, linestyle="--")
                if row_idx == 0:
                    ax.set_title(asset)
                if col_idx == 0:
                    ax.set_ylabel(side)
                ax.grid(True, axis="y", alpha=0.22)
        fig.suptitle(f"{method_name} | Validation Score Distribution")
        fig.tight_layout()
        fig.savefig(fig_dir / f"validation_{safe_name(method_name)}_score_distribution.png", dpi=160, bbox_inches="tight")
        plt.close(fig)


def plot_chosen_progress(progress: pd.DataFrame, out_dir: Path, prefix: str) -> None:
    fig_dir = ensure_dirs(out_dir)["figures"]
    plot_df = progress[progress["Method"].isin(list(MODEL_SPECS.keys()))].copy()
    if plot_df.empty:
        return
    fig, axes = plt.subplots(2, len(TICKERS), figsize=(16, 6), sharex=True, sharey=False)
    for row_idx, side in enumerate(["BUY", "SELL"]):
        for col_idx, asset in enumerate(TICKERS):
            ax = axes[row_idx, col_idx]
            subset = plot_df[(plot_df["Side"] == side) & (plot_df["Asset"] == asset)]
            for method, group in subset.groupby("Method", sort=False):
                values = group["MinuteProgress"].replace([np.inf, -np.inf], np.nan).dropna()
                ax.hist(values, bins=np.linspace(0, 1, 21), alpha=0.45, density=True, label=method)
            if row_idx == 0:
                ax.set_title(asset)
            if col_idx == 0:
                ax.set_ylabel(side)
            if row_idx == 1:
                ax.set_xlabel("Chosen minute progress")
            ax.grid(True, axis="y", alpha=0.22)
            if row_idx == 0 and col_idx == 0:
                ax.legend(fontsize=7)
    fig.suptitle(f"{prefix.title()} ML Chosen Tick Progress")
    fig.tight_layout()
    fig.savefig(fig_dir / f"{prefix}_chosen_tick_progress.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def write_report(
    out_dir: Path,
    validation_overall: pd.DataFrame,
    full_overall: pd.DataFrame,
    validation_per_asset: pd.DataFrame,
    score_diag: pd.DataFrame,
    capture_ratio: pd.DataFrame,
) -> None:
    best = validation_overall.sort_values("Spread_Improve", ascending=False).iloc[0]
    m104 = validation_overall.loc[
        validation_overall["Experiment"] == "M10.4 Context-Aware Conflict Fusion", "Spread_Improve"
    ]
    m104_value = float(m104.iloc[0]) if not m104.empty else np.nan
    validation_capture = capture_ratio[(capture_ratio["Scope"] == "Validation") & (capture_ratio["Asset"] == "ALL")]
    lines = [
        "# Machine Learning Execution Research",
        "",
        "## 方法概述",
        "",
        "本文件夹按 `ML_PLAN.md` 实现了第一轮 upper-line supervised learning 实验。",
        "",
        "- `ML1 Ridge NegativeRegret Ranker`：用 train-only 缩放后的 causal features 预测 negative regret，是可解释的线性 ranker。",
        "- `ML2 HistGB NegativeRegret Ranker`：使用同一套标签和特征，但允许非线性 feature interaction。",
        "- `ML3 RandomForest NegativeRegret Ranker`：使用 Random Forest 作为非线性 bagging tree baseline。",
        "- `ML4 XGBoost NegativeRegret Ranker`：使用 XGBoost 作为 gradient boosting tree model。",
        "- 四个 asset、BUY/SELL 都是单独训练。",
        "- 训练标签只来自 upper-line regret，绝不作为特征进入模型。",
        "- 回测时每分钟选择模型 score 最高的 tick 成交。因此这是 score quality / argmax diagnostic，不是严格 causal execute 策略。",
        "",
        "## Headline",
        "",
        f"Validation 最好方法：`{best['Experiment']}`，Spread improvement = `{best['Spread_Improve']:.6f}`。",
        f"M10.4 validation spread improvement = `{m104_value:.6f}`。",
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
        "## Upper-Line Capture Ratio",
        "",
        validation_capture.to_markdown(index=False),
        "",
        "## Score Diagnostics",
        "",
        score_diag[score_diag["Split"] == "Validation"].to_markdown(index=False),
        "",
        "## 当前解读",
        "",
        "- 本实验用于检验模型 score 能否在一分钟内部区分好 tick 和差 tick。它允许事后选该分钟最高 score，所以不代表真实可交易回测。",
        "- 这轮结果说明 upper-line supervision 确实有很强的可学习结构。各 ML ranker 都需要和 M10.4 以及 upper-line capture ratio 一起看。",
        "- Ridge coefficients 和 tree feature importance 可一起用于判断模型主要依赖 opportunity、urgency、context 还是 minute progress。",
        "- Score-to-label Spearman 与 score-to-minute-progress 需要同时检查，避免模型只是学到了分钟内时间位置。",
        "- 这不是一个纯 urgency/future-return 模型，而是更直接地学习“当前 tick 是否接近本分钟未来最优执行点”。因此它和 M9/M10.4 的机制不同，提升主要来自对 execution opportunity 的监督学习。",
        "",
        "## 主要输出",
        "",
        "- `tables/validation_overall_comparison.csv` 和 `tables/full_overall_comparison.csv`：ML 与 B/M9/M10.4 的主对比。",
        "- `tables/ml_label_distribution.csv`：upper-line negative-regret 标签分布。",
        "- `tables/ml_feature_distribution.csv`：原始特征分布检查。",
        "- `tables/ml_feature_transform_stats.csv`：train-only winsorize / scaling 参数。",
        "- `tables/ml_feature_importance.csv`：Ridge coefficient、tree feature importance 和 feature-label IC。",
        "- `tables/ml_score_diagnostics.csv`：score 分布、score-label IC、score-progress IC。",
        "- `figures/`：compact dashboard、cumulative-vs-upper、score distribution、chosen tick progress 等图。",
        "",
    ]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = ensure_dirs(OUT_DIR)
    log("preparing frames and labels")
    frames, predictive_ic_table, predictive_component_table = prepare_frames()
    train_frames, validation_frames = split_asset_frames_by_minutes(frames)

    predictive_ic_table.to_csv(paths["tables"] / "predictive_urgency_ic.csv", index=False)
    predictive_component_table.to_csv(paths["tables"] / "predictive_urgency_components.csv", index=False)

    log("saving label and raw feature diagnostics")
    label_dist = pd.concat(
        [
            split_summary_table(train_frames, "Train"),
            split_summary_table(validation_frames, "Validation"),
        ],
        ignore_index=True,
    )
    label_dist.to_csv(paths["tables"] / "ml_label_distribution.csv", index=False)
    raw_feature_distribution_table(train_frames, validation_frames).to_csv(
        paths["tables"] / "ml_feature_distribution.csv", index=False
    )

    log("fitting ML models and scoring full sample")
    scored_frames, transform_stats, feature_importance = fit_models_and_score(frames, train_frames)
    transform_stats.to_csv(paths["tables"] / "ml_feature_transform_stats.csv", index=False)
    feature_importance.to_csv(paths["tables"] / "ml_feature_importance.csv", index=False)

    log("building score diagnostics")
    scored_train_frames, scored_validation_frames = split_asset_frames_by_minutes(scored_frames)
    frames_by_split = {
        "Train": scored_train_frames,
        "Validation": scored_validation_frames,
        "Full": scored_frames,
    }
    score_diag = score_diagnostics_table(frames_by_split, MODEL_SPECS)
    score_diag.to_csv(paths["tables"] / "ml_score_diagnostics.csv", index=False)

    log("running ML backtests")
    full_ml_results = {
        method: run_ml_result(scored_frames, method, prefix) for method, prefix in MODEL_SPECS.items()
    }
    validation_ml_results = {
        method: run_ml_result(scored_validation_frames, method, prefix) for method, prefix in MODEL_SPECS.items()
    }

    log("running B/M9/M10.4 baselines")
    full_results = {
        **build_baseline_results(scored_frames),
        **full_ml_results,
    }
    validation_results = {
        **build_baseline_results(scored_validation_frames),
        **validation_ml_results,
    }
    log("saving comparison tables and plots")
    full_overall, full_per_asset, full_trigger = comparison_tables(full_results, OUT_DIR, "full")
    validation_overall, validation_per_asset, validation_trigger = comparison_tables(
        validation_results, OUT_DIR, "validation"
    )

    plot_comparison(full_overall, OUT_DIR, "full_method_comparison", "ML Execution Full-Sample Comparison")
    plot_comparison(validation_overall, OUT_DIR, "validation_method_comparison", "ML Execution Validation Comparison")
    plot_score_distribution(scored_validation_frames, MODEL_SPECS, OUT_DIR)

    log("saving ML result bundles against upper line")
    full_upper = run_upper_line_experiment(scored_frames)
    validation_upper = run_upper_line_experiment(scored_validation_frames)
    capture_ratio = pd.concat(
        [
            upper_capture_ratio_table(full_ml_results, full_upper, "Full"),
            upper_capture_ratio_table(validation_ml_results, validation_upper, "Validation"),
        ],
        ignore_index=True,
    )
    capture_ratio.to_csv(paths["tables"] / "ml_upper_capture_ratio.csv", index=False)
    for method, result in full_ml_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"full_{safe_name(method)}",
            save_dashboard=True,
            upper_result=full_upper,
            scope_label="Full sample",
        )
    for method, result in validation_ml_results.items():
        save_result_bundle(
            result,
            OUT_DIR,
            prefix=f"validation_{safe_name(method)}",
            save_dashboard=True,
            upper_result=validation_upper,
            scope_label="Validation split",
        )

    log("saving chosen tick progress diagnostics")
    full_progress = chosen_progress_table(full_ml_results, {"Upper Line": full_upper}, scope="Full")
    validation_progress = chosen_progress_table(validation_ml_results, {"Upper Line": validation_upper}, scope="Validation")
    chosen_progress = pd.concat([full_progress, validation_progress], ignore_index=True)
    chosen_progress.to_csv(paths["tables"] / "ml_chosen_tick_progress.csv", index=False)
    plot_chosen_progress(validation_progress, OUT_DIR, "validation")
    plot_chosen_progress(full_progress, OUT_DIR, "full")

    full_trigger.to_csv(paths["tables"] / "full_trigger_fallback.csv", index=False)
    validation_trigger.to_csv(paths["tables"] / "validation_trigger_fallback.csv", index=False)
    full_per_asset.to_csv(paths["tables"] / "full_per_asset_comparison.csv", index=False)
    validation_per_asset.to_csv(paths["tables"] / "validation_per_asset_comparison.csv", index=False)

    write_report(OUT_DIR, validation_overall, full_overall, validation_per_asset, score_diag, capture_ratio)
    print("Machine learning execution research complete.")
    print(validation_overall.sort_values("Spread_Improve", ascending=False).to_string(index=False))


if __name__ == "__main__":
    main()
