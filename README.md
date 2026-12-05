# ACTSC 974: Volatility-Managed Portfolios

Reproducible Phase 1 research foundation for Moreira and Muir (2017), “Volatility-Managed Portfolios.” The repository acquires French daily/monthly factors and author-published returns, preserves vintage lineage, implements the original lagged inverse-realized-variance strategy, and produces transparent validation and Table I precheck outputs.

## Environment and commands

Use Python 3.12 or newer. Install the pinned environment. On a fresh clone, allow downloads once because raw archives are intentionally ignored by Git; later runs can be offline:

```powershell
py -m pip install -r requirements.lock
py -m scripts.run_full_research --allow-downloads
py -m pytest
```

`py -m scripts.run_full_research` rebuilds all phases offline from saved raw inputs without replacing the archived Phase 1 outputs. The legacy `py -m scripts.run_phase1 --offline` refuses to overwrite existing Phase 1 results; only pass `--overwrite-existing` when that replacement is intentional. `make full-research`, `make phase1`, and `make test` use the Windows Python launcher where GNU Make is installed. Existing raw files are reused; acquisition can be run with `--force` to fetch new data explicitly.

## Data and methods

Primary sources and exact URLs are in `config/sources.yaml`; the raw data manifest is `data/manifest.json`. French percentages are converted to decimals once. Historical December 2024 FIZ and current CIZ vintages are kept in separate folders. Three-factor Mkt-RF/SMB/HML, five-factor RMW/CMA, and standalone momentum retain their source definitions. See [docs/paper_methodology.md](docs/paper_methodology.md), [docs/data_sources.md](docs/data_sources.md), and [docs/assumptions_and_discrepancies.md](docs/assumptions_and_discrepancies.md).

## Outputs

- `data/processed/{historical,current}/`: standardized daily and monthly Parquet inputs.
- `results/data_validation/`: coverage, missingness, descriptive statistics, daily month counts, cross-frequency checks, and report.
- `results/original_algorithm/`: monthly RV, portfolio weights/returns, and factor normalization constants.
- `results/replication_precheck/`: independent Table I and author-series comparisons.
- `results/figures/`: market and momentum realized-variance charts.
- `results/replication_final/`: inferred-April and legacy-December Table I Panels A/B and figure reconstructions.
- `results/out_of_sample/`: retrospective and frozen-scale 2016–2025 returns, HAC inference, bootstrap intervals, and exposure diagnostics.
- `results/extensions/`: rolling GARCH forecasts, forecast accuracy, capped strategies, and cost scenarios.
- `docs/audits/`: independent evidence ledger and per-component sign-off.

Published Table I numbers are reference targets, never forced by filtering. The April 2015 endpoint is inferred from exact natural counts, not directly documented in the supplied paper text. The December 2024 FIZ vintage is later than the paper's original data vintage; the paper leaves the actual-day treatment of its 22-day formula and exact robust covariance estimator unclear. The later-sample test is pseudo-out-of-sample because current history is revised. GARCH and leverage models are exploratory extensions, not evidence of universal trading advantage.