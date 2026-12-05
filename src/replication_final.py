"""Final Table I replication with explicit inferred endpoint and legacy sensitivity."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

from src.volatility_managed import construct_volatility_managed_returns


ROOT = Path(__file__).resolve().parents[1]
FACTORS = {"mkt_rf": "Mkt-RF", "smb_ff3": "SMB", "hml": "HML", "mom": "Mom", "rmw": "RMW", "cma": "CMA"}
FF3 = ["mkt_rf", "smb_ff3", "hml"]


def load_historical_inputs():
    monthly_path = ROOT / "data" / "processed" / "historical" / "factors_monthly.parquet"
    variance_path = ROOT / "results" / "original_algorithm" / "realized_variance_monthly.csv"
    monthly = pd.read_parquet(monthly_path)
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    variance = pd.read_csv(variance_path, parse_dates=["date"])
    variance = variance[variance.data_vintage == "historical"].pivot(index="date", columns="factor", values="realized_variance")
    variance.index = pd.DatetimeIndex(variance.index).to_period("M")
    return monthly, variance


def _fit_alpha(series, factor, panel, published, vintage):
    outcome = series.volatility_managed_return
    explanatory = [factor] if panel == "A" else [factor] + [name for name in FF3 if name != factor]
    design = sm.add_constant(series[explanatory], has_constant="add")
    fitted = sm.OLS(outcome, design, missing="drop").fit(cov_type="HC1")
    intercept = float(fitted.params.iloc[0])
    standard_error = float(fitted.bse.iloc[0])
    target_alpha = published.get("alpha_annual_percent")
    estimate_alpha = intercept * 1200
    row = {
        "factor": FACTORS[factor], "panel": panel, "data_vintage": vintage,
        "sample_start": str(series.index.min()), "sample_end": str(series.index.max()),
        "published_alpha_annual_percent": target_alpha,
        "estimated_alpha_annual_percent": estimate_alpha,
        "absolute_alpha_difference": abs(estimate_alpha - target_alpha) if target_alpha is not None else np.nan,
        "relative_alpha_difference_percent": 100 * abs(estimate_alpha - target_alpha) / abs(target_alpha) if target_alpha not in (None, 0) else np.nan,
        "published_alpha_se_annual_percent": published.get("standard_error_annual_percent"),
        "estimated_hc1_alpha_se_annual_percent": standard_error * 1200,
        "alpha_t_statistic": float(fitted.tvalues.iloc[0]), "alpha_p_value": float(fitted.pvalues.iloc[0]),
        "published_n": published.get("n"), "n": int(fitted.nobs), "r_squared": float(fitted.rsquared),
        "published_beta": published.get("beta"), "estimated_factor_beta": float(fitted.params.iloc[1]),
        "control_factors": ";".join(FACTORS[name] for name in explanatory),
        "return_units": "monthly decimal simple returns; alpha annualized to percent",
        "covariance": "HC1 heteroskedasticity-robust; no HAC",
        "status": "inferred_April_2015_sample" if str(series.index.max()) == "2015-04" else "legacy_December_2015_sensitivity",
    }
    return row


def _evaluate_endpoint(monthly, variance, start, end, vintage="historical"):
    managed, constants = construct_volatility_managed_returns(monthly, variance, vintage, start, end)
    managed["month"] = pd.to_datetime(managed.date).dt.to_period("M")
    selected = managed[managed.month.between(pd.Period(start, freq="M"), pd.Period(end, freq="M"))].copy()
    selected = selected[selected.valid].copy()
    selected = selected.join(monthly, on="month")
    return selected, constants


def run_final_replication(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "replication_final")
    output_dir.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
    monthly, variance = load_historical_inputs()
    start = config["paper_sample"]["monthly_start"]
    endpoints = [(config["paper_sample"]["monthly_end"], "inferred_April_2015"),
                 (config["paper_sample"]["legacy_monthly_end"], "legacy_December_2015")]
    table_rows, sensitivity_rows, managed_outputs, constants_outputs = [], [], [], []

    for endpoint, label in endpoints:
        managed, constants = _evaluate_endpoint(monthly, variance, start, endpoint)
        managed["sample_specification"] = label
        constants["sample_specification"] = label
        managed_outputs.append(managed)
        constants_outputs.append(constants)
        for factor, published_factor in FACTORS.items():
            factor_series = managed[managed.factor == factor].set_index("month")
            if factor_series.empty:
                continue
            target = config["published_table_i"][published_factor]
            row_a = _fit_alpha(factor_series, factor, "A", target, "historical_fiz_202412")
            row_a["sample_specification"] = label
            table_rows.append(row_a)
            panel_b_target = config["published_table_i_panel_b_alpha"][published_factor]
            row_b = _fit_alpha(factor_series, factor, "B", panel_b_target, "historical_fiz_202412")
            row_b["sample_specification"] = label
            table_rows.append(row_b)
            sensitivity_rows.append({"factor": published_factor, "sample_specification": label,
                "sample_start": row_a["sample_start"], "sample_end": row_a["sample_end"],
                "n": row_a["n"], "annualized_alpha_percent": row_a["estimated_alpha_annual_percent"],
                "beta": row_a["estimated_factor_beta"], "r_squared": row_a["r_squared"],
                "normalization_n": int(constants.loc[constants.factor == factor, "normalization_n"].iloc[0])})

    table = pd.DataFrame(table_rows)
    table.to_csv(output_dir / "table_i_panel_a_b.csv", index=False)
    table[table.panel == "A"].to_csv(output_dir / "table_i_panel_a.csv", index=False)
    table[table.panel == "B"].to_csv(output_dir / "table_i_panel_b.csv", index=False)
    pd.DataFrame(sensitivity_rows).to_csv(output_dir / "endpoint_sensitivity.csv", index=False)
    pd.concat(managed_outputs, ignore_index=True).to_csv(output_dir / "managed_returns.csv", index=False)
    pd.concat(constants_outputs, ignore_index=True).to_csv(output_dir / "normalization_constants.csv", index=False)
    summary = {
        "endpoint_hypothesis": "April 2015 inferred from Table I published sample counts; no explicit April endpoint found in provided paper text.",
        "published_counts_match": bool((table[(table.panel == "A") & (table.sample_specification == "inferred_April_2015")].n == table[(table.panel == "A") & (table.sample_specification == "inferred_April_2015")].published_n).all()),
        "input_vintage": "FIZ 2024-12",
        "historical_raw_source_hashes": {item["relative_path"]: item["sha256"] for item in
            json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))["files"]
            if item["vintage"] == "historical_fiz_202412"},
        "monthly_processed_sha256": __import__("hashlib").sha256((ROOT / "data" / "processed" / "historical" / "factors_monthly.parquet").read_bytes()).hexdigest(),
        "daily_processed_sha256": __import__("hashlib").sha256((ROOT / "data" / "processed" / "historical" / "factors_daily.parquet").read_bytes()).hexdigest(),
        "estimator": "demeaned daily squared-return sum; actual observed month, then one-month lag",
    }
    (output_dir / "run_metadata.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    from src.replication_figures import build_replication_figures
    build_replication_figures(output_dir / "figures")
    return table, pd.DataFrame(sensitivity_rows)