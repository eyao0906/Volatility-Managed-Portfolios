import pandas as pd

from src.replication_figures import build_market_sort_frame


def test_figure_one_sorts_outcome_month_on_previous_month_variance():
    months = pd.period_range("2020-01", periods=4, freq="M")
    returns = pd.DataFrame({"mkt_rf": [0.01, 0.02, 0.03, 0.04]}, index=months)
    variance = pd.DataFrame({"mkt_rf": [0.9, 0.1, 0.2, 0.3]}, index=months)
    result = build_market_sort_frame(returns, variance, "2020-02", "2020-04")
    assert result.loc[pd.Period("2020-02", freq="M"), "previous_month_rv"] == 0.9
    assert result.loc[pd.Period("2020-03", freq="M"), "previous_month_rv"] == 0.1