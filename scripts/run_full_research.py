"""Rebuild all research stages without invoking the legacy Phase 1 result writer."""

import argparse
import shutil
from pathlib import Path

from src.download_data import acquire
from src.out_of_sample import run_out_of_sample
from src.replication_final import run_final_replication
from src.run_extensions import run_extensions
from src.audit_results import run_independent_audit
from src.preprocess import build_processed
from src.validate_data import validate_vintage
from src.replication_precheck import compare_author_series


def main(offline=True):
    acquire(offline=offline)
    workspace = Path(__file__).resolve().parents[1]
    for vintage in ("historical", "current"):
        build_processed(vintage, "daily")
        build_processed(vintage, "monthly")
        validate_vintage(vintage, workspace / "results" / "replication_final" / "data_validation" / vintage)
    run_final_replication()
    compare_author_series(managed_path=workspace / "results" / "replication_final" / "managed_returns.csv",
                          output_dir=workspace / "results" / "replication_final")
    run_out_of_sample()
    run_extensions()
    run_independent_audit()
    presentation_figures = workspace / "presentation" / "figures"
    presentation_figures.mkdir(parents=True, exist_ok=True)
    figure_sources = ((workspace / "results" / "replication_final" / "figures", "replication"),
                      (workspace / "results" / "out_of_sample" / "figures", "out_of_sample"),
                      (workspace / "results" / "extensions" / "figures", "extensions"))
    for source_dir, prefix in figure_sources:
        for source in source_dir.glob("*.png"):
            shutil.copy2(source, presentation_figures / f"{prefix}_{source.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-downloads", action="store_true", help="Allow acquisition of missing inputs")
    arguments = parser.parse_args()
    main(offline=not arguments.allow_downloads)