# Assumptions and Discrepancies

- Equation (2)'s fixed 22 daily observations are interpreted using all available daily observations within each calendar month, with that month's observed mean and no count scaling. Other formulas are named sensitivities.
- No market-calendar provider is installed. Weekday gaps are reported as suspicious diagnostics, not asserted to be missing trading sessions; weekends and exchange holidays are not imputed.
- No arbitrary observation deletion is used to reproduce Table I counts. The first managed month requires the previous month's daily variance.
- The published table standard errors are described as heteroskedasticity-adjusted. HC1 is used as a transparent conventional implementation; the paper does not specify the exact covariance estimator in the provided text.
- The 2024 FIZ archive is not the original paper's exact factor vintage. Current CIZ-based history is stored separately and may differ throughout the sample.
- The official page lists July 2015/2016 three-factor monthly archive links, but the probed ZIP endpoints returned HTTP 404. A matched daily/monthly vintage near the paper endpoint could not be recovered; the 2024 FIZ archive is used for the primary historical reconstruction.
- Constructed Table I samples are eight observations longer than the published N for every factor. Available monthly history plus a one-month lag yields 1,073 (Mkt-RF/SMB/HML), 1,068 (Mom), and 629 (RMW/CMA). The paper's excerpt does not specify the common additional exclusions needed to reduce each count by eight; no trimming is applied.
- Daily and monthly returns are independently constructed official series; compounding daily observations is a diagnostic only.
- The author CSV may use updated factor data and a revised full-sample normalization. Comparisons are not judged by raw differences until overlapping columns and units are verified.
- 2016–2025 describes coverage diagnostics only. No out-of-sample or past-only normalization investment experiment is implemented in Phase 1.