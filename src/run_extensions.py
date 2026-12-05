"""Run market and momentum forecast, leverage-cap, and cost experiments."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from src.garch_forecasts import forecast_ar1_log_variance, rolling_garch_forecasts
from src.out_of_sample import _current_inputs
from src.performance_metrics import performance_statistics, spanning_regression
from src.replication_final import ROOT
from src.strategy_comparison import cap_long_exposure, common_valid_mask, inverse_variance_weights
from src.statistical_inference import bootstrap_forecast_loss_difference, bootstrap_sharpe_difference
from src.transaction_costs import apply_transaction_costs


def _test_outcomes(frame, start, end):
    start_period, end_period = pd.Period(start, "M"), pd.Period(end, "M")
    return frame[frame.outcome_month.between(start_period, end_period)]


def _forecast_scores(frame, start="2016-01", end="2025-12"):
    rows = []
    test = _test_outcomes(frame, start, end)
    for factor, factor_frame in test.groupby("factor"):
        valid_months = {}
        for method, group in factor_frame.groupby("forecast_method"):
            valid = group[np.isfinite(group.forecast_variance_21d) & np.isfinite(group.target_variance_21d)
                          & (group.forecast_variance_21d > 0) & (group.target_variance_21d > 0)]
            valid_months[method] = set(valid.outcome_month)
        common_months = set.intersection(*valid_months.values()) if valid_months else set()
        all_months = sorted(set.union(*valid_months.values())) if valid_months else []
        for method, group in factor_frame.groupby("forecast_method"):
            available = group[group.outcome_month.isin(valid_months[method])]
            common = available[available.outcome_month.isin(common_months)]
            for sample_design, aligned in (("individual_available", available), ("common_all_forecasts", common)):
                if aligned.empty:
                    rows.append({"factor": factor, "forecast_method": method, "sample_design": sample_design,
                                 "n": 0, "common_n": len(common_months), "excluded_test_months": ";".join(map(str, sorted(set(all_months) - common_months))),
                                 "status": "no_valid_forecasts"})
                    continue
                ratio = aligned.target_variance_21d / aligned.forecast_variance_21d
                rows.append({"factor": factor, "forecast_method": method, "sample_design": sample_design,
                    "n": len(aligned), "common_n": len(common_months),
                    "excluded_test_months": ";".join(map(str, sorted(set(all_months) - common_months))),
                    "qlike": float((ratio - np.log(ratio) - 1).mean()),
                    "variance_forecast_mse": float(((aligned.forecast_variance_21d - aligned.target_variance_21d) ** 2).mean()),
                    "mean_forecast": float(aligned.forecast_variance_21d.mean()),
                    "mean_realized": float(aligned.target_variance_21d.mean()), "status": "scored"})
    return pd.DataFrame(rows)


def _common_forecast_rows(frame):
    pieces = []
    for _, factor_frame in frame.groupby("factor"):
        valid_month_sets = []
        for _, group in factor_frame.groupby("forecast_method"):
            valid = group[np.isfinite(group.forecast_variance_21d) & np.isfinite(group.target_variance_21d)
                          & (group.forecast_variance_21d > 0) & (group.target_variance_21d > 0)]
            valid_month_sets.append(set(valid.outcome_month))
        common_months = set.intersection(*valid_month_sets) if valid_month_sets else set()
        pieces.append(factor_frame[factor_frame.outcome_month.isin(common_months)])
    return pd.concat(pieces, ignore_index=True) if pieces else frame.iloc[0:0].copy()


def run_extensions(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "extensions")
    output_dir.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((ROOT / "config" / "extensions.yaml").read_text(encoding="utf-8"))
    inference_config = yaml.safe_load((ROOT / "config" / "out_of_sample.yaml").read_text(encoding="utf-8"))["inference"]
    monthly, daily, rv_monthly = _current_inputs()
    counts = daily.groupby(daily.index.to_period("M")).count()
    rv_counts = counts
    horizon = config["garch"]["forecast_horizon_sessions"]
    rv_21 = rv_monthly * horizon / rv_counts.replace(0, np.nan)
    rv_21 = rv_21.replace([np.inf, -np.inf], np.nan)

    decision_months = pd.period_range(config["garch"]["earliest_decision_month"], "2025-11", freq="M")
    all_forecasts, all_diagnostics = [], []
    forecast_methods = ("lagged_realized_variance", "AR1_log_realized_variance", "Gaussian_GARCH11")
    for factor in config["garch"]["factors"]:
        garch = rolling_garch_forecasts(daily[factor], decision_months,
            config["garch"]["rolling_window_daily_observations"], horizon,
            config["garch"]["fit_tolerance"], config["garch"]["residual_ljung_box_lag"],
            config["garch"]["residual_arch_lm_lag"])
        garch["factor"] = factor
        garch["forecast_method"] = "Gaussian_GARCH11"
        garch["decision_month"] = pd.PeriodIndex(garch.decision_month, freq="M")
        garch["outcome_month"] = pd.PeriodIndex(garch.forecast_month, freq="M")
        garch = garch.drop(columns="forecast_month")
        all_diagnostics.append(garch)
        for decision_month in decision_months:
            outcome_month = decision_month + 1
            actual_target = rv_21[factor].get(outcome_month, np.nan)
            lagged_rv = rv_21[factor].get(decision_month, np.nan)
            ar = forecast_ar1_log_variance(rv_21[factor], decision_month,
                                          config["ar1_log_variance"]["lookback_months"])
            all_forecasts.extend([
                {"factor": factor, "forecast_method": "lagged_realized_variance", "decision_month": decision_month,
                 "outcome_month": outcome_month, "forecast_variance_21d": lagged_rv,
                 "target_variance_21d": actual_target, "status": "forecasted" if pd.notna(lagged_rv) else "missing_prior_rv"},
                {"factor": factor, "forecast_method": "AR1_log_realized_variance", "decision_month": decision_month,
                 "outcome_month": outcome_month, "forecast_variance_21d": ar["forecast_variance_21d"],
                 "target_variance_21d": actual_target, "status": ar["status"],
                 "ar1_phi": ar.get("ar1_phi"), "log_residual_variance": ar.get("log_residual_variance")},
            ])
        garch["target_variance_21d"] = garch.outcome_month.map(rv_21[factor])
        garch["status_for_scoring"] = garch.status
        garch.loc[~garch.status.str.startswith("converged"), "forecast_variance_21d"] = np.nan
        all_forecasts.extend(garch.to_dict("records"))
    forecasts = pd.DataFrame(all_forecasts)
    forecasts["decision_month"] = pd.PeriodIndex(forecasts.decision_month, freq="M")
    forecasts["outcome_month"] = pd.PeriodIndex(forecasts.outcome_month, freq="M")
    forecasts.to_csv(output_dir / "variance_forecasts.csv", index=False)
    pd.concat(all_diagnostics, ignore_index=True).to_csv(output_dir / "garch_fit_diagnostics.csv", index=False)
    forecast_scores = _forecast_scores(forecasts, config["garch"]["test_start"], config["garch"]["test_end"])
    forecast_scores.to_csv(output_dir / "forecast_accuracy.csv", index=False)
    loss_inference_rows = []
    common_forecasts = _common_forecast_rows(forecasts)
    common_forecasts = _test_outcomes(common_forecasts, config["garch"]["test_start"], config["garch"]["test_end"])
    forecast_test_months = pd.period_range(config["garch"]["test_start"], config["garch"]["test_end"], freq="M")
    for factor in config["garch"]["factors"]:
        factor_forecasts = common_forecasts[common_forecasts.factor == factor]
        garch_forecast = factor_forecasts[factor_forecasts.forecast_method == "Gaussian_GARCH11"].set_index("outcome_month")
        for comparison_name, comparator in (("GARCH11_vs_lagged_RV", "lagged_realized_variance"),
                                            ("GARCH11_vs_AR1_log_RV", "AR1_log_realized_variance")):
            benchmark_forecast = factor_forecasts[factor_forecasts.forecast_method == comparator].set_index("outcome_month")
            comparison = pd.DataFrame({"garch": garch_forecast.forecast_variance_21d.reindex(forecast_test_months),
                                       "benchmark": benchmark_forecast.forecast_variance_21d.reindex(forecast_test_months),
                                       "realized": garch_forecast.target_variance_21d.reindex(forecast_test_months)},
                                      index=forecast_test_months)
            result = bootstrap_forecast_loss_difference(comparison.garch, comparison.benchmark, comparison.realized,
                inference_config["block_length_months"], inference_config["block_bootstrap_replicates"],
                inference_config["random_seed"])
            valid_comparison = comparison.notna().all(axis=1) & (comparison > 0).all(axis=1)
            loss_inference_rows.append({"factor": factor, "comparison": comparison_name,
                "excluded_months": ";".join(map(str, comparison.index[~valid_comparison])), **result})
    pd.DataFrame(loss_inference_rows).to_csv(output_dir / "forecast_loss_inference.csv", index=False)

    training_end = pd.Period(config["garch"]["training_outcome_end"], freq="M")
    test_months = pd.period_range(config["garch"]["test_start"], config["garch"]["test_end"], freq="M")
    rv_constants_path = ROOT / "results" / "replication_final" / "normalization_constants.csv"
    rv_constants = pd.read_csv(rv_constants_path)
    rv_constants = rv_constants[rv_constants.sample_specification == "inferred_April_2015"].set_index("factor")
    strategy_rows, performance_rows, regression_rows, cost_rows, inference_rows, calibration_rows = [], [], [], [], [], []

    for factor in config["garch"]["factors"]:
        factor_forecasts = forecasts[(forecasts.factor == factor) & forecasts.outcome_month.isin(test_months)]
        method_forecasts = {method: factor_forecasts[factor_forecasts.forecast_method == method].set_index("outcome_month")
                            for method in forecast_methods}
        garch_statuses = method_forecasts["Gaussian_GARCH11"].status.to_dict()
        training_start = pd.Period(config["garch"]["common_calibration_start_outcome"], freq="M")
        training_garch = forecasts[(forecasts.factor == factor) & (forecasts.forecast_method == "Gaussian_GARCH11")
                       & (forecasts.outcome_month <= training_end)
                       & (forecasts.outcome_month >= training_start)].set_index("outcome_month")
        training_rv = forecasts[(forecasts.factor == factor) & (forecasts.forecast_method == "lagged_realized_variance")
                    & (forecasts.outcome_month <= training_end)
                    & (forecasts.outcome_month >= training_start)].set_index("outcome_month")
        training_months = training_garch.index.intersection(training_rv.index).sort_values()
        train_returns = monthly[factor].reindex(training_months).to_numpy(dtype=float)
        train_garch_variance = training_garch.forecast_variance_21d.reindex(training_months).to_numpy(dtype=float)
        train_prior_rv = rv_monthly[factor].reindex(training_months - 1).to_numpy(dtype=float)
        valid_training = (np.isfinite(train_returns) & np.isfinite(train_garch_variance) & (train_garch_variance > 0)
                  & np.isfinite(train_prior_rv) & (train_prior_rv > 0))
        training_return_sd = np.std(train_returns[valid_training], ddof=1) if valid_training.sum() >= 2 else np.nan
        unnormalized_garch_training = train_returns[valid_training] / train_garch_variance[valid_training]
        unnormalized_rv_training = train_returns[valid_training] / train_prior_rv[valid_training]
        garch_scale = training_return_sd / np.std(unnormalized_garch_training, ddof=1) if valid_training.sum() >= 2 and np.std(unnormalized_garch_training, ddof=1) > 0 else np.nan
        common_rv_scale = training_return_sd / np.std(unnormalized_rv_training, ddof=1) if valid_training.sum() >= 2 and np.std(unnormalized_rv_training, ddof=1) > 0 else np.nan
        calibration_rows.extend([
            {"factor": factor, "method": "common_training_RV", "training_start": str(training_months[valid_training].min()) if valid_training.any() else "",
             "training_end": str(training_months[valid_training].max()) if valid_training.any() else "",
             "training_n": int(valid_training.sum()), "target_unmanaged_sd": training_return_sd,
             "normalization_constant": common_rv_scale, "training_data_vintage": "current_CIZ_revised_history"},
            {"factor": factor, "method": "common_training_GARCH11", "training_start": str(training_months[valid_training].min()) if valid_training.any() else "",
             "training_end": str(training_months[valid_training].max()) if valid_training.any() else "",
             "training_n": int(valid_training.sum()), "target_unmanaged_sd": training_return_sd,
             "normalization_constant": garch_scale, "training_data_vintage": "current_CIZ_revised_history"},
        ])
        rv_scale = float(rv_constants.loc[factor, "normalization_constant"])
        original = monthly[factor].reindex(test_months)
        raw_prior_rv = rv_monthly[factor].reindex(test_months - 1).to_numpy(dtype=float)
        weights = {}
        forecast_table = {}
        for method in forecast_methods:
            method_frame = method_forecasts[method].reindex(test_months)
            forecast_table[method] = method_frame.forecast_variance_21d.to_numpy(dtype=float)
        rv_weight = inverse_variance_weights(pd.Series(raw_prior_rv, index=test_months), rv_scale).to_numpy()
        common_rv_weight = inverse_variance_weights(pd.Series(raw_prior_rv, index=test_months), common_rv_scale).to_numpy()
        garch_weight = np.divide(garch_scale, forecast_table["Gaussian_GARCH11"],
                                 out=np.full(len(test_months), np.nan),
                                 where=np.isfinite(forecast_table["Gaussian_GARCH11"]) & (forecast_table["Gaussian_GARCH11"] > 0))
        weights["M0_unmanaged"] = np.ones(len(test_months))
        weights["M1_original_RV"] = rv_weight
        weights["M2_original_RV_cap_1_5"] = cap_long_exposure(rv_weight, 1.5).to_numpy()
        weights["M2_original_RV_cap_1_0"] = cap_long_exposure(rv_weight, 1.0).to_numpy()
        weights["M1_common_calibration_RV"] = common_rv_weight
        weights["M2_common_calibration_RV_cap_1_5"] = cap_long_exposure(common_rv_weight, 1.5).to_numpy()
        weights["M2_common_calibration_RV_cap_1_0"] = cap_long_exposure(common_rv_weight, 1.0).to_numpy()
        weights["M3_GARCH11"] = garch_weight
        weights["M4_GARCH11_cap_1_5"] = cap_long_exposure(garch_weight, 1.5).to_numpy()
        weights["M4_GARCH11_cap_1_0"] = cap_long_exposure(garch_weight, 1.0).to_numpy()
        common_mask = common_valid_mask(original, {name: pd.Series(values, index=test_months) for name, values in weights.items()})

        model_returns = {}
        for model_name, model_weight in weights.items():
            gross = original.to_numpy(dtype=float) * model_weight
            model_returns[model_name] = pd.Series(gross, index=test_months)
            valid = np.isfinite(gross) & np.isfinite(model_weight)
            for month, base_return, weight, gross_return, is_valid in zip(test_months, original.to_numpy(dtype=float), model_weight, gross, valid):
                forecast_status = garch_statuses.get(month) if "GARCH" in model_name else None
                if is_valid:
                    exclusion_reason = None
                elif not np.isfinite(base_return):
                    exclusion_reason = "missing_factor_return"
                elif "GARCH" in model_name and forecast_status is not None:
                    exclusion_reason = forecast_status
                else:
                    exclusion_reason = "missing_or_nonpositive_lagged_RV"
                strategy_rows.append({"date": month.to_timestamp("M"), "factor": factor, "model": model_name,
                    "original_return": base_return, "weight": weight, "gross_return": gross_return,
                    "garch_scale": garch_scale, "common_rv_scale": common_rv_scale,
                    "training_scale_n": int(valid_training.sum()), "forecast_status": forecast_status,
                    "valid": bool(is_valid), "exclusion_reason": exclusion_reason})
            valid_returns = pd.Series(gross, index=test_months).dropna()
            valid_weights = pd.Series(model_weight, index=test_months).reindex(valid_returns.index)
            metrics = performance_statistics(valid_returns, valid_weights)
            performance_rows.append({"factor": factor, "model": model_name, **metrics,
                "sample_start": str(valid_returns.index.min()), "sample_end": str(valid_returns.index.max()),
                "sample_design": "individual_availability",
                "normalization_scale": garch_scale if "GARCH" in model_name else (common_rv_scale if "common_calibration" in model_name else rv_scale),
                "training_scale_n": int(valid_training.sum()),
                "return_type": "gross monthly factor excess return"})
            if model_name == "M0_unmanaged":
                regression = {"n": len(valid_returns), "alpha_annual_percent": 0, "alpha_se_annual_percent": np.nan,
                              "alpha_t": np.nan, "alpha_p": np.nan, "beta": 1, "r_squared": 1}
            else:
                regression = spanning_regression(valid_returns, original.reindex(valid_returns.index),
                                                 hac_maxlags=inference_config["hac_maxlags"])
            regression_rows.append({"factor": factor, "model": model_name, "sample_design": "individual_availability", **regression})

            common_returns = pd.Series(gross, index=test_months).loc[common_mask]
            common_weights = pd.Series(model_weight, index=test_months).loc[common_mask]
            common_metrics = performance_statistics(common_returns, common_weights)
            performance_rows.append({"factor": factor, "model": model_name, **common_metrics,
                "sample_start": str(common_returns.index.min()), "sample_end": str(common_returns.index.max()),
                "sample_design": "matched_common_forecast_months",
                "normalization_scale": garch_scale if "GARCH" in model_name else (common_rv_scale if "common_calibration" in model_name else rv_scale),
                "training_scale_n": int(valid_training.sum()),
                "return_type": "gross monthly factor excess return"})
            if model_name == "M0_unmanaged":
                common_regression = {"n": len(common_returns), "alpha_annual_percent": 0, "alpha_se_annual_percent": np.nan,
                                     "alpha_t": np.nan, "alpha_p": np.nan, "beta": 1, "r_squared": 1, "hac_maxlags": 0}
            else:
                common_regression = spanning_regression(common_returns, original.reindex(common_returns.index),
                                                        hac_maxlags=inference_config["hac_maxlags"])
            regression_rows.append({"factor": factor, "model": model_name, "sample_design": "matched_common_forecast_months", **common_regression})

            financing_bps = config["transaction_costs"]["market_financing_spread_annual_bps"] if factor == "mkt_rf" else 0
            if model_name != "M0_unmanaged":
                for sample_design, cost_returns, cost_weights in (
                        ("individual_availability", valid_returns, valid_weights),
                        ("matched_common_forecast_months", common_returns, common_weights)):
                    contiguous = (not isinstance(cost_returns.index, pd.PeriodIndex) or
                                  cost_returns.index.equals(pd.period_range(cost_returns.index.min(), cost_returns.index.max(), freq="M")))
                    for cost_bps in config["transaction_costs"]["one_way_cost_bps_per_unit_absolute_weight_change"]:
                        if not contiguous:
                            cost_rows.append({"factor": factor, "model": model_name, "one_way_cost_bps": cost_bps,
                                "sample_design": sample_design, "n": len(cost_returns),
                                "status": "excluded_nonconsecutive_forecast_months",
                                "excluded_months": ";".join(map(str, pd.period_range(cost_returns.index.min(), cost_returns.index.max(), freq="M").difference(cost_returns.index))),
                                "assumption": "No net cost/wealth calculation across forecast-failure gaps."})
                            continue
                        cost_frame = apply_transaction_costs(cost_returns, cost_weights, cost_bps, financing_bps)
                        cost_metrics = performance_statistics(cost_frame.net_return, cost_weights)
                        cost_rows.append({"factor": factor, "model": model_name, "one_way_cost_bps": cost_bps,
                            "sample_design": sample_design, "status": "computed_contiguous_sample",
                            "annual_financing_spread_bps": financing_bps,
                            "assumption": "one-way cost per unit absolute weight change; financing only modeled for market",
                            **cost_metrics})

        comparisons = (("GARCH_vs_original_RV", "M3_GARCH11", "M1_original_RV"),
                       ("GARCH_cap_1_5_vs_RV_cap_1_5", "M4_GARCH11_cap_1_5", "M2_original_RV_cap_1_5"),
                       ("GARCH_cap_1_0_vs_RV_cap_1_0", "M4_GARCH11_cap_1_0", "M2_original_RV_cap_1_0"),
                       ("GARCH_cap_1_5_vs_unmanaged", "M4_GARCH11_cap_1_5", "M0_unmanaged"),
                       ("common_calibrated_GARCH_vs_RV", "M3_GARCH11", "M1_common_calibration_RV"),
                       ("common_calibrated_GARCH_cap_1_5_vs_RV_cap_1_5", "M4_GARCH11_cap_1_5", "M2_common_calibration_RV_cap_1_5"),
                       ("common_calibrated_GARCH_cap_1_0_vs_RV_cap_1_0", "M4_GARCH11_cap_1_0", "M2_common_calibration_RV_cap_1_0"))
        for comparison_name, model_a, model_b in comparisons:
            inference_rows.append({"factor": factor, "comparison": comparison_name,
                **bootstrap_sharpe_difference(model_returns[model_a], model_returns[model_b],
                    inference_config["block_length_months"], inference_config["block_bootstrap_replicates"],
                    inference_config["random_seed"])})

    pd.DataFrame(calibration_rows).to_csv(output_dir / "common_calibration.csv", index=False)
    pd.DataFrame(strategy_rows).to_csv(output_dir / "strategy_returns.csv", index=False)
    pd.DataFrame(performance_rows).to_csv(output_dir / "strategy_performance.csv", index=False)
    pd.DataFrame(regression_rows).to_csv(output_dir / "strategy_spanning_regressions.csv", index=False)
    pd.DataFrame(cost_rows).to_csv(output_dir / "transaction_cost_sensitivity.csv", index=False)
    pd.DataFrame(inference_rows).to_csv(output_dir / "strategy_sharpe_inference.csv", index=False)
    _make_figures(forecasts, pd.DataFrame(strategy_rows), output_dir)
    _write_findings(forecast_scores, pd.DataFrame(performance_rows), pd.DataFrame(cost_rows), output_dir)
    metadata = {"test_start": config["garch"]["test_start"], "test_end": config["garch"]["test_end"],
        "data_vintage": "current CRSP CIZ-based revised history; pseudo-out-of-sample",
        "source_configuration": "config/sources.yaml",
        "committed_current_inputs": ["data/raw/current", "data/processed/current/factors_daily.parquet", "data/processed/current/factors_monthly.parquet"],
        "window_daily_observations": config["garch"]["rolling_window_daily_observations"],
        "refit_schedule": config["garch"]["refit_frequency"], "forecast_horizon_sessions": horizon,
        "garch_specification": "constant mean, Gaussian GARCH(1,1)", "fit_tolerance": config["garch"]["fit_tolerance"],
        "stationarity_rule": "exclude forecast when alpha1 + beta1 >= 1",
        "training_scale_outcome_end": config["garch"]["training_outcome_end"],
        "forecast_variance_units": "decimal squared returns over fixed 21-session horizon",
        "realized_target_units": "monthly RV multiplied by 21 / actual daily observation count"}
    (output_dir / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return forecast_scores, pd.DataFrame(performance_rows)


def _make_figures(forecasts, strategies, output_dir):
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    test_forecasts = forecasts[(forecasts.outcome_month >= "2016-01") & (forecasts.outcome_month <= "2025-12")]
    for factor in ("mkt_rf", "mom"):
        subset = test_forecasts[(test_forecasts.factor == factor) & test_forecasts.forecast_method.isin(["lagged_realized_variance", "AR1_log_realized_variance", "Gaussian_GARCH11"])]
        fig, axis = plt.subplots(figsize=(9, 4.5))
        for method, series in subset.groupby("forecast_method"):
            series = series[series.forecast_variance_21d > 0].sort_values("outcome_month")
            axis.plot(series.outcome_month.dt.to_timestamp("M"), series.forecast_variance_21d, linewidth=0.8, label=method)
        realized = subset.drop_duplicates("outcome_month").sort_values("outcome_month")
        axis.plot(realized.outcome_month.dt.to_timestamp("M"), realized.target_variance_21d, color="black", alpha=0.45, linewidth=0.8, label="Realized next-month 21-day equivalent")
        axis.set(title=f"{factor}: monthly 21-session variance forecasts", ylabel="Decimal return variance", xlabel="Outcome month")
        axis.legend(frameon=False, fontsize=8)
        fig.tight_layout()
        fig.savefig(figure_dir / f"variance_forecasts_{factor}.png", dpi=180)
        plt.close(fig)

        series = strategies[strategies.factor == factor]
        fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
        for model, rows in series.groupby("model"):
            rows = rows.sort_values("date")
            weights = rows.weight
            axes[0].plot(rows.date, weights, linewidth=0.8, label=model)
            wealth = (1 + rows.gross_return).cumprod(skipna=False)
            axes[1].plot(rows.date, wealth, linewidth=0.9, label=model)
        axes[0].axhline(1.5, color="firebrick", linestyle="--", linewidth=0.8)
        axes[0].set_ylabel("Exposure")
        axes[0].legend(frameon=False, fontsize=7, ncol=2)
        axes[1].set_ylabel("Growth of $1 proxy")
        axes[1].set_xlabel("Month")
        fig.suptitle(f"{factor}: leverage constraints and forecast-managed returns")
        fig.tight_layout()
        fig.savefig(figure_dir / f"strategy_comparison_{factor}.png", dpi=180)
        plt.close(fig)


def _write_findings(forecast_scores, performance, costs, output_dir):
    accuracy = forecast_scores[forecast_scores.sample_design == "common_all_forecasts"].to_string(index=False)
    forecast_loss_inference = pd.read_csv(output_dir / "forecast_loss_inference.csv")
    forecast_loss_text = forecast_loss_inference.to_string(index=False)
    performance_text = performance[performance.sample_design == "matched_common_forecast_months"][
        ["factor", "model", "n", "annualized_sharpe", "annualized_volatility", "maximum_exposure",
         "average_absolute_monthly_turnover"]].to_string(index=False)
    cost_text = costs[(costs.one_way_cost_bps.isin([10, 25])) &
                      (costs.sample_design == "matched_common_forecast_months") &
                      (costs.status == "computed_contiguous_sample")][
        ["factor", "model", "one_way_cost_bps", "n", "annualized_arithmetic_excess_return", "annualized_sharpe"]].to_string(index=False)
    calibration_text = pd.read_csv(output_dir / "common_calibration.csv").to_string(index=False)
    diagnostics = pd.read_csv(output_dir / "garch_fit_diagnostics.csv")
    test_diagnostics = diagnostics[(diagnostics.outcome_month >= "2016-01") & (diagnostics.outcome_month <= "2025-12")]
    residual_rows = []
    for factor, group in test_diagnostics.groupby("factor"):
        residual_rows.append({"factor": factor, "test_window_fits": len(group),
            "converged_stationary": int(group.status.eq("converged").sum()),
            "nonstationary_excluded": int(group.status.str.startswith("nonstationary").sum()),
            "ljung_box_p_below_0_05": int((group.standardized_residual_ljung_box_p < 0.05).sum()),
            "squared_ljung_box_p_below_0_05": int((group.squared_standardized_residual_ljung_box_p < 0.05).sum()),
            "arch_lm_p_below_0_05": int((group.standardized_residual_arch_lm_p < 0.05).sum()),
            "jarque_bera_p_below_0_05": int((group.standardized_residual_jarque_bera_p < 0.05).sum())})
    residual_text = pd.DataFrame(residual_rows).to_string(index=False)
    text = "# GARCH and Leverage Extension Findings\n\nThis extension is limited to Market and Momentum, uses a five-year rolling daily window with monthly GARCH refits, constant-mean Gaussian GARCH(1,1), and 21 forecast sessions. The fixed 21-session realization target is RV scaled by 21 / actual daily observations; this is a calendar-count harmonization, not exact next-calendar-month conditional variance. Nonconverged fits and converged fits with persistence alpha+beta >= 1 are excluded, never replaced.\n\n## Forecast accuracy on common months (2016-2025)\n\n```text\n" + accuracy + "\n```\n\nThe full-availability comparison is retained in `forecast_accuracy.csv`; the table above is the intersection of valid forecasts and realized targets across all three methods. Lower QLIKE/MSE is better, but this is not by itself portfolio utility.\n\n## Common historical calibration\n\nRV and GARCH scales use identical stationary training months, the same realized monthly returns, and the same target standard deviation. The original paper FIZ full-sample scale is separately retained as a historical reproduction reference. No calibration uses 2016-2025 outcomes.\n\n```text\n" + calibration_text + "\n```\n\n## Fit and residual diagnostics (test-window rolling fits)\n\n```text\n" + residual_text + "\n```\n\nCounts of p-values below 0.05 are descriptive across overlapping rolling windows and are not multiplicity-adjusted tests. All fit parameters, optimizer messages, persistence values, and residual diagnostics are preserved in `results/extensions/garch_fit_diagnostics.csv`.\n\n## Matched gross strategy comparison\n\nEvery strategy below is evaluated on the months for which all compared forecast rules are available. Individual-availability rows remain in `strategy_performance.csv` and are not the primary direct comparison.\n\n```text\n" + performance_text + "\n```\n\nThe primary controlled contrast is common-calibration RV versus common-calibration GARCH. The paper's historical FIZ normalization is shown separately. Caps do not re-normalize test-period risk. Factor return scalars are not directly executable gross exposures.\n\n## Matched transaction-cost scenarios\n\n```text\n" + cost_text + "\n```\n\nTrading costs are assumed one-way basis points times absolute monthly weight change. A 200 bp annual financing spread is applied only to Market weights above 1x. This is a sensitivity assumption, not an institutional execution-cost estimate; long-short factor gross exposure is not observed.\n"
    text += "\n## Paired forecast-loss uncertainty\n\n```text\n" + forecast_loss_text + "\n```\n\nThese paired circular block-bootstrap intervals use the same common months across both forecast losses. Negative differences favor GARCH; intervals containing zero are inconclusive.\n"
    text += ("\n## Missing-month handling\n\n"
        "Momentum's GARCH failures remain missing rather than zero-filled. Active-month return/Sharpe comparisons use the same common valid months; drawdown is omitted where the month index is nonconsecutive. Paired bootstraps resample calendar-time blocks while retaining gaps. Net cost/wealth metrics are not reported for a strategy when missing forecast months would require an unspecified position or cash fallback. See `transaction_cost_sensitivity.csv` status and excluded-month fields.\n")
    (ROOT / "docs" / "garch_extension_findings.md").write_text(text, encoding="utf-8")