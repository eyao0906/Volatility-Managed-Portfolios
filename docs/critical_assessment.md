# Critical Assessment

## Leverage and liquidity risk

Inverse variance makes exposure convex in low realized variance: $w_t=c/RV_t$. In the 2016–2025 frozen-scale Market experiment, the unbounded scalar reaches 4.26x and exceeds 1.5x in 22.5% of months. Market mean absolute monthly turnover is about 0.71. These exposures can violate margin, concentration, or internal risk limits precisely after quiet markets. The 1.5x cap changes the return path and does not preserve the frictionless same-volatility normalization. See `results/out_of_sample/performance_summary.csv` and `exposure_risk_diagnostics.csv`.

## Structural instability and inference

The Market managed Sharpe falls from 0.823 to 0.593 while Momentum rises from 0.026 to 0.131. All six HAC spanning-alpha tests are insignificant and every paired block-bootstrap Sharpe-difference interval includes zero. This weakens a universal persistence claim, but a 120-month revised-history pseudo-OOS sample has limited power and is not a point-in-time CRSP replay. The 36/48-month regime cuts are descriptive only.

## Forecast and model risk

For Market and Momentum, rolling Gaussian GARCH(1,1) has lower common-month QLIKE than lagged RV: GARCH-minus-RV means are -0.286 (Market 95% block-bootstrap interval [-0.476, -0.104]) and -0.077 (Momentum [-0.147, -0.020]). Paired MSE intervals include zero. Converged fits at persistence $\alpha+\beta\ge1$ are excluded; seven Momentum forecasts are unavailable, so its matched N is 113. Strategy Sharpe is not significantly improved: common-calibrated GARCH minus RV is 0.226 (Market 95% interval [-0.178, 0.539]) and 0.009 (Momentum [-0.167, 0.179]). Forecast accuracy is not investor utility. The GARCH fit is Gaussian, uses a fixed five-year rolling window, 21-session horizon, monthly refits, and current revised factor history. Jarque–Bera rejects standardized-residual normality in nearly all test-window fits; some squared-residual/ARCH checks also reject. Parameter uncertainty and regime breaks remain.

## Trading costs and financing

The cost model charges 1–25 bp per unit absolute monthly weight turnover; a 200 bp annual financing spread is applied only to Market exposure above 1x. It is a transparent scenario, not an estimate of actual bid-ask, market impact, borrow, or collateral costs. For example, the Market original RV strategy's Sharpe declines materially at 25 bp under this assumed turnover model. Long-short factor returns do not reveal gross leg exposure, so this is not a net institutional portfolio result.

## Financial issue to assumption to implication

| Issue | Model assumption | Evidence | Institutional implication | Improvement |
|---|---|---|---|---|
| Low-vol leverage | Inverse variance can be held without a hard risk budget | Market max exposure 4.26x; original-RV Sharpe is 0.593 uncapped, 0.739 at 1.5x, and 0.823 at 1.0x | Margin calls and risk limits may bind | Prespecified caps, collateral and financing model |
| Historical stability | Volatility/return relation is stable | OOS Sharpe results mixed; no paired interval excludes zero | Do not extrapolate 1926–2015 alpha as a forecast | More point-in-time vintages and longer rolling OOS tests |
| Forecast estimation | Estimated conditional variance is adequate | GARCH scores improve, Sharpe does not uniformly improve | Better forecast loss does not guarantee better utility | Evaluate forecast and strategy objectives separately |
| Turnover | Weights rebalance frictionlessly | Market mean absolute turnover near 0.71 per month | Execution cost can consume gains | Security-level liquidity, borrow and impact data |
| Statistical selection | One test is representative | Six factors, multiple strategies and regimes create selection risk | Avoid selecting the best ex-post cap | Pre-register and reserve future holdout samples |

Factor returns are statistical long-short series, not fully specified executable portfolios. CIZ revisions also mean this exercise is pseudo-out-of-sample. No claim is made that GARCH, caps, or the simplified cost model are wholly novel; related alternatives already appear in Moreira and Muir (2017).