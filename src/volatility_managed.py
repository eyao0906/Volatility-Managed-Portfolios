"""Original Moreira-Muir inverse-realized-variance strategy."""

import numpy as np
import pandas as pd


def construct_volatility_managed_returns(monthly_returns, realized_variance, data_vintage,
                                         sample_start=None, sample_end=None):
    """Apply prior-month inverse variance and factor-specific SD normalization.

    Inputs are wide DataFrames with monthly PeriodIndex rows and decimal simple
    returns (monthly_returns) or decimal-squared variance (realized_variance).
    """
    for name, frame in (("monthly_returns", monthly_returns), ("realized_variance", realized_variance)):
        if not isinstance(frame.index, pd.PeriodIndex) or frame.index.freqstr != "M":
            raise TypeError(f"{name} must have a monthly PeriodIndex")
        if frame.index.has_duplicates:
            raise ValueError(f"{name} contains duplicate months")
    factors = [factor for factor in monthly_returns.columns if factor in realized_variance.columns]
    if not factors:
        raise ValueError("Monthly returns and realized variance have no common factors")
    sample_start = pd.Period(sample_start, freq="M") if sample_start else None
    sample_end = pd.Period(sample_end, freq="M") if sample_end else None
    rows, constants = [], []

    for factor in factors:
        returns = monthly_returns[factor].sort_index()
        variance = realized_variance[factor].sort_index()
        previous_variance = variance.reindex(returns.index - 1).to_numpy(dtype=float)
        original = returns.to_numpy(dtype=float)
        valid_variance = np.isfinite(previous_variance) & (previous_variance > 0)
        unnormalized = np.divide(original, previous_variance, out=np.full_like(original, np.nan), where=valid_variance)
        in_sample = np.ones(len(returns), dtype=bool)
        if sample_start is not None:
            in_sample &= returns.index >= sample_start
        if sample_end is not None:
            in_sample &= returns.index <= sample_end
        normalization_mask = in_sample & np.isfinite(original) & np.isfinite(unnormalized)
        if normalization_mask.sum() < 2:
            scale = np.nan
        else:
            original_sd = np.std(original[normalization_mask], ddof=1)
            unnormalized_sd = np.std(unnormalized[normalization_mask], ddof=1)
            scale = original_sd / unnormalized_sd if unnormalized_sd > 0 else np.nan
        constants.append({
            "factor": factor, "data_vintage": data_vintage,
            "normalization_constant": scale,
            "normalization_n": int(normalization_mask.sum()),
            "normalization_start": str(returns.index[normalization_mask][0]) if normalization_mask.any() else None,
            "normalization_end": str(returns.index[normalization_mask][-1]) if normalization_mask.any() else None,
        })
        normalized_weight = np.divide(scale, previous_variance, out=np.full_like(original, np.nan), where=valid_variance) if np.isfinite(scale) else np.full_like(original, np.nan)
        unmanaged_weight = np.divide(1.0, previous_variance, out=np.full_like(original, np.nan), where=valid_variance)
        managed = normalized_weight * original
        for month, ret, rv, unnorm_weight, weight, managed_return in zip(
                returns.index, original, previous_variance, unmanaged_weight, normalized_weight, managed):
            valid = np.isfinite(ret) and np.isfinite(rv) and rv > 0 and np.isfinite(managed_return)
            rows.append({
                "date": month.to_timestamp("M"), "factor": factor,
                "original_monthly_return": ret,
                "previous_month_realized_variance": rv,
                "unnormalized_inverse_variance_weight": unnorm_weight,
                "normalization_constant": scale,
                "normalized_managed_weight": weight,
                "volatility_managed_return": managed_return,
                "data_vintage": data_vintage, "valid": bool(valid),
                "exclusion_reason": None if valid else "missing_return_or_nonpositive_or_missing_lagged_variance",
            })
    return pd.DataFrame(rows), pd.DataFrame(constants)