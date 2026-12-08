"""Rebuild the research from committed source datasets without network access."""
from pathlib import Path

import pandas as pd

from src.out_of_sample import run_out_of_sample
from src.replication_final import compare_author_series, run_final_replication
from src.run_extensions import run_extensions
from src.audit_results import run_independent_audit
from src.preprocess import build_processed
from src.validate_data import validate_vintage, write_validation_report


def main():
    workspace = Path(__file__).resolve().parents[1]
    for vintage in ("historical", "current"):
        build_processed(vintage, "daily")
        build_processed(vintage, "monthly")
        validate_vintage(vintage, workspace / "results" / "replication_final" / "data_validation" / vintage)
    validation_root = workspace / "results" / "replication_final" / "data_validation"
    for filename in ("coverage_summary.csv", "missing_value_summary.csv", "descriptive_statistics.csv",
                     "daily_observations_per_month.csv", "cross_frequency_checks.csv"):
        frames = [pd.read_csv(validation_root / vintage / filename) for vintage in ("historical", "current")]
        pd.concat(frames, ignore_index=True).to_csv(validation_root / filename, index=False)
    run_final_replication()
    write_validation_report(validation_root)
    compare_author_series(managed_path=workspace / "results" / "replication_final" / "managed_returns.csv",
                          output_dir=workspace / "results" / "replication_final")
    run_out_of_sample()
    run_extensions()
    run_independent_audit()


if __name__ == "__main__":
    main()