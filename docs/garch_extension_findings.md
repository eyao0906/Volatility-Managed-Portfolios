# GARCH and Leverage Extension Findings

This extension is limited to Market and Momentum, uses a five-year rolling daily window with monthly GARCH refits, constant-mean Gaussian GARCH(1,1), and 21 forecast sessions. The fixed 21-session realization target is RV scaled by 21 / actual daily observations; this is a calendar-count harmonization, not exact next-month realized variance. Nonconverged fits and converged fits with persistence alpha+beta >= 1 are retained in diagnostics but excluded from forecast scoring and strategies. Forecast N can therefore be below 120, especially for Momentum.

## Forecast accuracy (2016-2025)

```text
factor           forecast_method   n    qlike  variance_forecast_mse  mean_forecast  mean_realized status
mkt_rf AR1_log_realized_variance 120 0.498008               0.000041       0.002315       0.002773 scored
mkt_rf          Gaussian_GARCH11 120 0.384423               0.000037       0.002661       0.002773 scored
mkt_rf  lagged_realized_variance 120 0.670438               0.000067       0.002789       0.002773 scored
   mom AR1_log_realized_variance 120 0.289795               0.000014       0.002276       0.002566 scored
   mom          Gaussian_GARCH11 113 0.238534               0.000012       0.002348       0.002434 scored
   mom  lagged_realized_variance 120 0.319224               0.000018       0.002570       0.002566 scored
```

Lower QLIKE/MSE is better. Forecast accuracy and portfolio performance are separate criteria.

## Fit and residual diagnostics (test-window rolling fits)

```text
factor  test_window_fits  converged_stationary  nonstationary_excluded  ljung_box_p_below_0_05  squared_ljung_box_p_below_0_05  arch_lm_p_below_0_05  jarque_bera_p_below_0_05
mkt_rf               120                   120                       0                       0                               6                     6                       120
   mom               120                   113                       7                      10                               7                    22                       117
```

Counts of p-values below 0.05 are descriptive across overlapping rolling windows and are not multiplicity-adjusted tests. All fit parameters, optimizer messages, persistence values, and residual diagnostics are preserved in `results/extensions/garch_fit_diagnostics.csv`.

## Gross strategy comparison

```text
factor                  model  annualized_sharpe  annualized_volatility  maximum_exposure  average_absolute_monthly_turnover
mkt_rf           M0_unmanaged           0.822946               0.157374          1.000000                           0.008333
mkt_rf         M1_original_RV           0.592734               0.160618          4.257259                           0.707808
mkt_rf M2_original_RV_cap_1_5           0.739362               0.104203          1.500000                           0.389390
mkt_rf M2_original_RV_cap_1_0           0.823225               0.084069          1.000000                           0.237751
mkt_rf             M3_GARCH11           0.819180               0.113021          1.651669                           0.277120
mkt_rf     M4_GARCH11_cap_1_5           0.846598               0.110887          1.500000                           0.271916
mkt_rf     M4_GARCH11_cap_1_0           0.852687               0.096806          1.000000                           0.185045
   mom           M0_unmanaged           0.025907               0.133168          1.000000                           0.008333
   mom         M1_original_RV           0.131043               0.048513          1.693093                           0.227291
   mom M2_original_RV_cap_1_5           0.134818               0.048458          1.500000                           0.224073
   mom M2_original_RV_cap_1_0           0.158682               0.047253          1.000000                           0.187628
   mom             M3_GARCH11           0.131218               0.060629          1.518187                           0.187275
   mom     M4_GARCH11_cap_1_5           0.131024               0.060628          1.500000                           0.186953
   mom     M4_GARCH11_cap_1_0           0.147763               0.059451          1.000000                           0.150966
```

M1 uses raw prior-month paper RV and the frozen historical scale. M2 caps it. M3 uses a GARCH normalization calibrated on stationary historical training forecasts and returns only. M4 caps it. No test-period volatility is used to recalibrate c. Factor return strategies are not directly executable gross exposures.

## Transaction-cost scenarios

```text
factor                  model  one_way_cost_bps  annualized_arithmetic_excess_return  annualized_sharpe
mkt_rf         M1_original_RV                10                             0.079500           0.495857
mkt_rf         M1_original_RV                25                             0.066760           0.415882
mkt_rf M2_original_RV_cap_1_5                10                             0.069481           0.666673
mkt_rf M2_original_RV_cap_1_5                25                             0.062472           0.599130
mkt_rf M2_original_RV_cap_1_0                10                             0.066355           0.789617
mkt_rf M2_original_RV_cap_1_0                25                             0.062075           0.739035
mkt_rf             M3_GARCH11                10                             0.086966           0.769487
mkt_rf             M3_GARCH11                25                             0.081977           0.725184
mkt_rf     M4_GARCH11_cap_1_5                10                             0.088382           0.797480
mkt_rf     M4_GARCH11_cap_1_5                25                             0.083488           0.753264
mkt_rf     M4_GARCH11_cap_1_0                10                             0.080325           0.829931
mkt_rf     M4_GARCH11_cap_1_0                25                             0.076994           0.795707
   mom         M1_original_RV                10                             0.003630           0.074798
   mom         M1_original_RV                25                            -0.000461          -0.009499
   mom M2_original_RV_cap_1_5                10                             0.003844           0.079324
   mom M2_original_RV_cap_1_5                25                            -0.000189          -0.003902
   mom M2_original_RV_cap_1_0                10                             0.005247           0.111265
   mom M2_original_RV_cap_1_0                25                             0.001869           0.039755
   mom             M3_GARCH11                10                             0.005708           0.094117
   mom             M3_GARCH11                25                             0.002337           0.038510
   mom     M4_GARCH11_cap_1_5                10                             0.005700           0.093988
   mom     M4_GARCH11_cap_1_5                25                             0.002335           0.038475
   mom     M4_GARCH11_cap_1_0                10                             0.006973           0.117356
   mom     M4_GARCH11_cap_1_0                25                             0.004256           0.071674
```

Trading costs are assumed one-way basis points times absolute monthly weight change. A 200 bp annual financing spread is applied only to market weights above 1x. This is a sensitivity assumption, not an institutional execution-cost estimate; long-short factor gross exposure is not observed.
