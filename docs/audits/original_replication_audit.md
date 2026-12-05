# Original Replication Audit

## Scope and verdict

This audit checks factor definitions, the Equation (2) estimator, lag alignment, normalization, Table I Panel A/B, and three figure reconstructions. The code and statistical outputs pass calculation checks, but the April 2015 sample endpoint is an inference from published counts rather than explicit documentary evidence. The factor data are the December 2024 FIZ archive, not the paper's original vintage. The replication is therefore **PARTIALLY VERIFIED**, not an exact data-vintage replication.

## Sample endpoint investigation

The article's Table I note states 1926–2015 for Mkt-RF, SMB, HML, and Mom and 1963–2015 for RMW/CMA. In the supplied PDF text, no final month is specified. We found no original code/supplement that documents April 2015 as the endpoint. Thus April is not a direct quotation from the paper.

Using the observed source start dates and the one-month variance lag without dropping observations, the April endpoint produces the published counts exactly. Extending the same rule to December adds exactly eight observations to every factor:

| Factor | Published N | Through Apr 2015 | Through Dec 2015 | Difference at Dec |
|---|---:|---:|---:|---:|
| Mkt-RF | 1,065 | 1,065 | 1,073 | +8 |
| SMB | 1,065 | 1,065 | 1,073 | +8 |
| HML | 1,065 | 1,065 | 1,073 | +8 |
| Momentum | 1,060 | 1,060 | 1,068 | +8 |
| RMW | 621 | 621 | 629 | +8 |
| CMA | 621 | 621 | 629 | +8 |

This exact common shift supports April as the effective endpoint, but cannot distinguish an intentional April endpoint from another common sample exclusion. No rows were removed to force a match. Both samples and normalization constants are retained in `results/replication_final/`.

## Factor definitions and algorithm

Mkt-RF, SMB and HML come from the French three-factor files; RMW and CMA come from the five-factor files; Momentum comes from its standalone source. Five-factor SMB is not substituted. The primary realized variance is the within-month demeaned sum of daily squared deviations, using the number of available observations in that calendar month and no division by $n$, $n-1$, or 22. It is lagged one month before application. Each factor has a separate full-sample matched-sample normalization. `tests/test_sample_alignment.py`, `tests/test_realized_variance.py`, and `tests/test_managed_returns.py` exercise these boundaries.

## Table I

Panel A uses the univariate spanning regression. Panel B includes the managed factor plus the remaining Fama-French three-factor controls. Both use HC1 errors; the paper specifies heteroskedasticity adjustment but not an exact covariance estimator. Alphas are annualized by $12\times 100$ from decimal monthly returns.

| Factor | Published A alpha (%) | Reconstructed A alpha (%) | Published B alpha (%) | Reconstructed B alpha (%) |
|---|---:|---:|---:|---:|
| Mkt-RF | 4.86 | 4.953 | 5.45 | 5.638 |
| SMB | -0.58 | -0.519 | -0.33 | -0.222 |
| HML | 1.97 | 1.773 | 2.66 | 2.507 |
| Momentum | 12.51 | 12.959 | 10.52 | 10.856 |
| RMW | 2.44 | 2.679 | 3.18 | 3.475 |
| CMA | 0.38 | 0.450 | -0.01 | 0.038 |

The complete table stores beta estimates, $R^2$, robust standard errors, t-statistics, p-values, published comparison values, date bounds, vintage, and sample N in `results/replication_final/table_i_panel_a.csv` and `table_i_panel_b.csv`. Counts now agree under the inferred endpoint. Alpha differences remain and are plausible consequences of the later FIZ vintage, the actual-day interpretation, and unresolved exact paper conventions. No alpha was optimized to match the paper.

## Author-series check

The author's file reports percent returns and the current extended series. On the common inferred-April sample, original-return and managed-return correlations exceed 0.99 for all six factors. Implied timing weights, calculated as managed/original only where the original return is not near zero, also correlate above 0.99. The output reports correlation, mean difference, and RMSE separately for original returns, managed returns, and implied weights in `results/replication_final/author_series_comparison.csv`. These are strong consistency checks, not an exact same-vintage reproduction.

## Figure status

- Figure 1: approximate quintile sort on preceding-month market RV with annualized average return and standard deviation. The volatility profile is visually close to the published figure, while the mean-return profile differs in the middle buckets using the December 2024 FIZ vintage. No recession panel because an authoritative recession chronology was not preserved.
- Figure 2: factor volatility reconstructed as annualized $100\sqrt{12RV}$ through 2015 using the FIZ archive; recession shading omitted.
- Figure 3: approximate $1 compounding and drawdown plot using Mkt-RF + RF for buy-and-hold and managed excess + RF for the managed proxy. This is not a point-in-time NAV replication and uses the legacy December endpoint.

Figures, the Figure 1 data table, and caveats are in `results/replication_final/figures/`.

## Audit status

Verified: natural count arithmetic, displayed variance estimator, one-month lag, factor-specific normalization, annualization, and independently recomputed selected RV/managed-return/OLS calculations. Partially verified: published alpha comparison, exact endpoint, robust covariance convention, author series, and Figure 3 wealth interpretation. Unresolved: exact original vintage, exact daily missing-day convention, and exact robust covariance variant.