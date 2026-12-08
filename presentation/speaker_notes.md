# Speaker notes — final presentation

The main talk is planned for 23 minutes 15 seconds. Treat these notes as speaking prompts rather than a script to read aloud. The four appendix frames are for questions.

## 1. Title (0:30)

Open with the financial allocation problem. A fixed equity allocation can become much riskier even when an investor's risk tolerance has not changed. Moreira and Muir offer a strikingly simple response: vary the allocation inversely with recent variance. Our study asks whether that rule remains useful beyond the original historical sample.

## 2. Research question (1:00)

The three experiments are related, but they answer distinct questions. First we recover the historical factor-level evidence. Next we apply exactly the same allocation rule to different outcome dates. Finally, we investigate two targeted modifications suggested by practical weaknesses of the rule. Six equity factors support the first two experiments; Market and Momentum are the extension case studies. We do not claim to replicate all ten Table I factors or the paper's multifactor and equilibrium analysis.

## 3. Why adjust exposure to volatility? (1:30)

Derive the conditional mean-variance solution by differentiating the objective. The optimal unconstrained weight is expected excess return divided by risk aversion times conditional variance. If expected returns increase proportionately with variance, there is no need to vary the allocation. If they do not, the investor may prefer lower exposure after risk rises. The motivation is that short-horizon expected returns are difficult to estimate while volatility exhibits persistence. Inverse variance is a proxy for the optimal rule, not an unconditional optimality theorem.

## 4. Historical motivation (1:00)

Explain the three panels of the reconstructed volatility sort. Sort by the variance available in the preceding month, not by future return. Subsequent standard deviation increases more systematically across groups than average return. The mean/variance plot illustrates the economic motivation rather than an exact conditional forecast. The figure uses the December endpoint, while the main table uses April. It is an approximate reconstruction of selected panels, not an exact reproduction of Figure 1.

## 5. Original rule (2:00)

Explain each component of the realized-variance sum. We subtract the within-month daily mean and sum the squared deviations, retaining monthly variance units. The paper writes 22 observations; we substitute the actual daily count. The outer sum is not a daily sample variance. At month-end compute the weight, then multiply it by the next month's official factor return. The factor-specific constant makes historical managed and unmanaged standard deviations equal. That constant uses the full historical sample retrospectively. A fixed positive scalar affects exposure and return units, not a frictionless Sharpe ratio.

## 6. Data and regressions (1:00)

Identify FF3, FF5 and standalone Momentum. The archived December 2024 FIZ data are not the paper-era vintage. April 2015 yields exactly the published counts by natural factor coverage and lagging, but the paper does not document that exact month. We also retain December as a sensitivity. Explain the spanning regression: alpha measures the managed return not explained by a fixed factor exposure. Panel B adds the other FF3 controls. Our HC1 estimator is a stated convention.

## 7. Historical results (1:45)

Point to the Market and Momentum columns first. The reconstructed annualized alpha is 4.95% versus 4.86% for Market and 12.96% versus 12.51% for Momentum. RMW also has a significant positive Panel A alpha; SMB and CMA are insignificant. Panel B controls for additional factors. All six Panel A signs match and the maximum difference is about 45 basis points annually. The correlation against the author's managed Market returns is 0.99998, and all six exceed 0.99. This supports a close reconstruction of the central method, not exact replication of the original source vintage.

## 8. Subsequent-sample design (1:00)

Move from historical replication to a different sample, 2016–2025. The strategy is unchanged. B1 normalizes using test-period outcomes for descriptive equal-volatility comparison. B2 fixes the historical FIZ scale before applying it to later outcomes; it is the main return and exposure analysis. Since multiplying by a positive constant changes both mean and standard deviation proportionately, the two versions share a standalone Sharpe. We use revised current CIZ history, so this is a pseudo-out-of-sample test, not a real-time replay.

## 9. Subsequent-sample results (1:30)

Market Sharpe falls from 0.823 to 0.593, and its annualized excess return falls from 12.95% to 9.52% without lower realized volatility. Momentum is the only factor whose standalone Sharpe improves, from 0.026 to 0.131. RMW changes little; SMB, HML and CMA are worse. This is the main original empirical observation. The historical benefits do not transfer uniformly, but a point estimate alone cannot establish statistically reliable deterioration.

## 10. Statistical uncertainty (1:30)

Explain the two tests. Spanning alpha tests whether the managed position adds an opportunity beyond a fixed exposure; a standalone Sharpe comparison asks a different question. All six HAC p-values are large. The paired bootstrap preserves shared shocks by resampling both series together in six-month blocks. All six intervals contain zero. This gives no strong evidence of improvement, but it also does not prove equality or a permanent structural break. The test sample has only 120 monthly outcomes.

## 11. Practical limitations (1:30)

