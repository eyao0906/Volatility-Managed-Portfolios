"""Leverage-constrained versions of original and forecast-managed returns."""

import numpy as np
import pandas as pd


def cap_long_exposure(weights, maximum):
    if maximum <= 0:
        raise ValueError("maximum exposure must be positive")
    values = pd.Series(weights, dtype=float)
    return values.clip(lower=0, upper=maximum)


def inverse_variance_weights(realized_variance, scale):
    variance = pd.Series(realized_variance, dtype=float)
    values = variance.to_numpy(dtype=float)
    return pd.Series(np.divide(scale, values, out=np.full(len(values), np.nan),
                               where=np.isfinite(values) & (values > 0)), index=variance.index)


def common_valid_mask(original_returns, weight_series):
    original = pd.Series(original_returns, dtype=float)
    mask = np.isfinite(original.to_numpy(dtype=float))
    for weights in weight_series.values():
        aligned = pd.Series(weights, dtype=float).reindex(original.index).to_numpy(dtype=float)
        mask &= np.isfinite(aligned)
    return pd.Series(mask, index=original.index)


def strategy_return(original_returns, weights):
    original = pd.Series(original_returns, dtype=float)
    weight_series = pd.Series(weights, dtype=float).reindex(original.index)
    result = original * weight_series
    if np.isinf(result).any():
        raise ValueError("Strategy returns contain infinite values")
    return result