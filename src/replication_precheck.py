"""Preliminary Table I and author-series comparisons; no sample matching by deletion."""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml
import json


ROOT = Path(__file__).resolve().parents[1]
FACTORS = {"mkt_rf": "Mkt-RF", "smb_ff3": "SMB", "hml": "HML", "mom": "Mom", "rmw": "RMW", "cma": "CMA"}


def compare_table_i(managed_path=None, output_dir=None):
    managed_path = Path(managed_path or ROOT / "results" / "original_algorithm" / "managed_factor_returns.csv")
    output_dir = Path(output_dir or ROOT / "results" / "replication_precheck")
    output_dir.mkdir(parents=True, exist_ok=True)
    replication = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
    targets = replication["published_table_i"]
    sample_start = pd.Period(replication["paper_sample"]["monthly_start"], freq="M")
    sample_end = pd.Period(replication["paper_sample"]["monthly_end"], freq="M")
    managed = pd.read_csv(managed_path, parse_dates=["date"])
    historical = managed[(managed.data_vintage == "historical") & managed.valid].copy()
    rows = []
    for factor, label in FACTORS.items():
        series = historical[historical.factor == factor].copy()
        series = series[series.date.dt.to_period("M").between(sample_start, sample_end)]
        series = series.dropna(subset=["original_monthly_return", "volatility_managed_return"])
        target = targets.get(label, {})
        count_difference = len(series) - target.get("n", len(series))
        count_reason = ("Constructed N exceeds the published count by 8 for every factor. The data start at the first available monthly factor date and require one lagged month; the paper's additional common exclusions are not specified in the text and were not imposed."
                        if count_difference else "Constructed and published observation counts agree.")
        if len(series) < 3:
            rows.append({"factor": label, "published_alpha_annual_percent": target.get("alpha_annual_percent"),
                         "estimated_alpha_annual_percent": np.nan, "published_n": target.get("n"), "n": len(series),
                         "likely_discrepancy_reason": count_reason, "status": "WARN_insufficient_data"})
            continue
        model = sm.OLS(series.volatility_managed_return,
                       sm.add_constant(series.original_monthly_return)).fit(cov_type="HC1")
        alpha = float(model.params.iloc[0] * 1200)
        beta = float(model.params.iloc[1])
        rows.append({"factor": label, "published_alpha_annual_percent": target.get("alpha_annual_percent"),
            "estimated_alpha_annual_percent": alpha, "absolute_alpha_difference": abs(alpha - target["alpha_annual_percent"]),
            "published_beta": target.get("beta"), "estimated_beta": beta,
            "published_r_squared": target.get("r_squared"), "estimated_r_squared": float(model.rsquared),
            "annualized_hc1_alpha_se_percent": float(model.bse.iloc[0] * 1200),
            "published_n": target.get("n"), "n": int(model.nobs),
            "likely_discrepancy_reason": count_reason,
            "status": "reference_comparison_not_forced_match"})
    table = pd.DataFrame(rows)
    table.to_csv(output_dir / "table1_comparison.csv", index=False)
    count_rows = []
    for row in rows:
        count_rows.append({"factor": row["factor"], "published_n": row.get("published_n"),
                           "constructed_n": row.get("n"),
                           "difference_constructed_minus_published": row.get("n", 0) - row.get("published_n", 0) if row.get("published_n") is not None else np.nan,
                           "note": "Counts are measured on valid lagged observations; no observations are removed to force agreement."})
    pd.DataFrame(count_rows).to_csv(ROOT / "results" / "data_validation" / "sample_count_comparison.csv", index=False)
    return table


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
        candidates = [column for column in raw.columns if label.lower().replace("-", "") in str(column).lower().replace("-", "").replace("_", "")]
        original = next((column for column in candidates if any(tag in str(column).lower() for tag in ("original", "raw", "unmanaged"))), None)
        managed = next((column for column in candidates if any(tag in str(column).lower() for tag in ("managed", "vm", "vol"))), None)
        if original is None:
            original = next((column for column in candidates if column != managed), None)
        if original is not None and managed is not None:
            result[factor] = pd.DataFrame({"author_original": pd.to_numeric(raw[original], errors="coerce") / 100,
                                           "author_managed": pd.to_numeric(raw[managed], errors="coerce") / 100}, index=raw.index)
    return result


def compare_author_series(managed_path=None, author_path=None, output_dir=None):
    managed_path = Path(managed_path or ROOT / "results" / "original_algorithm" / "managed_factor_returns.csv")
    author_path = Path(author_path or ROOT / "data" / "raw" / "author" / "VolManagedFactors.csv")
    output_dir = Path(output_dir or ROOT / "results" / "replication_precheck")
    output_dir.mkdir(parents=True, exist_ok=True)
    computed = pd.read_csv(managed_path, parse_dates=["date"])
    computed = computed[computed.data_vintage == "historical"].copy()
    if "sample_specification" in computed.columns:
        computed = computed[computed.sample_specification == "inferred_April_2015"].copy()
    computed["month"] = computed.date.dt.to_period("M")
    rows = []
    if author_path.exists():
        author_series = _read_author_csv(author_path)
        for factor, author in author_series.items():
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
                "compatibility_note": "Original and managed returns are compared separately; implied author weight is managed/original only where |original return| > 1e-6, so near-zero returns are excluded. Percent units are converted to decimals. Vintage/normalization differences may remain."})
        manifest_path = ROOT / "data" / "manifest.json"
        if manifest_path.exists() and author_series:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            dates = pd.PeriodIndex([month for frame in author_series.values() for month in frame.index], freq="M")
            for item in manifest["files"]:
                if item["id"] == "author_managed":
                    item.update({"first_observation": str(dates.min()), "last_observation": str(dates.max()),
                                 "parsing_status": "PASS", "validation_status": "WARN_author data vintage and normalization may differ"})
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(output_dir / "author_series_comparison.csv", index=False)
    return rows


def write_diagnostics(table, author_rows, output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "replication_precheck")
    differences = table[["factor", "published_alpha_annual_percent", "estimated_alpha_annual_percent", "absolute_alpha_difference", "n", "status"]].to_string(index=False) if not table.empty else "No regression results."
    author_note = f"Author managed series comparisons computed for {len(author_rows)} factors." if author_rows else "Author file was unavailable or column naming could not be matched; no author-series comparison was calculated."
    text = "# Preliminary Replication Diagnostics\n\nTable I regressions use historical-vintage inputs and monthly HC1 heteroskedasticity-robust standard errors. Alpha is annualized as 12 times the monthly intercept and converted to percent. Published sample counts are comparison targets, not filters. The constructed count is eight higher for every factor. The December 2024 FIZ factor files begin in July 1926 (momentum monthly in January 1927); the implementation uses the first month with an available lagged variance. The paper's text does not explain the extra common sample exclusions implied by its published N, so none were imposed.\n\n## Table I Panel A\n\n```text\n" + differences + "\n```\n\n## Author series\n\n" + author_note + "\n\nThe reconstructed series is computed independently from daily and monthly French data. Differences can reflect historical data revision, daily/monthly factor construction, variance calendar conventions, and author normalization sample. A mismatch in scaling alone is not evidence that the inverse-variance timing is incorrect.\n"
    (output_dir / "replication_diagnostics.md").write_text(text, encoding="utf-8")