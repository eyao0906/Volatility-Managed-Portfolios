# GARCH and Leverage Extension Findings

This extension is limited to Market and Momentum, uses a five-year rolling daily window with monthly GARCH refits, constant-mean Gaussian GARCH(1,1), and 21 forecast sessions. The fixed 21-session realization target is RV scaled by 21 / actual daily observations; this is a calendar-count harmonization, not exact next-calendar-month conditional variance. Nonconverged fits and converged fits with persistence alpha+beta >= 1 are excluded, never replaced.

## Forecast accuracy on common months (2016-2025)

```text
factor           forecast_method        sample_design   n  common_n                                    excluded_test_months    qlike  variance_forecast_mse  mean_forecast  mean_realized status
mkt_rf AR1_log_realized_variance common_all_forecasts 120       120                                                         0.498008               0.000041       0.002315       0.002773 scored
mkt_rf          Gaussian_GARCH11 common_all_forecasts 120       120                                                         0.384423               0.000037       0.002661       0.002773 scored
mkt_rf  lagged_realized_variance common_all_forecasts 120       120                                                         0.670438               0.000067       0.002789       0.002773 scored
   mom AR1_log_realized_variance common_all_forecasts 113       113 2022-07;2022-08;2022-09;2022-10;2022-11;2022-12;2023-03 0.287988               0.000014       0.002106       0.002434 scored
   mom          Gaussian_GARCH11 common_all_forecasts 113       113 2022-07;2022-08;2022-09;2022-10;2022-11;2022-12;2023-03 0.238534               0.000012       0.002348       0.002434 scored
   mom  lagged_realized_variance common_all_forecasts 113       113 2022-07;2022-08;2022-09;2022-10;2022-11;2022-12;2023-03 0.315700               0.000018       0.002365       0.002434 scored
```

The full-availability comparison is retained in `forecast_accuracy.csv`; the table above is the intersection of valid forecasts and realized targets across all three methods. Lower QLIKE/MSE is better, but this is not by itself portfolio utility.

## Common historical calibration

RV and GARCH scales use identical stationary training months, the same realized monthly returns, and the same target standard deviation. The original paper FIZ full-sample scale is separately retained as a historical reproduction reference. No calibration uses 2016-2025 outcomes.

```text
factor                  method training_start training_end  training_n  target_unmanaged_sd  normalization_constant       training_data_vintage
mkt_rf      common_training_RV        1981-02      2015-04         411             0.044471                0.001066 current_CIZ_revised_history
mkt_rf common_training_GARCH11        1981-02      2015-04         411             0.044471                0.001550 current_CIZ_revised_history
   mom      common_training_RV        1981-02      2015-04         351             0.044118                0.000330 current_CIZ_revised_history
   mom common_training_GARCH11        1981-02      2015-04         351             0.044118                0.000609 current_CIZ_revised_history
```

## Fit and residual diagnostics (test-window rolling fits)

```text
factor  test_window_fits  converged_stationary  nonstationary_excluded  ljung_box_p_below_0_05  squared_ljung_box_p_below_0_05  arch_lm_p_below_0_05  jarque_bera_p_below_0_05
mkt_rf               120                   120                       0                       0                               6                     6                       120
   mom               120                   113                       7                      10                               7                    22                       117
```

Counts of p-values below 0.05 are descriptive across overlapping rolling windows and are not multiplicity-adjusted tests. All fit parameters, optimizer messages, persistence values, and residual diagnostics are preserved in `results/extensions/garch_fit_diagnostics.csv`.

## Matched gross strategy comparison

Every strategy below is evaluated on the months for which all compared forecast rules are available. Individual-availability rows remain in `strategy_performance.csv` and are not the primary direct comparison.

```text
factor                            model   n  annualized_sharpe  annualized_volatility  maximum_exposure  average_absolute_monthly_turnover
mkt_rf                     M0_unmanaged 120           0.822946               0.157374          1.000000                           0.008333
mkt_rf                   M1_original_RV 120           0.592734               0.160618          4.257259                           0.707808
mkt_rf           M2_original_RV_cap_1_5 120           0.739362               0.104203          1.500000                           0.389390
mkt_rf           M2_original_RV_cap_1_0 120           0.823225               0.084069          1.000000                           0.237751
mkt_rf         M1_common_calibration_RV 120           0.592734               0.184452          4.888982                           0.812837
mkt_rf M2_common_calibration_RV_cap_1_5 120           0.769766               0.111096          1.500000                           0.382648
mkt_rf M2_common_calibration_RV_cap_1_0 120           0.843267               0.090519          1.000000                           0.221526
mkt_rf                       M3_GARCH11 120           0.819180               0.113021          1.651669                           0.277120
mkt_rf               M4_GARCH11_cap_1_5 120           0.846598               0.110887          1.500000                           0.271916
mkt_rf               M4_GARCH11_cap_1_0 120           0.852687               0.096806          1.000000                           0.185045
   mom                     M0_unmanaged 113          -0.020065               0.133898          1.000000                           0.008850
   mom                   M1_original_RV 113           0.122437               0.049938          1.693093                           0.237045
   mom           M2_original_RV_cap_1_5 113           0.126317               0.049882          1.500000                           0.233627
   mom           M2_original_RV_cap_1_0 113           0.150619               0.048639          1.000000                           0.194924
   mom         M1_common_calibration_RV 113           0.122437               0.043835          1.486162                           0.208073
   mom M2_common_calibration_RV_cap_1_5 113           0.122437               0.043835          1.486162                           0.208073
   mom M2_common_calibration_RV_cap_1_0 113           0.145731               0.043307          1.000000                           0.185975
   mom                       M3_GARCH11 113           0.131218               0.060629          1.518187                           0.187275
   mom               M4_GARCH11_cap_1_5 113           0.131024               0.060628          1.500000                           0.186953
   mom               M4_GARCH11_cap_1_0 113           0.147763               0.059451          1.000000                           0.150966
```

