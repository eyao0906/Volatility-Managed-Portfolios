# Preliminary Replication Diagnostics

Table I regressions use historical-vintage inputs and monthly HC1 heteroskedasticity-robust standard errors. Alpha is annualized as 12 times the monthly intercept and converted to percent. Published sample counts are comparison targets, not filters. The constructed count is eight higher for every factor. The December 2024 FIZ factor files begin in July 1926 (momentum monthly in January 1927); the implementation uses the first month with an available lagged variance. The paper's text does not explain the extra common sample exclusions implied by its published N, so none were imposed.

## Table I Panel A

```text
factor  published_alpha_annual_percent  estimated_alpha_annual_percent  absolute_alpha_difference    n                                status
Mkt-RF                            4.86                        4.897684                   0.037684 1073 reference_comparison_not_forced_match
   SMB                           -0.58                       -0.509815                   0.070185 1073 reference_comparison_not_forced_match
   HML                            1.97                        1.696079                   0.273921 1073 reference_comparison_not_forced_match
   Mom                           12.51                       12.927148                   0.417148 1068 reference_comparison_not_forced_match
   RMW                            2.44                        2.688199                   0.248199  629 reference_comparison_not_forced_match
   CMA                            0.38                        0.339810                   0.040190  629 reference_comparison_not_forced_match
```

## Author series

Author managed series comparisons computed for 6 factors.

The reconstructed series is computed independently from daily and monthly French data. Differences can reflect historical data revision, daily/monthly factor construction, variance calendar conventions, and author normalization sample. A mismatch in scaling alone is not evidence that the inverse-variance timing is incorrect.
