"""Paired circular moving-block bootstrap for monthly Sharpe differences."""

import numpy as np
import pandas as pd


def _annualized_sharpe(values):
    deviation = np.std(values, ddof=1)
    return np.mean(values) / deviation * np.sqrt(12) if deviation > 0 else np.nan


def bootstrap_sharpe_difference(managed, unmanaged, block_length=6, replicates=1000, seed=9742017):
    aligned = pd.concat([pd.Series(managed), pd.Series(unmanaged)], axis=1).dropna()
    managed_values = aligned.iloc[:, 0].to_numpy(dtype=float)
    unmanaged_values = aligned.iloc[:, 1].to_numpy(dtype=float)
    count = len(aligned)
    if count < block_length * 2:
        raise ValueError("At least two bootstrap blocks are required")
    random = np.random.default_rng(seed)
    differences = np.empty(replicates)
    blocks_needed = int(np.ceil(count / block_length))
    offsets = np.arange(block_length)
    for replicate in range(replicates):
        starts = random.integers(0, count, size=blocks_needed)
        indices = np.concatenate([(start + offsets) % count for start in starts])[:count]
        differences[replicate] = _annualized_sharpe(managed_values[indices]) - _annualized_sharpe(unmanaged_values[indices])
    point = _annualized_sharpe(managed_values) - _annualized_sharpe(unmanaged_values)
    return {
        "sharpe_difference_managed_minus_unmanaged": point,
        "bootstrap_ci_2_5_percent": float(np.nanquantile(differences, 0.025)),
        "bootstrap_ci_97_5_percent": float(np.nanquantile(differences, 0.975)),
        "bootstrap_probability_difference_le_zero": float(np.mean(differences <= 0)),
        "bootstrap_replicates": replicates, "block_length_months": block_length,
        "n": count, "method": "paired circular moving-block bootstrap",
    }