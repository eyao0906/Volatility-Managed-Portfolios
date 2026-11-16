# Phase 1 Completion Report

## A. Completed implementation

Implemented source acquisition, checksum manifest, French format parser, vintage-separated decimal preprocessing, executable validation, paper realized variance, lagged managed returns, Table I regression precheck, author comparison, and variance figures. Available factor series: cma, hml, mkt_rf, mom, rf, rmw, smb_ff3. Retrieved sources: Fama/French 3 Factors, Fama/French 3 Factors Daily, Fama/French 5 Factors (2x3), Fama/French 5 Factors (2x3) Daily, Momentum Factor, Momentum Factor Daily, Volatility-Managed Factor Returns. Retrieval: all configured datasets retrieved.

## B. Data quality

See `results/data_validation/coverage_summary.csv`, `missing_value_summary.csv`, `descriptive_statistics.csv`, `cross_frequency_checks.csv`, and `validation_report.md`. Historical monthly coverage is listed here by factor:

 factor first_date  last_date  nonmissing
 mkt_rf    1926-07    2024-12        1182
smb_ff3    1926-07    2024-12        1182
    hml    1926-07    2024-12        1182
     rf    1926-07    2024-12        1182
    rmw    1963-07    2024-12         738
    cma    1963-07    2024-12         738
    mom    1927-01    2024-12        1176
 mkt_rf 1926-07-01 2024-12-31       25901
smb_ff3 1926-07-01 2024-12-31       25901
    hml 1926-07-01 2024-12-31       25901
     rf 1926-07-01 2024-12-31       25901
    rmw 1963-07-01 2024-12-31       15481
    cma 1963-07-01 2024-12-31       15481
    mom 1926-11-03 2024-12-31       25800

Raw ZIP/CSV hashes, URLs, download timestamps, frequencies, units, and parsing/validation statuses are in `data/manifest.json`. French source units are percent; processed returns are decimal simple returns.

## C. Original algorithm

Primary RV is the Section I.B Equation (2) demeaned within-month daily squared-return sum using actual observed trading-day counts. A one-month shift applies it to the following official monthly factor return. Each factor has a separate full-sample matched-period standard-deviation normalization; invalid lagged variance is flagged rather than imputed. See `results/original_algorithm/`.

## D. Preliminary replication

Table I comparison (annual alpha in percent; monthly HC1):

```text
factor  published_alpha_annual_percent  estimated_alpha_annual_percent  estimated_beta    n
Mkt-RF                            4.86                        4.897684        0.601040 1073
   SMB                           -0.58                       -0.509815        0.603214 1073
   HML                            1.97                        1.696079        0.546059 1073
   Mom                           12.51                       12.927148        0.452496 1068
   RMW                            2.44                        2.688199        0.583957  629
   CMA                            0.38                        0.339810        0.685851  629
```

Managed-series correlations ranged 0.9908 to 1.0000 across 6 factors. Table I details and differences are in `results/replication_precheck/table1_comparison.csv`; author series: `author_series_comparison.csv`; diagnostics: `replication_diagnostics.md`. Published targets are not forced. Sample counts and differences are in `results/data_validation/sample_count_comparison.csv`.

## E. Remaining issues

The archived FIZ vintage is December 2024, not the paper's exact vintage. The paper's 22-observation notation does not specify short-month/missing-day handling; actual observed days are used without rescaling. HC1 is used because the paper does not name a robust covariance variant. The 2016-2025 diagnostics are not an investment experiment. See `docs/assumptions_and_discrepancies.md`.

## F. Phase 2 readiness

The repository is ready to extend the original replication from the preserved historical inputs, with vintage and daily-calendar discrepancies still open for investigation. It is not yet a validated 2016-2025 real-time experiment. Rebuild offline with `py -m scripts.run_phase1 --offline`; run tests with `py -m pytest`. GARCH forecasts and leverage constraints are deferred.
