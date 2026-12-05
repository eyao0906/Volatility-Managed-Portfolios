"""2016-2025 retrospective and frozen-training pseudo-out-of-sample evaluation."""

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from src.performance_metrics import performance_statistics, spanning_regression
from src.realized_variance import compute_monthly_realized_variance
from src.replication_final import FACTORS
from src.statistical_inference import bootstrap_sharpe_difference


ROOT = Path(__file__).resolve().parents[1]


def apply_frozen_scales(monthly_returns, realized_variance, scales, start, end):
    """Apply training-frozen factor scales to next-month returns using prior RV."""
    months = pd.period_range(start, end, freq="M")
    records = []
    for factor in monthly_returns.columns.intersection(realized_variance.columns):
        returns = monthly_returns[factor].reindex(months)
        prior_rv = realized_variance[factor].reindex(months - 1).to_numpy(dtype=float)
        scale = float(scales[factor])
        valid = np.isfinite(returns.to_numpy(dtype=float)) & np.isfinite(prior_rv) & (prior_rv > 0)
        weights = np.divide(scale, prior_rv, out=np.full(len(months), np.nan), where=np.isfinite(prior_rv) & (prior_rv > 0))
        managed = weights * returns.to_numpy(dtype=float)
        for month, original, variance, weight, managed_return, is_valid in zip(
                months, returns.to_numpy(dtype=float), prior_rv, weights, managed, valid):
            records.append({"date": month.to_timestamp("M"), "month": month, "factor": factor,
                "original_return": original, "prior_month_realized_variance": variance,
                "weight": weight, "managed_return": managed_return, "valid": bool(is_valid)})
    return pd.DataFrame(records)


def _hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _current_inputs():
    monthly = pd.read_parquet(ROOT / "data" / "processed" / "current" / "factors_monthly.parquet")
    daily = pd.read_parquet(ROOT / "data" / "processed" / "current" / "factors_daily.parquet")
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    variance_long = compute_monthly_realized_variance(daily, "paper_demeaned_sum", 2)
    variance = variance_long.pivot(index="date", columns="factor", values="realized_variance")
    variance.index = pd.DatetimeIndex(variance.index).to_period("M")
    return monthly, daily, variance


def _training_scales():
    path = ROOT / "results" / "replication_final" / "normalization_constants.csv"
    constants = pd.read_csv(path)
    constants = constants[constants.sample_specification == "inferred_April_2015"]
    return constants.set_index("factor").normalization_constant.to_dict()


def _regimes(month):
    if month <= pd.Period("2019-12", "M"):
        return "2016-2019"
    if month <= pd.Period("2022-12", "M"):
        return "2020-2022"
    return "2023-2025"


def _figures(returns, exposures, output_dir):
    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    for factor in ("mkt_rf", "mom"):
        subset = returns[returns.factor == factor]
        fig, axis = plt.subplots(figsize=(9, 4.5))
        for model, series in subset.groupby("model"):
            series = series.sort_values("date")
            wealth = (1 + series.strategy_return).cumprod()
            axis.plot(series.date, wealth, label=model)
        axis.set(title=f"{factor}: cumulative simple-compounded excess-return performance, 2016-2025",
                 ylabel="Growth of $1 (excess-return proxy)", xlabel="Month")
        axis.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(figure_dir / f"cumulative_{factor}.png", dpi=180)
        plt.close(fig)

        fig, axis = plt.subplots(figsize=(9, 4.5))
        for model, series in subset.groupby("model"):
            series = series.sort_values("date")
            wealth = (1 + series.strategy_return).cumprod()
            drawdown = wealth / wealth.cummax().clip(lower=1) - 1
            axis.plot(series.date, drawdown, label=model)
        axis.set(title=f"{factor}: drawdown of compounded excess-return proxy", ylabel="Drawdown", xlabel="Month")
        axis.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(figure_dir / f"drawdown_{factor}.png", dpi=180)
        plt.close(fig)

    for factor in ("mkt_rf", "mom"):
        subset = exposures[exposures.factor == factor]
        fig, axis = plt.subplots(figsize=(9, 4.5))
        axis.plot(subset.date, subset.weight, linewidth=0.9, label="Frozen training scale")
        axis.axhline(1.5, color="firebrick", linestyle="--", linewidth=0.9, label="1.5x cap reference")
        axis.set(title=f"{factor}: pseudo-out-of-sample exposure", ylabel="Portfolio weight", xlabel="Month")
        axis.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(figure_dir / f"exposure_{factor}.png", dpi=180)
        plt.close(fig)

    summary = pd.read_csv(output_dir / "performance_summary.csv")
    pivot = summary.pivot(index="factor", columns="model", values="annualized_sharpe")
    axis = pivot.plot(kind="bar", figsize=(10, 5), rot=0)
    axis.set(title="Annualized Sharpe ratios, 2016-2025", ylabel="Sharpe ratio", xlabel="Factor")
    axis.figure.tight_layout()
    axis.figure.savefig(figure_dir / "sharpe_by_factor.png", dpi=180)
    plt.close(axis.figure)

    regimes = pd.read_csv(output_dir / "regime_comparison.csv")
    regimes = regimes[(regimes.factor.isin(["mkt_rf", "mom"])) &
                      (regimes.model.isin(["M0_unmanaged", "B2_frozen_historical_normalization"]))]
    regime_pivot = regimes.pivot(index="regime", columns=["factor", "model"], values="annualized_sharpe")
    axis = regime_pivot.plot(kind="bar", figsize=(10, 5), rot=0)
    axis.set(title="Market and Momentum Sharpe by descriptive regime", ylabel="Annualized Sharpe", xlabel="Period")
    axis.figure.tight_layout()
    axis.figure.savefig(figure_dir / "regime_sharpe.png", dpi=180)
    plt.close(axis.figure)