The inverse-variance weight is highly sensitive to small variance estimates. In the frozen historical-scale Market test, weights reach 4.26 times exposure, with 22.5% of months above 1.5. Mean absolute target-weight change is 0.708. A high-exposure month can suffer a large negative outcome before the strategy has a chance to react. This can create funding, collateral and liquidity pressure, while scaling a long-short factor return does not reveal underlying gross leverage. The strengths remain transparency and avoidance of explicit return forecasting. The limits motivate a smoother risk estimate and a hard cap.

## 12. GARCH forecast design (2:00)

Explain the conditional variance recursion and the distinction from a single recent-month squared-return sum. Large shocks enter via the ARCH term and previous conditional variance via the GARCH term. Each month fit using the last 1,260 daily observations only; sum the next 21 daily variance forecasts. For scoring, rescale observed monthly RV by 21 divided by the realized daily count. This is a fixed-horizon approximation, not exact calendar-month variance. Compare against lagged RV and AR(1) log RV; the AR model is only a forecasting comparator. Reject unsuitable fits according to convergence and stationarity. Market has 120 accepted months; seven Momentum forecasts reach the persistence boundary, leaving 113 matched months.

## 13. Forecast accuracy (1:15)

QLIKE penalizes the ratio between realized and forecast variance and is minimized at equality. Lower is better. Market QLIKE improves from 0.670 to 0.384 and Momentum from 0.316 to 0.239 against lagged RV. Both paired intervals exclude zero. MSE point estimates improve but their intervals include zero; Market versus AR(1) QLIKE is also inconclusive. The question now is whether these improvements translate into investment performance.

## 14. Five strategy design (1:15)

M0 and M1 are the existing unmanaged and inverse-RV rules. M2 imposes a 1.5 exposure cap; M3 substitutes GARCH forecast variance; M4 combines them. RV and GARCH constants are estimated on common valid earlier outcomes, February 1981 through April 2015, targeting the same unmanaged historical volatility. Caps are not renormalized. This enables a controlled comparison without requiring us to assert that GARCH is optimal. Market uses 120 matched outcomes; Momentum uses 113 for all five strategies.

## 15. Portfolio performance (2:00)

The common-calibrated RV rule reaches 4.89 times exposure; this differs from the earlier 4.26 because the normalization changes. GARCH reduces the maximum to 1.65 and substantially lowers the realized risk. The capped GARCH has observed Sharpe 0.847, close to the unmanaged benchmark 0.823, at lower volatility. However, the confidence interval for the M4 versus M0 difference contains zero, as does M3 versus M1. Momentum's matched Sharpe gain is only 0.009. Do not claim that the capped strategy is the best model in general or that we have identified an optimal leverage cap.

## 16. Costs and further developments (1:30)

Show that the gross Sharpe gains are small relative to the modeled cost sensitivity. M4 falls from 0.847 to 0.797 after assumed 10 bp per absolute weight change and 200 bp annual excess financing. The unmanaged benchmark is gross, so this is illustrative rather than a symmetric net comparison. A real portfolio would need actual pre-trade weight drift and security-level execution costs. Future improvements include a prespecified fallback after invalid forecasts, heavy-tailed or asymmetric GARCH, and a variance floor or inverse-volatility allocation. These are suggestions, not extra experiments.

## 17. Conclusion (1:00)

Return to the research questions. We implement and closely replicate the six-factor historical result. The later sample shows weaker and heterogeneous benefits. The original rule has practical weaknesses associated with leverage and costs. GARCH and caps improve selected risk properties but do not establish better economic performance. The distinction between forecast quality and investment value is the central finding of the extension. End with the conditional conclusion rather than a universal endorsement or rejection of volatility management.

## Backup questions

- **Why April 2015?** It matches all six natural sample counts, but is an inferred endpoint. December sensitivity is available.
- **Why use FIZ and CIZ?** FIZ is the preserved historical reconstruction vintage. Current CIZ is used for later outcomes, introducing revision and construction differences. No point-in-time claim is made.
- **How can positive alpha coexist with lower Sharpe?** Alpha measures the contribution relative to a static factor exposure; Sharpe measures the standalone allocation. A residualized managed position can add an in-sample investment opportunity.
- **Why not use B1 as the investable strategy?** Its calibration uses test outcomes. B2 avoids that use; neither eliminates revised data history.
- **Why is GARCH Momentum N=113?** Seven fits reach or exceed unit persistence. All five strategies are compared on the same 113 outcomes. No continuous cost/drawdown result is presented for the gapped GARCH path.
- **Does the forecast improvement prove higher portfolio utility?** No. QLIKE does not use realized returns or trading costs. Portfolio comparisons and their uncertainty answer a separate question.
- **Are caps and alternative forecasts novel?** The original paper already examines these concerns. Our original contribution is their evaluation in a subsequent sample using a controlled forecasting-versus-portfolio comparison.
- **Can an institution execute these factor strategies?** Aggregate factor returns alone do not reveal underlying gross exposures, financing, borrow and execution costs. Market cost scenarios are illustrative.
- **Where do the figures and numbers come from?** The report's computational-support section maps the results to the existing data and Python scripts. All main numerical tables are drawn from saved research outputs; no additional empirical model was required.
