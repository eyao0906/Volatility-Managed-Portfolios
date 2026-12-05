import numpy as np
import pandas as pd

from src.performance_metrics import performance_statistics, spanning_regression
from src.statistical_inference import bootstrap_sharpe_difference


def test_performance_metrics_match_manual_monthly_calculation():
    values = pd.Series([0.01, -0.02, 0.03, 0.00])
    result = performance_statistics(values)
    assert np.isclose(result["average_monthly_excess_return"], values.mean())
    assert np.isclose(result["annualized_volatility"], values.std(ddof=1) * np.sqrt(12))
    wealth = (1 + values).cumprod()
    expected_drawdown = (wealth / wealth.cummax().clip(lower=1) - 1).min()
    assert np.isclose(result["maximum_drawdown"], expected_drawdown)


def test_spanning_regression_recovers_known_linear_relation():
    original = pd.Series(np.linspace(-0.1, 0.1, 60))
    managed = 0.002 + 0.7 * original
    result = spanning_regression(managed, original, hac_maxlags=3)
    assert np.isclose(result["beta"], 0.7)
    assert np.isclose(result["alpha_annual_percent"], 2.4)
    assert result["n"] == 60


def test_block_bootstrap_is_deterministic_for_fixed_seed():
    months = pd.period_range("2016-01", periods=60, freq="M")
    baseline = pd.Series(np.sin(np.arange(60)) / 100, index=months)
    managed = baseline * 1.2 + 0.001
    first = bootstrap_sharpe_difference(managed, baseline, 6, 100, 22)
    second = bootstrap_sharpe_difference(managed, baseline, 6, 100, 22)
    assert first == second