# Original Contributions and Literature Position

## Established by Moreira and Muir (2017)

The paper introduces inverse previous-month realized-variance scaling, reports positive spanning alphas across factor strategies, discusses transaction costs and leverage constraints, and tests alternative volatility forecasts. These are the baseline contribution, not new findings of this project.

## Subsequent evidence

Cederburg, O'Doherty, Wang, and Yan (2020), “On the Performance of Volatility-Managed Portfolios,” *Journal of Financial Economics*, 138(1), 95–117, DOI `10.1016/j.jfineco.2020.04.015`, is a direct out-of-sample challenge to claims of universal performance persistence. Their evidence motivates treating test-period selection, factor selection, and model instability carefully. Crossref confirms the bibliographic metadata; citation details are in `report/references.bib`.

## New project observations

The measured 2016–2025 CIZ-history experiment finds lower market managed Sharpe (0.593 vs 0.823 unmanaged), a modest momentum increase (0.131 vs 0.026), mixed results across other factors, and no statistically significant Sharpe differences under the prespecified block bootstrap. Rolling Gaussian GARCH forecasts lower QLIKE/MSE for Market and Momentum than the two simple benchmarks, yet the strategy-level gains are small/inconsistent and HAC spanning alphas remain insignificant. These are sample-specific results, not discoveries about all assets or future returns.

## Project modifications and limits

The replication uses a demeaned daily sum with actual within-month observations, reports an inferred April 2015 endpoint that naturally matches all six published counts, compares it with the original December 2015 implementation, and retains the 2024 FIZ source vintage. The new-sample strategy freezes historical normalization for a pseudo-OOS evaluation. GARCH uses rolling five-year windows and 21-session forecasts. All are transparent implementation choices; the cutoff remains inferred, source history is revised, and the factor-level transaction-cost model is illustrative.