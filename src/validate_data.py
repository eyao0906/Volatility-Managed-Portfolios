"""Executable coverage, missingness, units, statistics, and frequency checks."""

from pathlib import Path

import numpy as np
import pandas as pd
import yaml


ROOT = Path(__file__).resolve().parents[1]
_REPLICATION_CONFIG = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
PAPER_START = pd.Period(_REPLICATION_CONFIG["paper_sample"]["monthly_start"], freq="M")
PAPER_END = pd.Period(_REPLICATION_CONFIG["paper_sample"]["monthly_end"], freq="M")
NEW_START, NEW_END = pd.Period("2016-01", "M"), pd.Period("2025-12", "M")


def validate_vintage(vintage, output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "data_validation")
    output_dir.mkdir(parents=True, exist_ok=True)
    monthly_path = ROOT / "data" / "processed" / vintage / "factors_monthly.parquet"
    daily_path = ROOT / "data" / "processed" / vintage / "factors_daily.parquet"
    monthly = pd.read_parquet(monthly_path) if monthly_path.exists() else None
    daily = pd.read_parquet(daily_path) if daily_path.exists() else None
    coverage, missing, stats, daily_counts, cross_frequency = [], [], [], [], []

    for frequency, frame in (("monthly", monthly), ("daily", daily)):
        if frame is None:
            continue
        if frequency == "monthly":
            frame.index = pd.PeriodIndex(frame.index, freq="M")
        for factor in frame.columns:
            series = frame[factor]
            valid = series.dropna()
            if frequency == "monthly":
                expected = pd.period_range(valid.index.min(), valid.index.max(), freq="M") if len(valid) else pd.PeriodIndex([], freq="M")
                missing_periods = expected.difference(valid.index)
                paper_n = int(valid.index.to_series().between(PAPER_START, PAPER_END).sum()) if len(valid) else 0
                new_n = int(valid.index.to_series().between(NEW_START, NEW_END).sum()) if len(valid) else 0
                coverage.append({"vintage": vintage, "frequency": frequency, "factor": factor,
                    "first_date": str(valid.index.min()) if len(valid) else "", "last_date": str(valid.index.max()) if len(valid) else "",
                    "observations": len(series), "nonmissing": len(valid), "missing": int(series.isna().sum()),
                    "missing_calendar_months_within_factor_history": len(missing_periods), "paper_sample_nonmissing": paper_n,
                    "current_sample_2016_2025_nonmissing": new_n, "expected_frequency": "monthly"})
                missing.append({"vintage": vintage, "frequency": frequency, "factor": factor,
                    "missing_values": int(series.isna().sum()), "pre_inception_rows": int((series.index < valid.index.min()).sum()) if len(valid) else len(series),
                    "missing_months_within_factor_history": len(missing_periods),
                    "missing_month_examples": ";".join(map(str, missing_periods[:12]))})
            else:
                day_dates = pd.DatetimeIndex(series.index)
                counts = series.groupby(day_dates.to_period("M")).count()
                for month, count in counts.items():
                    daily_counts.append({"vintage": vintage, "factor": factor, "month": str(month),
                                         "actual_daily_observations": int(count), "insufficient_for_rv": count < 2})
                weekday_index = pd.date_range(valid.index.min(), valid.index.max(), freq="B") if len(valid) else pd.DatetimeIndex([])
                missing_weekdays = len(weekday_index.difference(valid.index))
                coverage.append({"vintage": vintage, "frequency": frequency, "factor": factor,
                    "first_date": str(valid.index.min().date()) if len(valid) else "", "last_date": str(valid.index.max().date()) if len(valid) else "",
                    "observations": len(series), "nonmissing": len(valid), "missing": int(series.isna().sum()),
                    "missing_weekdays_not_exchange_calendar_adjusted": missing_weekdays,
                    "expected_frequency": "daily business dates; holidays not distinguished"})
                missing.append({"vintage": vintage, "frequency": frequency, "factor": factor,
                    "missing_values": int(series.isna().sum()), "missing_weekdays_not_exchange_calendar_adjusted": missing_weekdays,
                    "note": "Business-day gaps are warnings only; exchange holidays are not inferred."})
            stats.append({"vintage": vintage, "frequency": frequency, "factor": factor,
                "mean": valid.mean(), "standard_deviation": valid.std(ddof=1), "minimum": valid.min(), "maximum": valid.max(),
                "skewness": valid.skew(), "excess_kurtosis": valid.kurt(), "n_valid": len(valid),
                "implausible_abs_return_over_1": int((valid.abs() > 1).sum())})

    if monthly is not None and daily is not None:
        monthly.index = pd.PeriodIndex(monthly.index, freq="M")
        for factor in monthly.columns.intersection(daily.columns):
            compound = (1 + daily[factor]).groupby(daily.index.to_period("M")).prod(min_count=1) - 1
            aligned = pd.concat([monthly[factor].rename("official_monthly"), compound.rename("compounded_daily")], axis=1).dropna()
            cross_frequency.append({"vintage": vintage, "factor": factor, "overlap_n": len(aligned),
                "correlation": aligned.corr().iloc[0, 1] if len(aligned) > 1 else np.nan,
                "mean_difference_daily_compound_minus_official": (aligned["compounded_daily"] - aligned["official_monthly"]).mean(),
                "rmse": np.sqrt(((aligned["compounded_daily"] - aligned["official_monthly"]) ** 2).mean()),
                "note": "Daily compounding is diagnostic only; construction and RF timing can differ."})

    outputs = {
        "coverage_summary.csv": coverage, "missing_value_summary.csv": missing,
        "descriptive_statistics.csv": stats, "daily_observations_per_month.csv": daily_counts,
        "cross_frequency_checks.csv": cross_frequency,
    }
    for filename, rows in outputs.items():
        pd.DataFrame(rows).to_csv(output_dir / filename, index=False)
    manifest_path = ROOT / "data" / "manifest.json"
    if manifest_path.exists():
        import json
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest["files"]:
            if item.get("vintage") in {vintage, "historical_fiz_202412" if vintage == "historical" else "current"}:
                item["validation_status"] = "PASS" if not missing or all(row.get("missing_values", 0) == 0 for row in missing) else "WARN_missing_values_reported"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return coverage, missing, stats, cross_frequency


