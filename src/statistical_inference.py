"""Paired circular moving-block bootstrap for monthly Sharpe differences."""

import numpy as np
import pandas as pd


def _annualized_sharpe(values):
    deviation = np.std(values, ddof=1)
    return np.mean(values) / deviation * np.sqrt(12) if deviation > 0 else np.nan


def bootstrap_sharpe_difference(managed, unmanaged, block_length=6, replicates=1000, seed=9742017):
    aligned = pd.concat([pd.Series(managed), pd.Series(unmanaged)], axis=1)
    valid = np.isfinite(aligned.to_numpy(dtype=float)).all(axis=1)
    managed_values = aligned.iloc[:, 0].to_numpy(dtype=float)
    unmanaged_values = aligned.iloc[:, 1].to_numpy(dtype=float)
    count = int(valid.sum())
    calendar_count = len(aligned)
    if count < block_length * 2:
        raise ValueError("At least two bootstrap blocks are required")
    random = np.random.default_rng(seed)
    differences = np.empty(replicates)
    blocks_needed = int(np.ceil(calendar_count / block_length))
    offsets = np.arange(block_length)
    for replicate in range(replicates):
        starts = random.integers(0, calendar_count, size=blocks_needed)
        indices = np.concatenate([(start + offsets) % calendar_count for start in starts])[:calendar_count]
        indices = indices[valid[indices]]
        differences[replicate] = _annualized_sharpe(managed_values[indices]) - _annualized_sharpe(unmanaged_values[indices])
    point = _annualized_sharpe(managed_values[valid]) - _annualized_sharpe(unmanaged_values[valid])
    return {
        "sharpe_difference_managed_minus_unmanaged": point,
        "bootstrap_ci_2_5_percent": float(np.nanquantile(differences, 0.025)),
        "bootstrap_ci_97_5_percent": float(np.nanquantile(differences, 0.975)),
        "bootstrap_probability_difference_le_zero": float(np.mean(differences <= 0)),
        "bootstrap_replicates": replicates, "block_length_months": block_length,
        "n": count, "calendar_months": calendar_count,
        "method": "paired circular calendar-time moving-block bootstrap; missing months retained as gaps",
    }


def bootstrap_forecast_loss_difference(forecast_a, forecast_b, realized, block_length=6, replicates=1000, seed=9742017):
    aligned = pd.concat([pd.Series(forecast_a), pd.Series(forecast_b), pd.Series(realized)], axis=1)
    values = aligned.to_numpy(dtype=float)
    valid = np.isfinite(values).all(axis=1) & (values > 0).all(axis=1)
    forecast_a_values = values[:, 0]
    forecast_b_values = values[:, 1]
    realized_values = values[:, 2]
    count = int(valid.sum())
    calendar_count = len(aligned)
    if count < block_length * 2:
        raise ValueError("At least two bootstrap blocks are required")

    def losses(forecast):
        ratio = realized_values / forecast
        qlike = ratio - np.log(ratio) - 1
        mse = (forecast - realized_values) ** 2
        return qlike, mse

    qlike_a, mse_a = losses(forecast_a_values)
    qlike_b, mse_b = losses(forecast_b_values)
    qlike_difference = qlike_a - qlike_b
    mse_difference = mse_a - mse_b
    random = np.random.default_rng(seed)
    blocks_needed = int(np.ceil(calendar_count / block_length))
    offsets = np.arange(block_length)
    qlike_samples = np.empty(replicates)
    mse_samples = np.empty(replicates)
    for replicate in range(replicates):
        starts = random.integers(0, calendar_count, size=blocks_needed)
        indices = np.concatenate([(start + offsets) % calendar_count for start in starts])[:calendar_count]
        indices = indices[valid[indices]]
        qlike_samples[replicate] = qlike_difference[indices].mean()
        mse_samples[replicate] = mse_difference[indices].mean()
    return {
        "n_common": count, "calendar_months": calendar_count,
        "mean_qlike_difference_a_minus_b": float(qlike_difference[valid].mean()),
        "qlike_ci_2_5_percent": float(np.quantile(qlike_samples, 0.025)),
        "qlike_ci_97_5_percent": float(np.quantile(qlike_samples, 0.975)),
        "probability_qlike_a_better": float(np.mean(qlike_samples < 0)),
        "mean_mse_difference_a_minus_b": float(mse_difference[valid].mean()),
        "mse_ci_2_5_percent": float(np.quantile(mse_samples, 0.025)),
        "mse_ci_97_5_percent": float(np.quantile(mse_samples, 0.975)),
        "probability_mse_a_better": float(np.mean(mse_samples < 0)),
        "bootstrap_replicates": replicates, "block_length_months": block_length,
        "method": "paired circular calendar-time moving-block bootstrap of monthly loss differences; missing months retained as gaps",
    }