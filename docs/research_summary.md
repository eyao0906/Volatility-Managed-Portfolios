# Research Summary

The original paper's April 2015 endpoint is inferred, not explicitly documented in the supplied text; it exactly reproduces Table I Panel A N counts under natural factor starts and the one-month lag. Reconstructed Panel A and B alphas are close but not exact on the December 2024 FIZ vintage. Full coefficient and HC1 details are in `results/replication_final/`.

The independent 2016–2025 current-vintage experiment shows mixed, statistically inconclusive results. Market's frozen-scale managed Sharpe is 0.593 versus 0.823 unmanaged; Momentum is 0.131 versus 0.026. All six paired six-month bootstrap intervals contain zero. Market exposure reaches 4.26x before capping, illustrating institutional leverage risk.

Gaussian GARCH(1,1) improves held-out QLIKE and MSE relative to lagged RV and AR(1) log RV in the Market and Momentum series. Strategy Sharpe improvements are not consistent or statistically distinguishable from zero. The project is a transparent research foundation, not a validated point-in-time trading simulation. See the sign-off ledger before using any result as a confirmed claim.