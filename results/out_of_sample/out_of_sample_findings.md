# Independent Sample Findings: 2016-2025

## Design

B1 is a descriptive historical extension with test-period normalization. B2 freezes each factor's scale from the historical FIZ training period through inferred April 2015, then applies the unchanged prior-month RV strategy. Current French data are revised history (CIZ-based), so this is pseudo-out-of-sample rather than a point-in-time replay.

## Performance

```text
 factor                              model  annualized_arithmetic_excess_return  annualized_volatility  annualized_sharpe  maximum_drawdown
 mkt_rf                       M0_unmanaged                             0.129510               0.157374           0.822946         -0.252760
 mkt_rf B2_frozen_historical_normalization                             0.095204               0.160618           0.592734         -0.374048
smb_ff3                       M0_unmanaged                            -0.020720               0.095837          -0.216201         -0.349233
smb_ff3 B2_frozen_historical_normalization                            -0.016217               0.047022          -0.344874         -0.223623
    hml                       M0_unmanaged                            -0.004920               0.133375          -0.036888         -0.513543
    hml B2_frozen_historical_normalization                            -0.013138               0.047692          -0.275481         -0.254350
    mom                       M0_unmanaged                             0.003450               0.133168           0.025907         -0.253794
    mom B2_frozen_historical_normalization                             0.006357               0.048513           0.131043         -0.087984
    rmw                       M0_unmanaged                             0.035530               0.076110           0.466827         -0.140892
    rmw B2_frozen_historical_normalization                             0.011671               0.025992           0.449030         -0.050053
    cma                       M0_unmanaged                            -0.006500               0.084840          -0.076615         -0.276333
    cma B2_frozen_historical_normalization                            -0.011717               0.041957          -0.279258         -0.174099
```

## Spanning inference (B2, HAC with three lags)

```text
 factor  alpha_annual_percent  alpha_se_annual_percent  alpha_p     beta  r_squared   n
 mkt_rf              1.694962                 4.927411 0.730857 0.604234   0.350497 120
smb_ff3             -0.804312                 0.886182 0.364082 0.394469   0.646393 120
    hml             -1.179213                 1.071822 0.271247 0.273604   0.585471 120
    mom              0.543435                 0.972975 0.576483 0.267507   0.539216 120
    rmw              0.231891                 0.511168 0.650081 0.263220   0.594077 120
    cma             -0.939869                 0.874022 0.282224 0.356635   0.520045 120
```

## Paired Sharpe bootstrap (B2 minus unmanaged)

```text
 factor  sharpe_difference_managed_minus_unmanaged  bootstrap_ci_2_5_percent  bootstrap_ci_97_5_percent  bootstrap_probability_difference_le_zero  bootstrap_replicates  block_length_months   n  calendar_months                                                                                method
 mkt_rf                                  -0.230212                 -0.850579                   0.514868                                     0.741                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
smb_ff3                                  -0.128673                 -0.486849                   0.241475                                     0.733                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
    hml                                  -0.238593                 -0.686815                   0.193583                                     0.848                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
    mom                                   0.105136                 -0.281203                   0.507082                                     0.325                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
    rmw                                  -0.017796                 -0.386219                   0.328468                                     0.528                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
    cma                                  -0.202643                 -0.631938                   0.229127                                     0.798                  1000                    6 120              120 paired circular calendar-time moving-block bootstrap; missing months retained as gaps
```

Across the available factors, HAC spanning alphas are all insignificant at 5% and every paired block-bootstrap 95% interval includes zero. The 2016-2025 evidence does not establish a general managed-strategy advantage.

## Exposure risk

The table reports both the underlying factor outcome and the managed strategy return in months where the prior-month exposure exceeds the listed threshold.

```text
 factor  months_above_threshold  fraction_above_threshold  mean_same_month_factor_return_when_exposure_high  worst_same_month_factor_return_when_exposure_high  mean_managed_return_when_exposure_high  worst_managed_return_when_exposure_high  p90_exposure  p99_exposure  maximum_exposure
 mkt_rf                      27                  0.225000                                          0.008359                                            -0.0765                                0.019265                                -0.272972      2.262352      3.807265          4.257259
smb_ff3                       0                  0.000000                                               NaN                                                NaN                                     NaN                                      NaN      0.738647      1.190308          1.227931
    hml                       1                  0.008333                                         -0.011000                                            -0.0110                               -0.017031                                -0.017031      0.698799      1.256043          1.548270
    mom                       1                  0.008333                                         -0.009100                                            -0.0091                               -0.015407                                -0.015407      0.868528      1.433485          1.693093
    rmw                       0                  0.000000                                               NaN                                                NaN                                     NaN                                      NaN      0.793623      1.260808          1.449422
    cma                       4                  0.033333                                         -0.008425                                            -0.0253                               -0.009840                                -0.038919      1.052434      1.636056          2.671989
```

Weights are set from the preceding month's variance and applied to the displayed same-month factor return. They are factor-return scalars, not full gross exposures for an executable mutual fund. See the accompanying CSVs for B1, regime results, source hashes, and full monthly series.
