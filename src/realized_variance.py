"""Monthly realized variance estimators for factor daily returns."""

import numpy as np
import pandas as pd

SPECIFICATIONS = {"paper_demeaned_sum", "uncentered_sum", "sample_variance"}


def compute_monthly_realized_variance(daily_returns, specification="paper_demeaned_sum", min_observations=2):
    """Compute monthly realized variance for wide daily decimal simple returns.

    The paper estimator is the sum of squared deviations from that month's
    daily-return mean. It uses all observed daily records without scaling to 22
    observations or dividing by the observation count.
    """
    if specification not in SPECIFICATIONS:
        raise ValueError(f"Unknown variance specification: {specification}")
    if not isinstance(daily_returns.index, pd.DatetimeIndex):
        raise TypeError("daily_returns must have a DatetimeIndex")
    if daily_returns.index.has_duplicates:
        raise ValueError("daily_returns contains duplicate dates")
    if min_observations < 2:
        raise ValueError("min_observations must be at least 2")

    records = []
    month_groups = daily_returns.sort_index().groupby(daily_returns.index.to_period("M"))
    for month, values in month_groups:
        for factor in values.columns:
            source = values[factor]
            observed = pd.to_numeric(source, errors="coerce").dropna()
            n_observations = len(observed)
            mean_return = observed.mean() if n_observations else np.nan
            demeaned_sum = ((observed - mean_return) ** 2).sum() if n_observations else np.nan
            if n_observations < min_observations:
                realized_variance, status = np.nan, "insufficient_daily_observations"
            elif specification == "paper_demeaned_sum":
                realized_variance = demeaned_sum
                status = "valid" if n_observations == len(source) else "contains_missing_values"
            elif specification == "uncentered_sum":
                realized_variance = (observed ** 2).sum()
                status = "alternative_valid" if n_observations == len(source) else "alternative_contains_missing_values"
            else:
                realized_variance = demeaned_sum / (n_observations - 1)
                status = "alternative_valid" if n_observations == len(source) else "alternative_contains_missing_values"
            records.append({
                "date": month.to_timestamp("M"), "factor": factor,
                "n_daily": n_observations, "daily_mean": mean_return,
                "sum_squared_demeaned": demeaned_sum,
                "realized_variance": realized_variance,
                "realized_volatility": np.sqrt(realized_variance) if pd.notna(realized_variance) and realized_variance >= 0 else np.nan,
                "specification": specification, "data_completeness_status": status,
            })
    return pd.DataFrame.from_records(records)