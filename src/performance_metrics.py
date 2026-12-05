"""Performance and HAC spanning statistics for monthly factor returns."""

import numpy as np
import pandas as pd
import statsmodels.api as sm


def performance_statistics(returns, exposure=None):
    returns = pd.Series(returns, dtype=float).dropna()
    if returns.empty:
        raise ValueError("Cannot summarize an empty return series")
    monthly_mean = returns.mean()
    monthly_sd = returns.std(ddof=1)
    wealth = (1 + returns).cumprod()
    if (wealth <= 0).any():
        max_drawdown = np.nan
        drawdown_status = "wealth_nonpositive_under_simple_compounding"
    else:
        peak = wealth.cummax().clip(lower=1.0)
        max_drawdown = float((wealth / peak - 1).min())
        drawdown_status = "valid_simple_compounded_excess_return_wealth"
    result = {
        "n": len(returns), "average_monthly_excess_return": monthly_mean,
        "annualized_arithmetic_excess_return": monthly_mean * 12,
        "annualized_volatility": monthly_sd * np.sqrt(12),
        "annualized_sharpe": monthly_mean / monthly_sd * np.sqrt(12) if monthly_sd > 0 else np.nan,
        "maximum_drawdown": max_drawdown, "wealth_convention": drawdown_status,
    }
    if exposure is not None:
        weights = pd.Series(exposure, dtype=float).reindex(returns.index).dropna()
        changes = weights.diff().abs()
        if len(changes):
            changes.iloc[0] = abs(weights.iloc[0])
        result.update({
            "maximum_exposure": weights.max() if len(weights) else np.nan,
            "average_exposure": weights.mean() if len(weights) else np.nan,
            "exposure_p90": weights.quantile(0.90) if len(weights) else np.nan,
            "exposure_p99": weights.quantile(0.99) if len(weights) else np.nan,
            "frequency_exposure_over_1": (weights > 1).mean() if len(weights) else np.nan,
            "frequency_exposure_over_1_5": (weights > 1.5).mean() if len(weights) else np.nan,
            "average_absolute_monthly_turnover": changes.mean() if len(changes) else np.nan,
            "total_absolute_monthly_turnover": changes.sum() if len(changes) else np.nan,
        })
    return result


def spanning_regression(managed, original, hac_maxlags=3):
    aligned = pd.concat([pd.Series(managed, name="managed"), pd.Series(original, name="original")], axis=1).dropna()
    if len(aligned) <= hac_maxlags + 2:
        raise ValueError("Too few aligned observations for requested HAC lag")
    fit = sm.OLS(aligned.managed, sm.add_constant(aligned.original)).fit(
        cov_type="HAC", cov_kwds={"maxlags": hac_maxlags})
    return {
        "n": int(fit.nobs), "alpha_monthly": float(fit.params.iloc[0]),
        "alpha_annual_percent": float(fit.params.iloc[0] * 1200),
        "alpha_se_annual_percent": float(fit.bse.iloc[0] * 1200),
        "alpha_t": float(fit.tvalues.iloc[0]), "alpha_p": float(fit.pvalues.iloc[0]),
        "beta": float(fit.params.iloc[1]), "beta_se": float(fit.bse.iloc[1]),
        "r_squared": float(fit.rsquared), "hac_maxlags": hac_maxlags,
    }