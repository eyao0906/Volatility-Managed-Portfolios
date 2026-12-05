"""Run the reproducible Phase 1 acquisition and empirical pipeline."""

import argparse
import importlib.metadata
import json
import logging
from pathlib import Path

import pandas as pd
import yaml

from src.download_data import ROOT, acquire
from src.generate_figures import generate_variance_figures
from src.realized_variance import compute_monthly_realized_variance
from src.preprocess import build_processed
from src.replication_precheck import compare_author_series, compare_table_i, write_diagnostics
from src.validate_data import validate_vintage, write_validation_report
from src.volatility_managed import construct_volatility_managed_returns


LOG = logging.getLogger(__name__)


def run(offline=False, force=False, overwrite_outputs=False):
    protected_outputs = [ROOT / "results" / "original_algorithm" / filename for filename in
                         ("realized_variance_monthly.csv", "portfolio_weights.csv", "managed_factor_returns.csv",
                          "normalization_constants.csv")]
    existing_outputs = [path for path in protected_outputs if path.exists()]
    if existing_outputs and not overwrite_outputs:
        raise FileExistsError("Phase 1 outputs already exist and are preserved. Pass --overwrite-existing only to replace them intentionally.")
    failures = acquire(offline=offline, force=force)
    all_variance, all_managed, all_constants = [], [], []
    report = {"python": __import__("sys").version,
              "packages": {name: importlib.metadata.version(name) for name in
                           ("numpy", "pandas", "pyarrow", "statsmodels", "matplotlib", "PyYAML", "pytest")},
              "downloads_failed": failures, "vintages": {}}
    config = yaml.safe_load((ROOT / "config" / "replication.yaml").read_text(encoding="utf-8"))
    for vintage in ("historical", "current"):
        try:
            daily = build_processed(vintage, "daily")
            monthly = build_processed(vintage, "monthly")
        except (FileNotFoundError, ValueError) as error:
            LOG.error("Skipping %s vintage: %s", vintage, error)
            report["vintages"][vintage] = {"status": "unavailable", "reason": str(error)}
            continue
        variance_rows = compute_monthly_realized_variance(
            daily, config["variance"]["primary"], config["variance"]["min_daily_observations"])
        variance_rows["data_vintage"] = vintage
        rv_wide = variance_rows.pivot(index="date", columns="factor", values="realized_variance")
        rv_wide.index = pd.DatetimeIndex(rv_wide.index).to_period("M")
        returns = monthly.copy()
        returns.index = pd.PeriodIndex(returns.index, freq="M")
        managed, constants = construct_volatility_managed_returns(
            returns, rv_wide, vintage, config["normalization"]["sample_start"], config["normalization"]["sample_end"])
        all_variance.append(variance_rows)
        all_managed.append(managed)
        constants["data_vintage"] = vintage
        all_constants.append(constants)
        validate_vintage(vintage, ROOT / "results" / "data_validation" / vintage)
        report["vintages"][vintage] = {"status": "processed", "daily_first": str(daily.index.min()),
                                        "daily_last": str(daily.index.max()), "monthly_first": str(monthly.index.min()),
                                        "monthly_last": str(monthly.index.max()), "managed_rows": len(managed)}

    if not all_variance:
        raise RuntimeError("No complete vintage could be processed; see data/download_failures.json")
    result_dir = ROOT / "results" / "original_algorithm"
    result_dir.mkdir(parents=True, exist_ok=True)
    variance = pd.concat(all_variance, ignore_index=True)
    managed = pd.concat(all_managed, ignore_index=True)
    constants = pd.concat(all_constants, ignore_index=True)
    variance.to_csv(result_dir / "realized_variance_monthly.csv", index=False)
    managed.to_csv(result_dir / "portfolio_weights.csv", index=False)
    managed.to_csv(result_dir / "managed_factor_returns.csv", index=False)
    constants.to_csv(result_dir / "normalization_constants.csv", index=False)
    validation_dir = ROOT / "results" / "data_validation"
    validation_dir.mkdir(parents=True, exist_ok=True)
    for filename in ("coverage_summary.csv", "missing_value_summary.csv", "descriptive_statistics.csv",
                     "daily_observations_per_month.csv", "cross_frequency_checks.csv"):
        pieces = [pd.read_csv(validation_dir / vintage / filename) for vintage in ("historical", "current")
                  if (validation_dir / vintage / filename).exists()]
        if pieces:
            pd.concat(pieces, ignore_index=True).to_csv(validation_dir / filename, index=False)
    generate_variance_figures(variance)
    table = compare_table_i()
    author_rows = compare_author_series()
    write_diagnostics(table, author_rows)
    write_validation_report()
    (ROOT / "results" / "phase1_run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    table_results = table[["factor", "published_alpha_annual_percent", "estimated_alpha_annual_percent", "estimated_beta", "n"]].to_string(index=False)
    author_table = pd.read_csv(ROOT / "results" / "replication_precheck" / "author_series_comparison.csv")
    author_summary = (f"Managed-series correlations ranged {author_table.correlation_managed.min():.4f} to {author_table.correlation_managed.max():.4f} across {len(author_table)} factors."
                      if len(author_table) else "No author-series correlation was available.")
    sources = ", ".join(sorted({item["dataset"] for item in json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))["files"]}))
    coverage = pd.read_csv(validation_dir / "coverage_summary.csv")
    historical_coverage = coverage[coverage.vintage == "historical"]
    factors = ", ".join(sorted(managed.factor.unique()))
    retrieval_status = "all configured datasets retrieved" if not failures else f"{len(failures)} configured downloads unavailable; see data/download_failures.json"
    report_text = (
        "# Phase 1 Completion Report\n\n"
        "## A. Completed implementation\n\n"
        "Implemented source acquisition, checksum manifest, French format parser, vintage-separated decimal preprocessing, executable validation, paper realized variance, lagged managed returns, Table I regression precheck, author comparison, and variance figures. "
        f"Available factor series: {factors}. Retrieved sources: {sources}. Retrieval: {retrieval_status}.\n\n"
        "## B. Data quality\n\n"
        "See `results/data_validation/coverage_summary.csv`, `missing_value_summary.csv`, `descriptive_statistics.csv`, `cross_frequency_checks.csv`, and `validation_report.md`. Historical monthly coverage is listed here by factor:\n\n"
        + historical_coverage[["factor", "first_date", "last_date", "nonmissing"]].to_string(index=False)
        + "\n\nRaw ZIP/CSV hashes, URLs, download timestamps, frequencies, units, and parsing/validation statuses are in `data/manifest.json`. French source units are percent; processed returns are decimal simple returns.\n\n"
        "## C. Original algorithm\n\n"
        "Primary RV is the Section I.B Equation (2) demeaned within-month daily squared-return sum using actual observed trading-day counts. A one-month shift applies it to the following official monthly factor return. Each factor has a separate full-sample matched-period standard-deviation normalization; invalid lagged variance is flagged rather than imputed. See `results/original_algorithm/`.\n\n"
        "## D. Preliminary replication\n\n"
        "Table I comparison (annual alpha in percent; monthly HC1):\n\n```text\n" + table_results + "\n```\n\n"
        + author_summary + " Table I details and differences are in `results/replication_precheck/table1_comparison.csv`; author series: `author_series_comparison.csv`; diagnostics: `replication_diagnostics.md`. Published targets are not forced. Sample counts and differences are in `results/data_validation/sample_count_comparison.csv`.\n\n"
        "## E. Remaining issues\n\n"
        "The archived FIZ vintage is December 2024, not the paper's exact vintage. The paper's 22-observation notation does not specify short-month/missing-day handling; actual observed days are used without rescaling. HC1 is used because the paper does not name a robust covariance variant. The 2016-2025 diagnostics are not an investment experiment. See `docs/assumptions_and_discrepancies.md`.\n\n"
        "## F. Phase 2 readiness\n\n"
        "The repository is ready to extend the original replication from the preserved historical inputs, with vintage and daily-calendar discrepancies still open for investigation. It is not yet a validated 2016-2025 real-time experiment. Rebuild offline with `py -m scripts.run_phase1 --offline`; run tests with `py -m pytest`. GARCH forecasts and leverage constraints are deferred.\n"
    )
    (ROOT / "docs" / "phase1_completion_report.md").write_text(report_text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Reuse saved raw inputs; do not make network requests")
    parser.add_argument("--force-download", action="store_true", help="Replace saved raw files with newly fetched bytes")
    parser.add_argument("--overwrite-existing", action="store_true", help="Explicitly overwrite existing Phase 1 result files")
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(offline=arguments.offline, force=arguments.force_download, overwrite_outputs=arguments.overwrite_existing)