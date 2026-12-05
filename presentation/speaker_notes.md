# Speaker Notes

## 1. Research question (0:45)

Takeaway: test whether inverse-RV timing replicates and persists after 2015. Display the title and research question. Open with the paper's striking historical result and state that current CRSP history is revised, so the new period is pseudo-out-of-sample. Keep to 45 seconds.

Likely question: Why call this independent if the historical data were revised?

## 2. Economic motivation (1:20)

Takeaway: realized risk is more predictable than the next return. Display Figure 1. Explain the prior-month sort and the contrast between next-month variance and average return. The mean-return-over-variance statistic is descriptive, not a forecast guarantee. Allow 1:20.

Likely question: Is the sort using the same month's return and variance?

## 3. Original contribution (1:15)

Takeaway: the authors' contribution is the broad historical empirical result and its asset-pricing implications, not the algebraic formula alone. Display the published Table I targets. Mention the later reassessment by Cederburg et al. (2020) as motivation for independent evaluation. Allow 1:15.

Likely question: Which extensions were already studied by Moreira and Muir?

## 4. Algorithm (1:30)

Takeaway: lagged, demeaned daily variance determines next month's exposure. Display $RV_t=\sum_d(f_{t,d}-\bar f_t)^2$ and $f^{VM}_{t+1}=c f_{t+1}/RV_t$. State that actual daily observations are used without dividing by $n-1$ or rescaling to 22; then explain the factor-specific historical $c$. Allow 1:30.

Likely question: Why use actual daily counts instead of a fixed 22-day window?

## 5. Data and vintages (1:20)

Takeaway: source definitions and vintages are not interchangeable. Display the factor-source table. FF3 supplies Mkt-RF/SMB/HML, FF5 supplies RMW/CMA, and the standalone file supplies Momentum. FIZ ends December 2024; CIZ-based data begin in 2025 and revise prior history. Point to the committed data folders and the source mapping in `config/sources.yaml`. Allow 1:20.

Likely question: Why not take SMB from the five-factor file?

## 6. Endpoint audit (1:30)

Takeaway: April 2015 explains the common +8 count difference without deletion. Display the published-versus-natural N table. The paper says 1926–2015, not April, so call this count-supported inference, not documentary fact. Allow 1:30.

Likely question: Could an undocumented common exclusion also explain the same counts?

## 7. Table I (1:30)

Takeaway: coefficients are close but not exact after the natural count match. Display reconstructed Table I Panels A/B. State that HC1 is our explicit heteroskedasticity-robust choice, not a named paper convention. Do not equate matching N with exact vintage replication. Allow 1:30.

Likely question: Which factor's reconstructed alpha differs most in relative terms?

## 8. Historical path (1:15)

Takeaway: the long-run path is illustrative and vintage-sensitive. Display Figure 3. Explain that $1 is compounded using Mkt-RF + RF and the managed excess proxy + RF; this is not a directly traded NAV. Allow 1:15.

Likely question: Why does the reconstructed terminal wealth differ from the printed figure?

## 9. Independent test (1:30)

Takeaway: new-sample results are mixed. Display the 2016–2025 factor Sharpe comparison. Market moves from 0.823 to 0.593; Momentum from 0.026 to 0.131. Clarify B1 is retrospective, while B2 freezes its training scalar. Allow 1:30.

Likely question: Which scaling method is usable before observing the test period?

## 10. Uncertainty (1:20)

Takeaway: the estimated Sharpe changes are uncertain. Display the paired bootstrap confidence intervals. HAC uses three lags; the paired circular block bootstrap uses six-month blocks, 1,000 replicates, and a fixed seed. All intervals include zero. Allow 1:20.

Likely question: Does including zero mean the two strategies are equivalent?

## 11. Regimes (1:20)

Takeaway: timing outcomes vary by period. Display `regime_sharpe.png`. Market and Momentum patterns differ across 2016–19, 2020–22, and 2023–25. Each slice has only 36–48 months, so avoid causal or structural-break claims. Allow 1:20.

Likely question: Were those regime periods selected after seeing the results?

## 12. Exposure risk (1:30)

Takeaway: inverse variance creates a meaningful leverage tail. Display the Market exposure path and percentile table. The maximum is 4.26x; 22.5% of months exceed 1.5x. Discuss margin/collateral and emphasize that factor scalar is not gross security exposure. Allow 1:30.

Likely question: What institutional data would be needed to convert the scalar to gross leverage?

## 13. GARCH (1:40)

Takeaway: GARCH improves forecast loss here, not necessarily investment utility. Display QLIKE/MSE and forecast plot. Explain the five-year 1,260-session window, monthly refit, constant mean, Gaussian GARCH(1,1), and 21-session horizon. Allow 1:40.

Likely question: Why is Momentum's GARCH test N 113 rather than 120?

## 14. Caps and costs (1:30)

Takeaway: caps manage the exposure tail but change the strategy's realized risk. Display strategy Sharpe and cost table. Compare M0–M4 and 1.0x/1.5x caps. The assumed bps-times-turnover and Market-only financing are sensitivities, not execution estimates. Allow 1:30.

Likely question: Did we re-normalize capped returns to equal volatility?

## 15. Critical assessment (1:20)

Takeaway: the investment interpretation is limited by vintage, leverage, trading, and inference. Display the issue-assumption-evidence-implication matrix. Recommend point-in-time data, security-level gross exposure/costs, and a reserved holdout. Allow 1:20.

Likely question: Which limitation most affects the headline conclusion?

## 16. Conclusion (1:15)

Takeaway: close-but-not-exact replication, mixed/inconclusive OOS performance, and improved forecast loss without confirmed utility gain. Display three final bullets and invite questions on sample endpoint, horizon scaling, and factor implementation. Allow 1:15.

Likely question: What is the single most valuable next dataset or experiment?