The primary controlled contrast is common-calibration RV versus common-calibration GARCH. The paper's historical FIZ normalization is shown separately. Caps do not re-normalize test-period risk. Factor return scalars are not directly executable gross exposures.

## Matched transaction-cost scenarios

```text
factor                            model  one_way_cost_bps   n  annualized_arithmetic_excess_return  annualized_sharpe
mkt_rf                   M1_original_RV                10 120                             0.079500           0.495857
mkt_rf                   M1_original_RV                25 120                             0.066760           0.415882
mkt_rf           M2_original_RV_cap_1_5                10 120                             0.069481           0.666673
mkt_rf           M2_original_RV_cap_1_5                25 120                             0.062472           0.599130
mkt_rf           M2_original_RV_cap_1_0                10 120                             0.066355           0.789617
mkt_rf           M2_original_RV_cap_1_0                25 120                             0.062075           0.739035
mkt_rf         M1_common_calibration_RV                10 120                             0.090211           0.489982
mkt_rf         M1_common_calibration_RV                25 120                             0.075580           0.410001
mkt_rf M2_common_calibration_RV_cap_1_5                10 120                             0.077655           0.698903
mkt_rf M2_common_calibration_RV_cap_1_5                25 120                             0.070768           0.636789
mkt_rf M2_common_calibration_RV_cap_1_0                10 120                             0.073673           0.814346
mkt_rf M2_common_calibration_RV_cap_1_0                25 120                             0.069686           0.770804
mkt_rf                       M3_GARCH11                10 120                             0.086966           0.769487
mkt_rf                       M3_GARCH11                25 120                             0.081977           0.725184
mkt_rf               M4_GARCH11_cap_1_5                10 120                             0.088382           0.797480
mkt_rf               M4_GARCH11_cap_1_5                25 120                             0.083488           0.753264
mkt_rf               M4_GARCH11_cap_1_0                10 120                             0.080325           0.829931
mkt_rf               M4_GARCH11_cap_1_0                25 120                             0.076994           0.795707
```

Trading costs are assumed one-way basis points times absolute monthly weight change. A 200 bp annual financing spread is applied only to Market weights above 1x. This is a sensitivity assumption, not an institutional execution-cost estimate; long-short factor gross exposure is not observed.

## Paired forecast-loss uncertainty

```text
factor            comparison                                         excluded_months  n_common  calendar_months  mean_qlike_difference_a_minus_b  qlike_ci_2_5_percent  qlike_ci_97_5_percent  probability_qlike_a_better  mean_mse_difference_a_minus_b  mse_ci_2_5_percent  mse_ci_97_5_percent  probability_mse_a_better  bootstrap_replicates  block_length_months                                                                                                            method
mkt_rf  GARCH11_vs_lagged_RV                                                     NaN       120              120                        -0.286014             -0.476035              -0.104144                       1.000                      -0.000030           -0.000088         1.103036e-07                     0.962                  1000                    6 paired circular calendar-time moving-block bootstrap of monthly loss differences; missing months retained as gaps
mkt_rf GARCH11_vs_AR1_log_RV                                                     NaN       120              120                        -0.113585             -0.329202               0.017376                       0.892                      -0.000004           -0.000013         8.665858e-07                     0.809                  1000                    6 paired circular calendar-time moving-block bootstrap of monthly loss differences; missing months retained as gaps
   mom  GARCH11_vs_lagged_RV 2022-07;2022-08;2022-09;2022-10;2022-11;2022-12;2023-03       113              120                        -0.077166             -0.147287              -0.020222                       0.995                      -0.000007           -0.000018         9.839315e-08                     0.961                  1000                    6 paired circular calendar-time moving-block bootstrap of monthly loss differences; missing months retained as gaps
   mom GARCH11_vs_AR1_log_RV 2022-07;2022-08;2022-09;2022-10;2022-11;2022-12;2023-03       113              120                        -0.049454             -0.101103              -0.002954                       0.981                      -0.000002           -0.000006         3.893020e-07                     0.857                  1000                    6 paired circular calendar-time moving-block bootstrap of monthly loss differences; missing months retained as gaps
```

These paired circular block-bootstrap intervals use the same common months across both forecast losses. Negative differences favor GARCH; intervals containing zero are inconclusive.

## Missing-month handling

Momentum's GARCH failures remain missing rather than zero-filled. Active-month return/Sharpe comparisons use the same common valid months; drawdown is omitted where the month index is nonconsecutive. Paired bootstraps resample calendar-time blocks while retaining gaps. Net cost/wealth metrics are not reported for a strategy when missing forecast months would require an unspecified position or cash fallback. See `transaction_cost_sensitivity.csv` status and excluded-month fields.
