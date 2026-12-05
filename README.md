# ACTSC 974: Volatility-Managed Portfolios

Reproducible empirical study of Moreira and Muir (2017), *Volatility-Managed Portfolios*. The repository commits the historical FIZ, current French, and author-provided source files needed to rebuild the original replication, 2016–2025 experiment, and limited GARCH/leverage extensions.

## Environment and commands

Use Python 3.12 or newer. Install the pinned environment and run the complete workflow offline from the committed datasets:

```powershell
py -m pip install -r requirements.lock
py -m scripts.run_full_research
py -m pytest
```

`make full-research` and `make test` are optional Windows/GNU Make wrappers. The full workflow does not download or refresh data. Source acquisition is a manual research decision; the committed raw files remain the inputs for the saved results.

## Data and methods

Source names and URLs are listed once in `config/sources.yaml`; the source conventions and vintage distinction are explained in [docs/data_sources.md](docs/data_sources.md). French percentages are converted to decimals once. Historical December 2024 FIZ and current CIZ vintages are kept in separate folders. Three-factor Mkt-RF/SMB/HML, five-factor RMW/CMA, and standalone Momentum retain their source definitions. See [docs/paper_methodology.md](docs/paper_methodology.md) and [docs/assumptions_and_discrepancies.md](docs/assumptions_and_discrepancies.md).

## Outputs

- `data/processed/{historical,current}/`: standardized daily and monthly Parquet inputs.
- `results/replication_final/`: daily-derived RV, inferred-April and legacy-December Table I Panels A/B, author-series comparison, and figure reconstructions.
- `results/replication_final/data_validation/`: coverage, missingness, moments, frequency checks, sample counts, and validation report.
- `results/out_of_sample/`: retrospective and frozen-scale 2016–2025 returns, HAC inference, bootstrap intervals, and exposure diagnostics.
- `results/extensions/`: rolling GARCH forecasts, forecast accuracy, capped strategies, and cost scenarios.
- `docs/audits/`: independent evidence ledger and per-component sign-off.

Published Table I numbers are reference targets, never forced by filtering. The April 2015 endpoint is inferred from exact natural counts, not directly documented in the supplied paper text. The December 2024 FIZ vintage is later than the paper's original data vintage; the paper leaves the actual-day treatment of its 22-day formula and exact robust covariance estimator unclear. The later-sample test is pseudo-out-of-sample because current history is revised. GARCH and leverage models are exploratory extensions, not evidence of universal trading advantage. The original paper PDF is supplied separately and excluded from Git.