def run_out_of_sample(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "out_of_sample")
    output_dir.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((ROOT / "config" / "out_of_sample.yaml").read_text(encoding="utf-8"))
    start, end = config["sample"]["start"], config["sample"]["end"]
    monthly, daily, variance = _current_inputs()
    sample_months = pd.period_range(start, end, freq="M")
    sample_returns = monthly.reindex(sample_months)
    retrospective_scale = {}
    available_factors = [factor for factor in FACTORS if factor in sample_returns.columns and factor in variance.columns]
    for factor in available_factors:
        previous = variance[factor].reindex(sample_months - 1).to_numpy(dtype=float)
        original = sample_returns[factor].to_numpy(dtype=float)
        valid = np.isfinite(previous) & (previous > 0) & np.isfinite(original)
        unnormalized = original[valid] / previous[valid]
        retrospective_scale[factor] = sample_returns.loc[sample_months[valid], factor].std(ddof=1) / np.std(unnormalized, ddof=1)
    frozen_scale = _training_scales()
    pseudo = apply_frozen_scales(monthly, variance, frozen_scale, start, end)
    pseudo = pseudo[pseudo.valid].copy()

    ret_rows, exposure_rows, performance_rows, regression_rows, regime_rows, inference_rows, risk_rows = [], [], [], [], [], [], []
    april_panel = pd.read_csv(ROOT / "results" / "replication_final" / "table_i_panel_a.csv")
    published = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))["published_table_i"]
    retrospective_weights = {}
    for factor in available_factors:
        previous = variance[factor].reindex(sample_months - 1).to_numpy(dtype=float)
        original = sample_returns[factor].to_numpy(dtype=float)
        valid_exposure = np.isfinite(previous) & (previous > 0)
        weights = np.divide(retrospective_scale[factor], previous, out=np.full(len(previous), np.nan), where=valid_exposure)
        retrospective_weights[factor] = weights
        retrospective_values = weights * original
        pseudo_factor = pseudo[pseudo.factor == factor].set_index("month").reindex(sample_months)
        models = {
            "M0_unmanaged": (original, np.ones(len(sample_months))),
            "B1_test_period_normalized_retrospective": (retrospective_values, weights),
            "B2_frozen_historical_normalization": (pseudo_factor.managed_return.to_numpy(dtype=float), pseudo_factor.weight.to_numpy(dtype=float)),
        }
        factor_return_series = {}
        for model_name, (managed_values, model_weights) in models.items():
            strategy_returns = original if model_name == "M0_unmanaged" else managed_values
            values = pd.Series(strategy_returns, index=sample_months).dropna()
            exposure = pd.Series(model_weights, index=sample_months).reindex(values.index)
            metrics = performance_statistics(values, exposure)
            performance_rows.append({"factor": factor, "model": model_name, **metrics,
                "sample_start": str(values.index.min()), "sample_end": str(values.index.max()),
                "data_vintage": "current_CIZ_revised_history", "return_units": "decimal monthly excess/simple factor return"})
            factor_return_series[model_name] = values
            regression = ({"n": len(values), "alpha_annual_percent": 0.0, "alpha_se_annual_percent": np.nan,
                          "alpha_t": np.nan, "alpha_p": np.nan, "beta": 1.0, "r_squared": 1.0, "hac_maxlags": 0}
                         if model_name == "M0_unmanaged" else spanning_regression(values, pd.Series(original, index=sample_months).reindex(values.index), config["inference"]["hac_maxlags"]))
            regression_rows.append({"factor": factor, "model": model_name, **regression})
            for month, original_return, strategy_return, weight in zip(sample_months, original, strategy_returns, model_weights):
                ret_rows.append({"date": month.to_timestamp("M"), "factor": factor, "model": model_name,
                                 "original_return": original_return, "strategy_return": strategy_return,
                                 "weight": weight, "data_vintage": "current_CIZ_revised_history"})
            for month, weight, rv in zip(sample_months, model_weights, previous):
                exposure_rows.append({"date": month.to_timestamp("M"), "factor": factor, "model": model_name,
                                      "weight": weight, "prior_month_realized_variance": rv})
            aligned_risk = pd.DataFrame({"weight": model_weights, "next_month_factor_return": original,
                                         "managed_return": strategy_returns}, index=sample_months).dropna()
            valid_risk = aligned_risk[np.isfinite(aligned_risk.weight) & np.isfinite(aligned_risk.next_month_factor_return)
                                      & np.isfinite(aligned_risk.managed_return)]
            for threshold in (1.0, 1.5):
                high_weight = valid_risk[valid_risk.weight > threshold]
                risk_rows.append({"factor": factor, "model": model_name, "weight_threshold": threshold,
                    "months_above_threshold": len(high_weight), "fraction_above_threshold": len(high_weight) / len(valid_risk) if len(valid_risk) else np.nan,
                    "mean_same_month_factor_return_when_exposure_high": high_weight.next_month_factor_return.mean() if len(high_weight) else np.nan,
                    "worst_same_month_factor_return_when_exposure_high": high_weight.next_month_factor_return.min() if len(high_weight) else np.nan,
                    "mean_managed_return_when_exposure_high": high_weight.managed_return.mean() if len(high_weight) else np.nan,
                    "worst_managed_return_when_exposure_high": high_weight.managed_return.min() if len(high_weight) else np.nan,
                    "p90_exposure": valid_risk.weight.quantile(0.90) if len(valid_risk) else np.nan,
                    "p99_exposure": valid_risk.weight.quantile(0.99) if len(valid_risk) else np.nan,
                    "maximum_exposure": valid_risk.weight.max() if len(valid_risk) else np.nan,
                    "interpretation": "Weight is set from prior-month variance and applies to the reported same-month factor return."})
            for regime in ("2016-2019", "2020-2022", "2023-2025"):
                mask = np.array([_regimes(month) == regime for month in sample_months])
                regime_values = pd.Series(strategy_returns[mask], index=sample_months[mask]).dropna()
                if len(regime_values):
                    regime_metrics = performance_statistics(regime_values)
                    regime_rows.append({"factor": factor, "model": model_name, "regime": regime, **regime_metrics})
        if factor != "rf":
            inference = bootstrap_sharpe_difference(
                pd.Series(models["B2_frozen_historical_normalization"][0], index=sample_months),
                pd.Series(original, index=sample_months),
                config["inference"]["block_length_months"], config["inference"]["block_bootstrap_replicates"],
                config["inference"]["random_seed"])
            inference_rows.append({"factor": factor, **inference})

    performance = pd.DataFrame(performance_rows)
    regressions = pd.DataFrame(regression_rows)
    returns_output = pd.DataFrame(ret_rows)
    exposures_output = pd.DataFrame(exposure_rows)
    performance.to_csv(output_dir / "performance_summary.csv", index=False)
    regressions.to_csv(output_dir / "spanning_regressions.csv", index=False)
    returns_output.to_csv(output_dir / "monthly_strategy_returns.csv", index=False)
    exposures_output.to_csv(output_dir / "monthly_exposures.csv", index=False)
    pd.DataFrame(regime_rows).to_csv(output_dir / "regime_comparison.csv", index=False)
    pd.DataFrame(inference_rows).to_csv(output_dir / "statistical_inference.csv", index=False)
    pd.DataFrame(risk_rows).to_csv(output_dir / "exposure_risk_diagnostics.csv", index=False)

    comparisons = []
    for factor, label in FACTORS.items():
        published_row = published.get(label, {})
        original_row = april_panel[(april_panel.factor == label) & (april_panel.panel == "A")]
        factor_performance = performance[performance.factor == factor].set_index("model")
        factor_reg = regressions[regressions.factor == factor].set_index("model")
        for model in ("M0_unmanaged", "B1_test_period_normalized_retrospective", "B2_frozen_historical_normalization"):
            if model not in factor_performance.index:
                continue
            comparisons.append({"factor": label, "model": model,
                "published_original_alpha_annual_percent": published_row.get("alpha_annual_percent"),
                "reconstructed_original_alpha_annual_percent": float(original_row.estimated_alpha_annual_percent.iloc[0]) if len(original_row) else np.nan,
                "sample_alpha_annual_percent": factor_reg.loc[model, "alpha_annual_percent"],
                "sample_beta": factor_reg.loc[model, "beta"], "sample_r_squared": factor_reg.loc[model, "r_squared"],
                "sample_n": factor_reg.loc[model, "n"], "sample_annualized_sharpe": factor_performance.loc[model, "annualized_sharpe"]})
    pd.DataFrame(comparisons).to_csv(output_dir / "original_vs_new_sample.csv", index=False)

    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    source_hashes = {item["relative_path"]: item["sha256"] for item in manifest["files"] if item["vintage"] == "current"}
    metadata = {"sample_start": start, "sample_end": end, "data_vintage": "current CIZ-based French datasets; revised history, not point-in-time",
        "current_source_hashes": source_hashes, "monthly_source_hash": _hash(ROOT / "data" / "processed" / "current" / "factors_monthly.parquet"),
        "daily_source_hash": _hash(ROOT / "data" / "processed" / "current" / "factors_daily.parquet"),
        "frozen_training_scale_vintage": "historical FIZ 2024-12, estimated through inferred 2015-04 endpoint",
        "retrospective_scale_uses_test_sample": True, "hac_maxlags": config["inference"]["hac_maxlags"],
        "bootstrap": "paired circular blocks; prespecified length and seed in config/out_of_sample.yaml"}
    (output_dir / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    _figures(returns_output, exposures_output[exposures_output.model == "B2_frozen_historical_normalization"], output_dir)
    _write_findings(performance, regressions, pd.DataFrame(inference_rows), pd.DataFrame(risk_rows))
    return performance, regressions


def _write_findings(performance, regressions, inference, risk):
    focus = performance[performance.model.isin(["M0_unmanaged", "B2_frozen_historical_normalization"])]
    performance_text = focus[["factor", "model", "annualized_arithmetic_excess_return", "annualized_volatility", "annualized_sharpe", "maximum_drawdown"]].to_string(index=False)
    alpha = regressions[regressions.model == "B2_frozen_historical_normalization"][
        ["factor", "alpha_annual_percent", "alpha_se_annual_percent", "alpha_p", "beta", "r_squared", "n"]].to_string(index=False)
    inference_text = inference.to_string(index=False)
    exposure_text = risk[(risk.model == "B2_frozen_historical_normalization") & (risk.weight_threshold == 1.5)][
        ["factor", "months_above_threshold", "fraction_above_threshold", "mean_same_month_factor_return_when_exposure_high",
         "worst_same_month_factor_return_when_exposure_high", "mean_managed_return_when_exposure_high",
         "worst_managed_return_when_exposure_high", "p90_exposure", "p99_exposure", "maximum_exposure"]].to_string(index=False)
    all_alpha_nonsignificant = bool((regressions[(regressions.model == "B2_frozen_historical_normalization") &
                                                  (regressions.factor != "rf")].alpha_p.dropna() >= 0.05).all())
    intervals_include_zero = bool(((inference.bootstrap_ci_2_5_percent < 0) & (inference.bootstrap_ci_97_5_percent > 0)).all())
    conclusion = ("Across the available factors, HAC spanning alphas are all insignificant at 5% and every paired block-bootstrap 95% interval includes zero. The 2016-2025 evidence does not establish a general managed-strategy advantage."
                  if all_alpha_nonsignificant and intervals_include_zero else "At least one result is statistically distinguishable under the configured tests; see the full table and interpret the pre-specified comparisons with caution.")
    text = "# Independent Sample Findings: 2016-2025\n\n## Design\n\nB1 is a descriptive historical extension with test-period normalization. B2 freezes each factor's scale from the historical FIZ training period through inferred April 2015, then applies the unchanged prior-month RV strategy. Current French data are revised history (CIZ-based), so this is pseudo-out-of-sample rather than a point-in-time replay.\n\n## Performance\n\n```text\n" + performance_text + "\n```\n\n## Spanning inference (B2, HAC with three lags)\n\n```text\n" + alpha + "\n```\n\n## Paired Sharpe bootstrap (B2 minus unmanaged)\n\n```text\n" + inference_text + "\n```\n\n" + conclusion + "\n\n## Exposure risk\n\nThe table reports both the underlying factor outcome and the managed strategy return in months where the prior-month exposure exceeds the listed threshold.\n\n```text\n" + exposure_text + "\n```\n\nWeights are set from the preceding month's variance and applied to the displayed same-month factor return. They are factor-return scalars, not full gross exposures for an executable mutual fund. See the accompanying CSVs for B1, regime results, source hashes, and full monthly series.\n"
    (ROOT / "docs" / "out_of_sample_findings.md").write_text(text, encoding="utf-8")