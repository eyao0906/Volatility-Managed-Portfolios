"""Performance and HAC spanning statistics for monthly factor returns."""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm


def performance_statistics(returns, exposure=None):
    returns = pd.Series(returns, dtype=float).dropna()
    if returns.empty:
        raise ValueError("Cannot summarize an empty return series")
    monthly_mean = returns.mean()
    monthly_sd = returns.std(ddof=1)
    is_contiguous_monthly = True
    calendar_months = len(returns)
    if isinstance(returns.index, pd.PeriodIndex) and returns.index.freqstr == "M":
        expected_months = pd.period_range(returns.index.min(), returns.index.max(), freq="M")
        calendar_months = len(expected_months)
        is_contiguous_monthly = returns.index.equals(expected_months)
    if not is_contiguous_monthly:
        max_drawdown = np.nan
        drawdown_status = "not_computed_nonconsecutive_months_excluded"
    else:
        wealth = (1 + returns).cumprod()
        if (wealth <= 0).any():
            max_drawdown = np.nan
            drawdown_status = "wealth_nonpositive_under_simple_compounding"
        else:
            peak = wealth.cummax().clip(lower=1.0)
            max_drawdown = float((wealth / peak - 1).min())
            drawdown_status = "valid_simple_compounded_excess_return_wealth"
    result = {
        "n": len(returns), "calendar_months": calendar_months,
        "missing_months_within_sample_span": calendar_months - len(returns),
        "average_monthly_excess_return": monthly_mean,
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
    aligned = pd.concat([pd.Series(managed, name="managed"), pd.Series(original, name="original")], axis=1)
    if isinstance(aligned.index, pd.PeriodIndex) and aligned.index.freqstr == "M" and len(aligned):
        calendar = pd.period_range(aligned.index.min(), aligned.index.max(), freq="M")
        aligned = aligned.reindex(calendar)
    valid = np.isfinite(aligned.to_numpy(dtype=float)).all(axis=1)
    observed = aligned.loc[valid]
    if len(observed) <= hac_maxlags + 2:
        raise ValueError("Too few aligned observations for requested HAC lag")
    design = sm.add_constant(observed.original, has_constant="add").to_numpy(dtype=float)
    outcome = observed.managed.to_numpy(dtype=float)
    coefficients, _, _, _ = np.linalg.lstsq(design, outcome, rcond=None)
    residuals = outcome - design @ coefficients
    score_grid = np.zeros((len(aligned), design.shape[1]))
    score_grid[valid] = design * residuals[:, None]
    meat = score_grid.T @ score_grid
    for lag in range(1, min(hac_maxlags, len(aligned) - 1) + 1):
        weight = 1 - lag / (hac_maxlags + 1)
        cross = score_grid[lag:].T @ score_grid[:-lag]
        meat += weight * (cross + cross.T)
    bread = np.linalg.inv(design.T @ design)
    covariance = len(observed) / (len(observed) - design.shape[1]) * bread @ meat @ bread
    standard_errors = np.sqrt(np.diag(covariance))
    t_statistics = coefficients / standard_errors
    p_values = 2 * norm.sf(np.abs(t_statistics))
    total_sum_squares = np.sum((outcome - outcome.mean()) ** 2)
    r_squared = 1 - np.sum(residuals**2) / total_sum_squares
    return {
        "n": len(observed), "calendar_months": len(aligned),
        "alpha_monthly": float(coefficients[0]),
        "alpha_annual_percent": float(coefficients[0] * 1200),
        "alpha_se_annual_percent": float(standard_errors[0] * 1200),
        "alpha_t": float(t_statistics[0]), "alpha_p": float(p_values[0]),
        "beta": float(coefficients[1]), "beta_se": float(standard_errors[1]),
        "r_squared": float(r_squared), "hac_maxlags_calendar_months": hac_maxlags,
    }