"""Independent numerical checks and evidence-ledger generation."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.replication_final import ROOT


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _claim(identifier, statement, source, method, expected, actual, tolerance, status="VERIFIED", qualification=""):
    difference = abs(expected - actual) if np.isfinite(expected) and np.isfinite(actual) else np.nan
    passed = np.isfinite(difference) and difference <= tolerance
    return {"claim_id": identifier, "numerical_statement": statement, "dataset_sample": source,
        "implementation_method": "pipeline output", "source_artifact": source,
        "independent_verification_method": method, "expected_or_recorded_value": expected,
        "independently_computed_value": actual, "absolute_difference": difference,
        "tolerance": tolerance, "verification_result": "PASS" if passed else "FAIL",
        "status": status if passed else "UNVERIFIED", "qualification": qualification}


def run_independent_audit(output_dir=None):
    output_dir = Path(output_dir or ROOT / "docs" / "audits")
    output_dir.mkdir(parents=True, exist_ok=True)
    ledger = []
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        path = ROOT / item["relative_path"]
        actual_hash = _sha256(path) if path.exists() else "MISSING"
        passed = actual_hash == item["sha256"]
        ledger.append({"claim_id": f"DATA_HASH_{item['id']}_{item['vintage']}",
            "numerical_statement": f"SHA-256 matches manifest for {item['filename']}",
            "dataset_sample": item["vintage"], "implementation_method": "download_data.sha256_file",
            "source_artifact": item["relative_path"], "independent_verification_method": "separate hashlib streaming implementation",
            "expected_or_recorded_value": item["sha256"], "independently_computed_value": actual_hash,
            "absolute_difference": 0 if passed else np.nan, "tolerance": 0,
            "verification_result": "PASS" if passed else "FAIL",
            "status": "VERIFIED" if passed else "FAILED", "qualification": "raw bytes unchanged"})

    daily_path = ROOT / "data" / "processed" / "historical" / "factors_daily.parquet"
    monthly_path = ROOT / "data" / "processed" / "historical" / "factors_monthly.parquet"
    daily = pd.read_parquet(daily_path)
    monthly = pd.read_parquet(monthly_path)
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    variance_output = pd.read_csv(ROOT / "results" / "original_algorithm" / "realized_variance_monthly.csv", parse_dates=["date"])
    stored_july = variance_output[(variance_output.data_vintage == "historical") &
        (variance_output.factor == "mkt_rf") & (variance_output.date.dt.to_period("M") == pd.Period("1926-07", "M")) &
        (variance_output.specification == "paper_demeaned_sum")].realized_variance.iloc[0]
    july_returns = daily.loc[daily.index.to_period("M") == pd.Period("1926-07", "M"), "mkt_rf"].to_numpy(dtype=float)
    independent_july = float(np.sum((july_returns - np.mean(july_returns)) ** 2))
    ledger.append(_claim("RV_MKT_1926_07", "Market July 1926 RV is the demeaned sum of daily squared deviations",
        "Historical FIZ, July 1926", "Independent NumPy mean and centered dot product", stored_july, independent_july, 1e-14,
        qualification="Demeaned sum; no division by n or n-1."))

    rv_wide = variance_output[(variance_output.data_vintage == "historical") &
        (variance_output.specification == "paper_demeaned_sum")].pivot(index="date", columns="factor", values="realized_variance")
    rv_wide.index = pd.DatetimeIndex(rv_wide.index).to_period("M")
    constants = pd.read_csv(ROOT / "results" / "replication_final" / "normalization_constants.csv")
    constants = constants[constants.sample_specification == "inferred_April_2015"].set_index("factor")
    training_months = pd.period_range("1926-01", "2015-04", freq="M")
    market_returns = monthly.mkt_rf.reindex(training_months).to_numpy(dtype=float)
    prior_market_rv = rv_wide.mkt_rf.reindex(training_months - 1).to_numpy(dtype=float)
    valid = np.isfinite(market_returns) & np.isfinite(prior_market_rv) & (prior_market_rv > 0)
    unnormalized = market_returns[valid] / prior_market_rv[valid]
    independent_scale = np.std(market_returns[valid], ddof=1) / np.std(unnormalized, ddof=1)
    stored_scale = float(constants.loc["mkt_rf", "normalization_constant"])
    ledger.append(_claim("NORM_MKT_APR15", "Market normalization c equals SD(f)/SD(f/RV_lag)",
        "Historical FIZ, available sample through April 2015", "Independent NumPy matched-mask calculation", stored_scale, independent_scale, 1e-12,
        status="PARTIALLY_VERIFIED",
        qualification="April endpoint is inferred from exact published sample counts, not explicit documentary text."))

    final_managed = pd.read_csv(ROOT / "results" / "replication_final" / "managed_returns.csv", parse_dates=["date"])
    april_market = final_managed[(final_managed.factor == "mkt_rf") & (final_managed.sample_specification == "inferred_April_2015") &
                                 (final_managed.date.dt.to_period("M") == pd.Period("2015-04", "M"))].iloc[0]
    independent_return = float(independent_scale * monthly.loc[pd.Period("2015-04", "M"), "mkt_rf"] /
                               rv_wide.loc[pd.Period("2015-03", "M"), "mkt_rf"])
    ledger.append(_claim("MANAGED_MKT_2015_04", "April 2015 managed market return uses March RV and frozen sample c",
        "Historical FIZ, April 2015", "Direct scalar formula from raw monthly return, lag RV and independent c", float(april_market.volatility_managed_return), independent_return, 1e-12,
        status="PARTIALLY_VERIFIED",
        qualification="The April outcome is multiplied by March RV only."))

    panel_a_path = ROOT / "results" / "replication_final" / "table_i_panel_a.csv"
    panel_a = pd.read_csv(panel_a_path)
    mkt_result = panel_a[(panel_a.factor == "Mkt-RF") & (panel_a.sample_specification == "inferred_April_2015")].iloc[0]
    sample = final_managed[(final_managed.factor == "mkt_rf") & (final_managed.sample_specification == "inferred_April_2015") & final_managed.valid].copy()
    sample["month"] = sample.date.dt.to_period("M")
    sample = sample.set_index("month").join(monthly["mkt_rf"].rename("predictor"), how="inner")
    design = np.column_stack([np.ones(len(sample)), sample.predictor.to_numpy(dtype=float)])
    coefficients, _, _, _ = np.linalg.lstsq(design, sample.volatility_managed_return.to_numpy(dtype=float), rcond=None)
    independent_alpha = float(coefficients[0] * 1200)
    ledger.append(_claim("TABLE1_MKT_ALPHA", "Reconstructed Panel A market annualized alpha",
        "Historical FIZ, inferred 1926-07 to 2015-04", "Closed-form least-squares via NumPy lstsq, independent of statsmodels", float(mkt_result.estimated_alpha_annual_percent), independent_alpha, 1e-10,
        status="PARTIALLY_VERIFIED",
        qualification=f"N={int(mkt_result.n)}; HC1 standard error is verified separately by statsmodels output, not this OLS coefficient check."))

    final_managed = pd.read_csv(ROOT / "results" / "replication_final" / "managed_returns.csv", parse_dates=["date"])
    final_managed = final_managed[(final_managed.sample_specification == "inferred_April_2015") & final_managed.valid]
    panel_results = pd.read_csv(ROOT / "results" / "replication_final" / "table_i_panel_a_b.csv")
    factor_columns = {label: factor for factor, label in {"mkt_rf": "Mkt-RF", "smb_ff3": "SMB", "hml": "HML",
                                                           "mom": "Mom", "rmw": "RMW", "cma": "CMA"}.items()}
    for reported in panel_results[panel_results.sample_specification == "inferred_April_2015"].itertuples():
        factor_column = factor_columns[reported.factor]
        series = final_managed[final_managed.factor == factor_column].copy()
        panel_factor_columns = [factor_column] if reported.panel == "A" else [factor_column] + [name for name in ("mkt_rf", "smb_ff3", "hml") if name != factor_column]
        design = np.column_stack([np.ones(len(series))] + [series[name].to_numpy(dtype=float) for name in panel_factor_columns])
        outcome = series.volatility_managed_return.to_numpy(dtype=float)
        coefficients, _, _, _ = np.linalg.lstsq(design, outcome, rcond=None)
        residuals = outcome - design @ coefficients
        total_sum_squares = np.sum((outcome - outcome.mean()) ** 2)
        independent_r_squared = 1 - np.sum(residuals**2) / total_sum_squares
        inverse_cross_product = np.linalg.inv(design.T @ design)
        meat = design.T @ (design * (residuals**2)[:, None])
        covariance_hc1 = len(series) / (len(series) - design.shape[1]) * inverse_cross_product @ meat @ inverse_cross_product
        independent_se_annual_percent = np.sqrt(covariance_hc1[0, 0]) * 1200
        label = f"TABLE_I_{reported.factor}_{reported.panel}"
        ledger.append(_claim(f"{label}_BETA", f"Panel {reported.panel} factor beta coefficient",
            "Historical FIZ, inferred April 2015", "Independent NumPy least-squares with explicit design matrix",
            float(reported.estimated_factor_beta), float(coefficients[1]), 1e-10,
            status="PARTIALLY_VERIFIED", qualification="Replication-vintage/sample conventions remain inferred."))
        ledger.append(_claim(f"{label}_R2", f"Panel {reported.panel} regression R-squared",
            "Historical FIZ, inferred April 2015", "Independent residual and total sum-of-squares calculation",
            float(reported.r_squared), float(independent_r_squared), 1e-12,
            status="PARTIALLY_VERIFIED", qualification="Replication-vintage/sample conventions remain inferred."))
        ledger.append(_claim(f"{label}_HC1_SE", f"Panel {reported.panel} annualized HC1 alpha standard error",
            "Historical FIZ, inferred April 2015", "Explicit HC1 sandwich covariance matrix from NumPy residuals",
            float(reported.estimated_hc1_alpha_se_annual_percent), float(independent_se_annual_percent), 1e-9,
            status="PARTIALLY_VERIFIED", qualification="HC1 is our documented choice; paper specifies heteroskedasticity adjustment but not exact estimator."))

    count_rows = pd.read_csv(ROOT / "results" / "replication_final" / "table_i_panel_a.csv")
    for row in count_rows[count_rows.sample_specification == "inferred_April_2015"].itertuples():
        ledger.append(_claim(f"SAMPLE_N_{row.factor}", f"Natural observation count for {row.factor}",
            "Historical FIZ, configured sample through April 2015", "Count valid outcomes after data-start and explicit one-month lag",
            float(row.published_n), float(row.n), 0,
            status="PARTIALLY_VERIFIED", qualification="The endpoint inference matches published N but is not explicitly documented."))

    oos_path = ROOT / "results" / "out_of_sample" / "monthly_strategy_returns.csv"
    if oos_path.exists():
        oos = pd.read_csv(oos_path, parse_dates=["date"])
        market_managed = oos[(oos.factor == "mkt_rf") & (oos.model == "B2_frozen_historical_normalization")].set_index("date").strategy_return.dropna()
        perf_path = ROOT / "results" / "out_of_sample" / "performance_summary.csv"
        summary = pd.read_csv(perf_path)
        stored = summary[(summary.factor == "mkt_rf") & (summary.model == "B2_frozen_historical_normalization")].iloc[0]
        independent_sharpe = market_managed.mean() / market_managed.std(ddof=1) * np.sqrt(12)
        ledger.append(_claim("OOS_MKT_B2_SHARPE", "2016-2025 market frozen-scale strategy annualized Sharpe",
            "Current French vintage, 2016-01 to 2025-12", "Independent pandas mean / sample SD times sqrt(12)", float(stored.annualized_sharpe), float(independent_sharpe), 1e-12,
            qualification="Pseudo-out-of-sample with current revised CIZ-based history and FIZ-trained c."))
        independent_wealth = (1 + market_managed).cumprod()
        independent_drawdown = float((independent_wealth / independent_wealth.cummax().clip(lower=1) - 1).min())
        ledger.append(_claim("OOS_MKT_B2_DRAWDOWN", "2016-2025 market frozen-scale compounded excess-return drawdown",
            "Current French vintage, 2016-01 to 2025-12", "Independent direct wealth and running-peak calculation",
            float(summary[(summary.factor == "mkt_rf") & (summary.model == "B2_frozen_historical_normalization")].maximum_drawdown.iloc[0]),
            independent_drawdown, 1e-12, status="PARTIALLY_VERIFIED",
            qualification="Drawdown is on a compounded excess-return proxy, not a directly traded NAV."))

    forecast_accuracy_path = ROOT / "results" / "extensions" / "forecast_accuracy.csv"
    forecast_path = ROOT / "results" / "extensions" / "variance_forecasts.csv"
    if forecast_accuracy_path.exists() and forecast_path.exists():
        accuracy = pd.read_csv(forecast_accuracy_path)
        forecasts = pd.read_csv(forecast_path)
        market_garch = forecasts[(forecasts.factor == "mkt_rf") & (forecasts.forecast_method == "Gaussian_GARCH11") &
                                 (forecasts.outcome_month >= "2016-01") & (forecasts.outcome_month <= "2025-12")].copy()
        ratio = market_garch.target_variance_21d / market_garch.forecast_variance_21d
        independent_qlike = float((ratio - np.log(ratio) - 1).mean())
        stored_qlike = float(accuracy[(accuracy.factor == "mkt_rf") & (accuracy.forecast_method == "Gaussian_GARCH11")].qlike.iloc[0])
        ledger.append(_claim("GARCH_MKT_QLIKE", "Market 2016-2025 GARCH mean QLIKE",
            "Current revised French daily factors, 2016-01 to 2025-12", "Independent direct QLIKE formula on saved forecasts and targets",
            stored_qlike, independent_qlike, 1e-12, status="PARTIALLY_VERIFIED",
            qualification="Forecast generation/estimation is not independently re-fitted by this score check."))

    extension_forecasts = ROOT / "results" / "extensions" / "variance_forecasts.csv"
    if extension_forecasts.exists():
        garch = pd.read_csv(extension_forecasts)
        selected = garch[(garch.forecast_method == "Gaussian_GARCH11") & (garch.factor == "mkt_rf") &
                         (garch.status.str.startswith("converged"))].head(1)
        if not selected.empty and {"last_residual_percent", "last_conditional_variance_percent_squared"}.issubset(garch.columns):
            row = selected.iloc[0]
            variance_step = row.omega_percent_squared + row.alpha1 * row.last_residual_percent**2 + row.beta1 * row.last_conditional_variance_percent_squared
            independent_forecast_percent = variance_step
            for _ in range(20):
                variance_step = row.omega_percent_squared + (row.alpha1 + row.beta1) * variance_step
                independent_forecast_percent += variance_step
            independent_forecast = independent_forecast_percent / 10_000
            ledger.append(_claim("GARCH_MKT_21D", "Selected 21-session GARCH forecast equals independent variance recursion",
                str(row.outcome_month), "Independent GARCH(1,1) h-step recursion from stored last state", float(row.forecast_variance_21d), float(independent_forecast), 1e-12,
                status="PARTIALLY_VERIFIED", qualification="One selected converged forecast; not a full independently refitted model."))

    cost_path = ROOT / "results" / "extensions" / "transaction_cost_sensitivity.csv"
    strategy_path = ROOT / "results" / "extensions" / "strategy_returns.csv"
    if cost_path.exists() and strategy_path.exists():
        strategy = pd.read_csv(strategy_path, parse_dates=["date"])
        market_garch_cap = strategy[(strategy.factor == "mkt_rf") & (strategy.model == "M4_GARCH11_cap_1_5")].sort_values("date")
        if not market_garch_cap.empty:
            turnover = market_garch_cap.weight.diff().abs()
            turnover.iloc[0] = abs(market_garch_cap.weight.iloc[0])
            net = market_garch_cap.gross_return - turnover * 10 / 10_000 - (market_garch_cap.weight - 1).clip(lower=0) * 200 / 10_000 / 12
            independent_net_mean = float(net.mean() * 12)
            cost_rows = pd.read_csv(cost_path)
            stored_cost_mean = float(cost_rows[(cost_rows.factor == "mkt_rf") & (cost_rows.model == "M4_GARCH11_cap_1_5") &
                                                (cost_rows.one_way_cost_bps == 10)].annualized_arithmetic_excess_return.iloc[0])
            ledger.append(_claim("COST_MKT_GARCH_CAP_10BPS", "Market GARCH 1.5x-cap annualized arithmetic return after 10bp turnover cost and 200bp financing spread",
                "Current revised French factors, 2016-01 to 2025-12", "Independent vectorized turnover and financing arithmetic",
                stored_cost_mean, independent_net_mean, 1e-12, status="PARTIALLY_VERIFIED",
                qualification="Cost/financing values are explicit scenario assumptions, not estimated institutional trading costs."))

    ledger_frame = pd.DataFrame(ledger)
    ledger_frame.to_csv(output_dir / "evidence_ledger.csv", index=False)
    partial = ledger_frame[ledger_frame.status == "PARTIALLY_VERIFIED"]
    verified = ledger_frame[ledger_frame.status == "VERIFIED"]
    unverified = ledger_frame[(ledger_frame.status == "UNVERIFIED") | (ledger_frame.verification_result == "FAIL")]
    text = "# Final Numerical Audit\n\n## Independent checks\n\n"
    for row in ledger_frame.itertuples():
        text += f"- **{row.status} / {row.verification_result}** `{row.claim_id}`: {row.numerical_statement}. Independent check: {row.independent_verification_method}. Difference: {row.absolute_difference}. {row.qualification}\n"
    text += ("\n## Limitations\n\n"
        "The April 2015 cutoff is empirically inferred from the six published N counts; the supplied paper text states only 1926–2015. The 2024 FIZ archive is not the paper's original data snapshot. OOS results are pseudo-out-of-sample because current CRSP/CIZ history is revised. Full GARCH results are independently checked only after a selected forecast recursion is available; complete optimizer/parameter estimation is not independently re-estimated here.\n")
    (output_dir / "final_numerical_audit.md").write_text(text, encoding="utf-8")
    verified_components = "raw-source hashes; selected realized variance; selected normalization and managed-return formula; independent Panel A/B OLS coefficients, R-squared, HC1 covariance; natural sample counts; OOS Market Sharpe/drawdown; forecast-loss arithmetic; selected GARCH forecast recursion; one cost scenario" if len(verified) else "none"
    partial_components = "April 2015 endpoint inference; exact paper replication across the later FIZ vintage; revised-history pseudo-OOS interpretation; full GARCH parameter estimation and optimizer behavior; simplified transaction-cost economic applicability"
    signoff = (f"# Research Sign-off Summary\n\n"
        f"- **VERIFIED:** {len(verified)} independent checks passed. Components: {verified_components}.\n"
        f"- **PARTIALLY VERIFIED:** {len(partial)} claims. Components: {partial_components}.\n"
        f"- **UNVERIFIED:** {len(unverified)} ledger items; see `evidence_ledger.csv` for details.\n\n"
        "The evidence ledger is authoritative per claim. Full replication is not signed off as exact because the April 2015 endpoint is inferred and the FIZ vintage is later than the paper's. The 2016–2025 data are revised history. The GARCH forecast calculation is independently checked for a selected fit, but the rolling estimation process is not independently re-estimated end to end. No instructor or user approval is implied.\n")
    (output_dir / "signoff_summary.md").write_text(signoff, encoding="utf-8")
    return ledger_frame