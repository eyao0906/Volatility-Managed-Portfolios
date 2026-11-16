import numpy as np
import pandas as pd

from src.realized_variance import compute_monthly_realized_variance


def test_paper_estimator_is_demeaned_sum_without_day_scaling():
    dates = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"])
    daily = pd.DataFrame({"Mkt-RF": [0.01, 0.02, 0.00]}, index=dates)
    result = compute_monthly_realized_variance(daily).iloc[0]
    expected = ((0.01 - 0.01) ** 2 + (0.02 - 0.01) ** 2 + (0.00 - 0.01) ** 2)
    assert np.isclose(result["realized_variance"], expected)
    assert result["n_daily"] == 3


def test_named_alternatives_are_distinct():
    daily = pd.DataFrame({"factor": [0.01, 0.02]}, index=pd.to_datetime(["2020-01-02", "2020-01-03"]))
    paper = compute_monthly_realized_variance(daily).iloc[0]["realized_variance"]
    uncentered = compute_monthly_realized_variance(daily, "uncentered_sum").iloc[0]["realized_variance"]
    sample = compute_monthly_realized_variance(daily, "sample_variance").iloc[0]["realized_variance"]
    assert np.isclose(paper, 0.00005)
    assert np.isclose(uncentered, 0.0005)
    assert np.isclose(sample, 0.00005)


def test_missing_daily_values_are_reported_not_imputed():
    daily = pd.DataFrame({"factor": [0.01, np.nan, 0.00]}, index=pd.date_range("2020-01-01", periods=3))
    result = compute_monthly_realized_variance(daily).iloc[0]
    assert result["n_daily"] == 2
    assert result["data_completeness_status"] == "contains_missing_values"