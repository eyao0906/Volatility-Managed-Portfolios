# Paper Methodology

## Source and scope

Methodological authority: Moreira and Muir (2017), “Volatility-Managed Portfolios,” *The Journal of Finance* 72(4), 1611–1644. The supplied published PDF is archived at `VolPortfolios_published.pdf`. The implementation in this phase covers the single-factor monthly strategy in Section I.B, Equation (1)–(2), and the spanning regression in Section I.C, Equation (3). It does not implement extensions.

## Intuition and portfolio formation

A mean-variance investor chooses risk exposure in relation to expected excess return divided by conditional variance. The paper uses prior-month realized variance as a simple proxy for conditional variance: reduce exposure following high recent variance and increase it after low variance. For factor return $f_{t+1}$,

$$f^{\sigma}_{t+1}=\frac{c}{\widehat{\sigma}^2_t(f)}f_{t+1}=\frac{c}{RV_t(f)}f_{t+1}.$$

Here $c$ is a scalar chosen so managed and unmanaged returns have equal unconditional standard deviations. This makes the strategy's average risk comparable to buy-and-hold; the constant does not affect its Sharpe ratio.

## Realized variance: Equation (2)

The paper defines the prior month's proxy as a demeaned sum of daily squared deviations, with 22 daily observations in its notation:

$$RV_t(f)=\sum_{d=1}^{22}\left(f_{t+d}-\frac{1}{22}\sum_{j=1}^{22}f_{t+j}\right)^2.$$

This is not the uncentered sum $\sum f_{t+d}^2$ and is not the conventional unbiased sample variance $\sum(f-\bar f)^2/(n-1)$. The primary implementation, `paper_demeaned_sum`, uses the daily observations actually present in each calendar month, subtracts that month's observed daily mean, and sums squared deviations without dividing by the count and without scaling to 22. Thus months with different trading-day counts are handled using their actual $n_t$ and mean denominator $n_t$; no fabricated daily observations or calendar-day rescaling are introduced. A month with fewer than two valid observations is invalid. The output retains the observed count and missingness status. `uncentered_sum` and `sample_variance` are explicitly named sensitivities only.

The paper does not spell out a missing-day rule or how to reconcile its fixed 22-observation notation with varying realized trading calendars. The actual-observation rule is the least transformative interpretation and is reported as an implementation convention, not a quotation from the paper. A future exact replication should investigate whether original author code used a fixed window or a 22-day denominator.

## Timing and normalization

The variance measured from daily returns dated in month $t$ is shifted exactly one month and applied only to the monthly factor return in $t+1$. The annualized sample in the reproduction configuration is January 1926–December 2015, matching the paper's stated table period. For each factor independently, define $u_{t+1}=f_{t+1}/RV_t$ and choose

$$c=\frac{SD(f_{t+1})}{SD(u_{t+1})}$$

over matched valid observations in the configured paper sample. Sample standard deviation uses $n-1$ degrees of freedom for both series; because the same observations are used, the convention cancels in their ratio. The full-sample scalar is only for historical replication. It is not a real-time implementable estimate and can change if the historical sample endpoint changes; the lagged inverse-variance component itself is determined only by prior daily data.

## Daily and monthly data

French factor files report percentage-point simple returns. Raw ZIP bytes are retained unchanged; processing divides values by 100 exactly once to decimal simple returns. They are never converted to log returns. Daily returns are grouped by calendar month for variance. Independently published monthly factor returns remain the outcome series; compounded daily returns are a diagnostic only. Daily and monthly factor series can differ because of portfolio construction, return treatment, and (for excess returns) risk-free aggregation.

The project takes Mkt-RF, SMB, HML, and RF from the French three-factor files; RMW and CMA only from the five-factor files; and momentum from its own file. Five-factor SMB is not substituted for the original three-factor SMB because the two SMB constructions differ.

## Empirical regression

Section I.C, Equation (3), estimates the monthly time-series spanning regression

$$f^{\sigma}_{t}=\alpha+\beta f_t+\epsilon_t.$$

The annualized alpha in Table I is the monthly intercept multiplied by 12 and reported in percent per year. Table I describes standard errors as heteroskedasticity-adjusted; the precheck uses OLS with HC1 heteroskedasticity-robust covariance and does not add a HAC correction. The paper's Table I Panel A reference values and counts are configuration targets only; observations are never trimmed to force agreement.

## Paper conventions and unresolved details

- Factor samples: Mkt-RF, SMB, HML, and momentum are stated as 1926–2015; RMW and CMA as 1963–2015. Published Panel A counts are 1,065 for the first three factors, 1,060 for momentum, and 621 for RMW/CMA.
- The paper says it uses the original Fama-French three factors for Mkt-RF/SMB/HML, five-factor profitability and investment, and the standalone Mom series. It also names additional Hou-Xue-Zhang and other data not acquired in this phase.
- The paper states the 22-day demeaned estimator, inverse variance, same unconditional standard deviation, monthly rebalancing, and heteroskedasticity-adjusted errors. It does not specify the exact treatment of short/missing daily months or the HC covariance variant.
- Current French data switched from CRSP FIZ to CIZ beginning January 2025; French documents that monthly returns differ in how dividends are reinvested. Historical and current vintages are therefore never spliced.
- The December 2024 FIZ archive is a post-publication historical vintage, not the exact vintage used in the paper. A daily FIZ snapshot frozen near 2015 is not assumed to exist. Any claim of exact vintage replication remains pending.

## Figures

Figure 1 sorts subsequent monthly outcomes on prior-month volatility; Figure 2 plots monthly volatility by factor and marks recessions; Figure 3 compares cumulative performance and drawdowns. Phase 1 generates realized-variance time series for market and momentum. Reconstructing the paper figures requires additional source series (including recession dates) and is deferred rather than approximated without those inputs.