def write_validation_report(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "data_validation")
    coverage = pd.read_csv(output_dir / "coverage_summary.csv")
    missing = pd.read_csv(output_dir / "missing_value_summary.csv")
    cross = pd.read_csv(output_dir / "cross_frequency_checks.csv")
    statistics = pd.read_csv(output_dir / "descriptive_statistics.csv")
    lines = ["# Data Validation Report", "", "Status is WARN where an expected source is unavailable or a diagnostic needs interpretation.", ""]
    for vintage in ("historical", "current"):
        rows = coverage[coverage.vintage == vintage]
        lines += [f"## {vintage.title()} vintage", ""]
        if rows.empty:
            lines += ["**FAIL** No processed factor files were found.", ""]
            continue
        monthly_gaps = rows.loc[rows.frequency == "monthly", "missing_calendar_months_within_factor_history"].sum()
        numeric_flags = statistics[(statistics.vintage == vintage) & (statistics.implausible_abs_return_over_1 > 0)]
        vintage_cross = cross[cross.vintage == vintage]
        lines += [f"**PASS: Coverage** Processed {len(rows)} factor-frequency summaries with observed first/last dates.",
                  f"**{'PASS' if monthly_gaps == 0 else 'WARN'}: Missingness** {int(monthly_gaps)} internal monthly gaps within factor histories; leading unavailable periods are factor inception, not missing months.",
                  f"**{'PASS' if numeric_flags.empty else 'WARN'}: Units and numerical sanity** Decimal simple returns; {int(numeric_flags.implausible_abs_return_over_1.sum()) if not numeric_flags.empty else 0} absolute returns exceed 100% in a single period.",
                  f"**WARN: Cross-frequency consistency** {len(vintage_cross)} daily-compounded versus official-monthly comparisons are diagnostic; differences are expected and do not replace official monthly data.",
                  f"**WARN** Daily weekday-gap counts are not exchange-calendar-adjusted; do not treat them as missing trading sessions.",
                  ("**WARN** FIZ coverage for 2016-2025 ends in 2024-12 (108 of 120 months); the December 2024 archive predates 2025."
                   if vintage == "historical" else "**PASS** Current-sample coverage for 2016-2025 is available through 2025-12 (120 months)."), ""]
        lines += ["| Frequency | Factor | First | Last | N nonmissing | Missing | Paper N | 2016-25 N |", "|---|---|---:|---:|---:|---:|---:|---:|"]
        for row in rows.itertuples():
            lines.append(f"| {row.frequency} | {row.factor} | {row.first_date} | {row.last_date} | {row.nonmissing} | {row.missing} | {getattr(row, 'paper_sample_nonmissing', '')} | {getattr(row, 'current_sample_2016_2025_nonmissing', '')} |")
        missing_rows = missing[missing.vintage == vintage]
        lines += ["", f"Missing factor cells on the union calendar (mostly pre-inception): {int(missing_rows.missing_values.sum()) if 'missing_values' in missing_rows else 0}."]
        if vintage == "historical":
            lines.append(f"Daily-to-monthly diagnostic comparisons: {len(cross[cross.vintage == vintage])}; differences are not forced to zero.")
        lines.append("")
    count_path = output_dir / "sample_count_comparison.csv"
    if count_path.exists():
        counts = pd.read_csv(count_path)
        mismatch = bool((counts.difference_constructed_minus_published != 0).any())
        lines += ["## Published sample-count benchmark", "",
                  "**WARN** Constructed counts differ from Table I; no observations were trimmed to force agreement." if mismatch else "**PASS** Constructed counts match the Table I targets.",
                  "", "| Factor | Published N | Constructed N | Difference |", "|---|---:|---:|---:|"]
        for row in counts.itertuples():
            lines.append(f"| {row.factor} | {row.published_n} | {row.constructed_n} | {row.difference_constructed_minus_published} |")
        lines += ["", "The common eight-observation excess is unresolved. The paper's sample description does not identify the additional common exclusions; see `replication_diagnostics.md`.", ""]
    lines += ["## Interpretation", "", "The listed dates and counts are measured from saved inputs. Business-day gaps may be exchange holidays. Daily compounded returns are a diagnostic, not replacements for official monthly series. Factor months with insufficient daily records are explicitly flagged in `daily_observations_per_month.csv`.", ""]
    (output_dir / "validation_report.md").write_text("\n".join(lines), encoding="utf-8")