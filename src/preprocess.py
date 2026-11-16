"""Combine source-specific French files into vintage-separated decimal returns."""

import json
from pathlib import Path

import pandas as pd
import yaml

from src.parse_french import parse_french_zip


ROOT = Path(__file__).resolve().parents[1]
SOURCE_TO_COLUMN = {"mkt_rf": "mkt_rf", "smb_ff3": "smb_ff3", "hml": "hml",
                    "rmw": "rmw", "cma": "cma", "rf": "rf", "mom": "mom"}


def convert_percent_to_decimal(returns):
    """Convert French percentage-point simple returns to decimal returns once."""
    return returns.astype(float) / 100.0


def build_processed(vintage, frequency):
    sources = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    monthly = frequency == "monthly"
    inputs = {}
    manifest_path = ROOT / "data" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"files": []}
    for source in sources:
        if source["format"] != "french_zip" or source["frequency"] != frequency:
            continue
        source_vintage = "historical_fiz_202412" if "historical" in source and vintage == "historical" else "current"
        if vintage == "historical" and "historical" not in source:
            continue
        if vintage == "current" and "current" not in source:
            continue
        path = ROOT / "data" / "raw" / source_vintage / Path(source["current"] if vintage == "current" else source["historical"]).name
        if not path.exists():
            continue
        parsed = parse_french_zip(path, frequency)
        vintage_key = "historical_fiz_202412" if vintage == "historical" else "current"
        for item in manifest["files"]:
            if item["id"] == source["id"] and item["vintage"] == vintage_key:
                item.update({"first_observation": str(parsed.index.min().date()),
                             "last_observation": str(parsed.index.max().date()),
                             "parsing_status": "PASS", "validation_status": "parsed; statistical validation in results/data_validation"})
        selected = [name for name in source["factors"] if name in parsed.columns]
        for name in source["factors"]:
            if name not in parsed.columns:
                raise ValueError(f"{source['id']} lacks expected factor column {name}; found {list(parsed.columns)}")
        frame = convert_percent_to_decimal(parsed[selected].rename(columns=SOURCE_TO_COLUMN))
        inputs[source["id"]] = frame
    if not inputs:
        raise FileNotFoundError(f"No downloaded French {frequency} inputs for {vintage}")
    combined = pd.concat(inputs.values(), axis=1).sort_index()
    if combined.columns.has_duplicates:
        raise ValueError(f"Duplicate processed factor columns for {vintage}/{frequency}: {list(combined.columns)}")
    if monthly:
        combined.index = combined.index.to_period("M")
        combined.index.name = "date"
    if combined.index.has_duplicates:
        raise ValueError(f"Duplicate processed dates for {vintage}/{frequency}")
    output_dir = ROOT / "data" / "processed" / vintage
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"factors_{frequency}.parquet"
    combined.to_parquet(output)
    metadata = {
        "data_vintage": vintage,
        "source_vintage": "FIZ through December 2024" if vintage == "historical" else "current French Library (CIZ from January 2025)",
        "frequency": frequency,
        "units": "decimal simple returns; French percentage-point values divided by 100 once",
        "factor_sources": {column: source for source, frame in inputs.items() for column in frame.columns},
        "raw_values_preserved": True,
    }
    output.with_suffix(".metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return combined