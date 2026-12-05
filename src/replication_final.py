"""Final Table I replication with explicit inferred endpoint and legacy sensitivity."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

from src.realized_variance import compute_monthly_realized_variance
from src.volatility_managed import construct_volatility_managed_returns


ROOT = Path(__file__).resolve().parents[1]
FACTORS = {"mkt_rf": "Mkt-RF", "smb_ff3": "SMB", "hml": "HML", "mom": "Mom", "rmw": "RMW", "cma": "CMA"}
FF3 = ["mkt_rf", "smb_ff3", "hml"]


def load_historical_inputs():
    monthly_path = ROOT / "data" / "processed" / "historical" / "factors_monthly.parquet"
    daily_path = ROOT / "data" / "processed" / "historical" / "factors_daily.parquet"
    monthly = pd.read_parquet(monthly_path)
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    daily = pd.read_parquet(daily_path)
    config = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
    variance_long = compute_monthly_realized_variance(
        daily, config["variance"]["primary"], config["variance"]["min_daily_observations"])
    variance_long["data_vintage"] = "historical"
    variance = variance_long.pivot(index="date", columns="factor", values="realized_variance")
    variance.index = pd.DatetimeIndex(variance.index).to_period("M")
    return monthly, variance, variance_long


def _read_author_csv(path):
    raw = pd.read_csv(path)
    if raw.empty or len(raw.columns) < 2:
        raise ValueError("Author CSV contains no factor data")
    date_column = raw.columns[0]
    values = raw[date_column].astype(str).str.strip()
    dates = pd.to_datetime(values, format="%Y%m", errors="coerce")
    dates = dates.fillna(pd.to_datetime(values, errors="coerce"))
    raw.index = pd.PeriodIndex(dates, freq="M")
    raw = raw.drop(columns=[date_column])
    result = {}
    for factor, label in FACTORS.items():
        candidates = [column for column in raw.columns if label.lower().replace("-", "") in
                      str(column).lower().replace("-", "").replace("_", "")]
        original = next((column for column in candidates if any(tag in str(column).lower()
                        for tag in ("original", "raw", "unmanaged"))), None)
        managed = next((column for column in candidates if any(tag in str(column).lower()
                       for tag in ("managed", "vm", "vol"))), None)
        if original is None:
            original = next((column for column in candidates if column != managed), None)
        if original is not None and managed is not None:
            result[factor] = pd.DataFrame({"author_original": pd.to_numeric(raw[original], errors="coerce") / 100,
                                           "author_managed": pd.to_numeric(raw[managed], errors="coerce") / 100}, index=raw.index)
    return result


def compare_author_series(managed_path=None, author_path=None, output_dir=None):
    managed_path = Path(managed_path or ROOT / "results" / "replication_final" / "managed_returns.csv")
    author_path = Path(author_path or ROOT / "data" / "raw" / "author" / "VolManagedFactors.csv")
    output_dir = Path(output_dir or ROOT / "results" / "replication_final")
    output_dir.mkdir(parents=True, exist_ok=True)
    computed = pd.read_csv(managed_path, parse_dates=["date"])
    computed = computed[(computed.data_vintage == "historical") &
                        (computed.sample_specification == "inferred_April_2015")].copy()
    computed["month"] = computed.date.dt.to_period("M")
    rows = []
    for factor, author in _read_author_csv(author_path).items():
        ours = computed[computed.factor == factor].set_index("month")
        matched = ours.join(author, how="inner").dropna(subset=["volatility_managed_return", "author_managed"])
        original_aligned = matched.dropna(subset=["original_monthly_return", "author_original"])
        weight_aligned = original_aligned[original_aligned.author_original.abs() > 1e-6].copy()
        weight_aligned["author_implied_weight"] = weight_aligned.author_managed / weight_aligned.author_original
        rows.append({"factor": factor, "overlap_n": len(matched),
            "correlation_managed": matched.volatility_managed_return.corr(matched.author_managed) if len(matched) > 1 else np.nan,
            "mean_difference_computed_minus_author": (matched.volatility_managed_return - matched.author_managed).mean() if len(matched) else np.nan,
            "rmse": np.sqrt(((matched.volatility_managed_return - matched.author_managed) ** 2).mean()) if len(matched) else np.nan,
            "original_overlap_n": len(original_aligned),
            "original_return_correlation": original_aligned.original_monthly_return.corr(original_aligned.author_original) if len(original_aligned) > 1 else np.nan,
            "original_return_mean_difference": (original_aligned.original_monthly_return - original_aligned.author_original).mean() if len(original_aligned) else np.nan,
            "original_return_rmse": np.sqrt(((original_aligned.original_monthly_return - original_aligned.author_original) ** 2).mean()) if len(original_aligned) else np.nan,
            "implied_weight_overlap_n": len(weight_aligned),
            "implied_weight_correlation": weight_aligned.normalized_managed_weight.corr(weight_aligned.author_implied_weight) if len(weight_aligned) > 1 else np.nan,
            "implied_weight_mean_difference": (weight_aligned.normalized_managed_weight - weight_aligned.author_implied_weight).mean() if len(weight_aligned) else np.nan,
            "implied_weight_rmse": np.sqrt(((weight_aligned.normalized_managed_weight - weight_aligned.author_implied_weight) ** 2).mean()) if len(weight_aligned) else np.nan,
            "compatibility_note": "Original and managed returns compared separately; implied weight is managed/original only where |original return| > 1e-6. Percent returns converted to decimals; vintage and normalization may differ."})
    pd.DataFrame(rows).to_csv(output_dir / "author_series_comparison.csv", index=False)
    return rows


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


def _read_author_csv(path):
    raw = pd.read_csv(path)
    if raw.empty or len(raw.columns) < 2:
        raise ValueError("Author CSV contains no factor data")
    date_column = raw.columns[0]
    values = raw[date_column].astype(str).str.strip()
    dates = pd.to_datetime(values, format="%Y%m", errors="coerce")
    dates = dates.fillna(pd.to_datetime(values, errors="coerce"))
    raw.index = pd.PeriodIndex(dates, freq="M")
    raw = raw.drop(columns=[date_column])
    result = {}
    for factor, label in FACTORS.items():
        candidates = [column for column in raw.columns if label.lower().replace("-", "") in
                      str(column).lower().replace("-", "").replace("_", "")]
        original = next((column for column in candidates if any(tag in str(column).lower()
                        for tag in ("original", "raw", "unmanaged"))), None)
        managed = next((column for column in candidates if any(tag in str(column).lower()
                       for tag in ("managed", "vm", "vol"))), None)
        if original is None:
            original = next((column for column in candidates if column != managed), None)
        if original is not None and managed is not None:
            result[factor] = pd.DataFrame({"author_original": pd.to_numeric(raw[original], errors="coerce") / 100,
                                           "author_managed": pd.to_numeric(raw[managed], errors="coerce") / 100}, index=raw.index)
    return result


def compare_author_series(managed_path=None, author_path=None, output_dir=None):
    managed_path = Path(managed_path or ROOT / "results" / "replication_final" / "managed_returns.csv")
    author_path = Path(author_path or ROOT / "data" / "raw" / "author" / "VolManagedFactors.csv")
    output_dir = Path(output_dir or ROOT / "results" / "replication_final")
    output_dir.mkdir(parents=True, exist_ok=True)
    computed = pd.read_csv(managed_path, parse_dates=["date"])
    computed = computed[(computed.data_vintage == "historical") &
                        (computed.sample_specification == "inferred_April_2015")].copy()
    computed["month"] = computed.date.dt.to_period("M")
    rows = []
    for factor, author in _read_author_csv(author_path).items():
        ours = computed[computed.factor == factor].set_index("month")
        matched = ours.join(author, how="inner").dropna(subset=["volatility_managed_return", "author_managed"])
        original_aligned = matched.dropna(subset=["original_monthly_return", "author_original"])
        weight_aligned = original_aligned[original_aligned.author_original.abs() > 1e-6].copy()
        weight_aligned["author_implied_weight"] = weight_aligned.author_managed / weight_aligned.author_original
        rows.append({"factor": factor, "overlap_n": len(matched),
            "correlation_managed": matched.volatility_managed_return.corr(matched.author_managed) if len(matched) > 1 else np.nan,
            "mean_difference_computed_minus_author": (matched.volatility_managed_return - matched.author_managed).mean() if len(matched) else np.nan,
            "rmse": np.sqrt(((matched.volatility_managed_return - matched.author_managed) ** 2).mean()) if len(matched) else np.nan,
            "original_overlap_n": len(original_aligned),
            "original_return_correlation": original_aligned.original_monthly_return.corr(original_aligned.author_original) if len(original_aligned) > 1 else np.nan,
            "original_return_mean_difference": (original_aligned.original_monthly_return - original_aligned.author_original).mean() if len(original_aligned) else np.nan,
            "original_return_rmse": np.sqrt(((original_aligned.original_monthly_return - original_aligned.author_original) ** 2).mean()) if len(original_aligned) else np.nan,
            "implied_weight_overlap_n": len(weight_aligned),
            "implied_weight_correlation": weight_aligned.normalized_managed_weight.corr(weight_aligned.author_implied_weight) if len(weight_aligned) > 1 else np.nan,
            "implied_weight_mean_difference": (weight_aligned.normalized_managed_weight - weight_aligned.author_implied_weight).mean() if len(weight_aligned) else np.nan,
            "implied_weight_rmse": np.sqrt(((weight_aligned.normalized_managed_weight - weight_aligned.author_implied_weight) ** 2).mean()) if len(weight_aligned) else np.nan,
            "compatibility_note": "Original and managed returns compared separately; implied weight is managed/original only where |original return| > 1e-6. Percent returns converted to decimals; vintage and normalization may differ."})
    pd.DataFrame(rows).to_csv(output_dir / "author_series_comparison.csv", index=False)
    return rows


def run_final_replication(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "replication_final")
    output_dir.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
    monthly, variance, variance_long = load_historical_inputs()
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
    variance_long.to_csv(output_dir / "realized_variance_monthly.csv", index=False)
    table.to_csv(output_dir / "table_i_panel_a_b.csv", index=False)
    table[table.panel == "A"].to_csv(output_dir / "table_i_panel_a.csv", index=False)
    table[table.panel == "B"].to_csv(output_dir / "table_i_panel_b.csv", index=False)
    pd.DataFrame(sensitivity_rows).to_csv(output_dir / "endpoint_sensitivity.csv", index=False)
    primary_panel = table[(table.panel == "A") & (table.sample_specification == "inferred_April_2015")]
    count_rows = [{"factor": row.factor, "published_n": row.published_n, "constructed_n": row.n,
                   "difference_constructed_minus_published": row.n - row.published_n,
                   "note": "Natural data coverage and one-month lag; April 2015 endpoint is inferred, no observations trimmed."}
                  for row in primary_panel.itertuples()]
    validation_output = output_dir / "data_validation"
    validation_output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(count_rows).to_csv(validation_output / "sample_count_comparison.csv", index=False)
    pd.concat(managed_outputs, ignore_index=True).to_csv(output_dir / "managed_returns.csv", index=False)
    pd.concat(constants_outputs, ignore_index=True).to_csv(output_dir / "normalization_constants.csv", index=False)
    summary = {
        "endpoint_hypothesis": "April 2015 inferred from Table I published sample counts; no explicit April endpoint found in provided paper text.",
        "published_counts_match": bool((table[(table.panel == "A") & (table.sample_specification == "inferred_April_2015")].n == table[(table.panel == "A") & (table.sample_specification == "inferred_April_2015")].published_n).all()),
        "input_vintage": "FIZ 2024-12",
        "source_configuration": "config/sources.yaml",
        "processed_inputs": ["data/processed/historical/factors_daily.parquet", "data/processed/historical/factors_monthly.parquet"],
        "estimator": "demeaned daily squared-return sum; actual observed month, then one-month lag",
    }
    (output_dir / "run_metadata.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    from src.replication_figures import build_replication_figures
    build_replication_figures(output_dir / "figures")
    return table, pd.DataFrame(sensitivity_rows)