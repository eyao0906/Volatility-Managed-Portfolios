import numpy as np
import pandas as pd

from src.performance_metrics import performance_statistics, spanning_regression
from src.statistical_inference import bootstrap_forecast_loss_difference, bootstrap_sharpe_difference


def test_performance_metrics_match_manual_monthly_calculation():
    values = pd.Series([0.01, -0.02, 0.03, 0.00])
    result = performance_statistics(values)
    assert np.isclose(result["average_monthly_excess_return"], values.mean())
    assert np.isclose(result["annualized_volatility"], values.std(ddof=1) * np.sqrt(12))
    wealth = (1 + values).cumprod()
    expected_drawdown = (wealth / wealth.cummax().clip(lower=1) - 1).min()
    assert np.isclose(result["maximum_drawdown"], expected_drawdown)


def test_drawdown_is_not_compounded_across_missing_calendar_months():
    months = pd.PeriodIndex(["2020-01", "2020-02", "2020-04"], freq="M")
    result = performance_statistics(pd.Series([0.01, -0.02, 0.03], index=months))
    assert np.isnan(result["maximum_drawdown"])
    assert result["wealth_convention"] == "not_computed_nonconsecutive_months_excluded"
    assert result["calendar_months"] == 4
    assert result["missing_months_within_sample_span"] == 1


def test_spanning_regression_recovers_known_linear_relation():
    original = pd.Series(np.linspace(-0.1, 0.1, 60))
    managed = 0.002 + 0.7 * original
    result = spanning_regression(managed, original, hac_maxlags=3)
    assert np.isclose(result["beta"], 0.7)
    assert np.isclose(result["alpha_annual_percent"], 2.4)
    assert result["n"] == 60


def test_hac_regression_preserves_calendar_gaps_in_newey_west_lags():
    months = pd.period_range("2020-01", periods=5, freq="M")
    original = pd.Series([0.01, 0.02, 0.03, 0.04, 0.05], index=months)
    managed = pd.Series([0.02, np.nan, 0.01, 0.05, 0.06], index=months)
    result = spanning_regression(managed, original, hac_maxlags=1)
    valid = np.array([True, False, True, True, True])
    design = np.column_stack([np.ones(4), original.to_numpy()[valid]])
    values = managed.to_numpy()[valid]
    coefficients, _, _, _ = np.linalg.lstsq(design, values, rcond=None)
    residuals = values - design @ coefficients
    score_grid = np.zeros((5, 2))
    score_grid[valid] = design * residuals[:, None]
    meat = score_grid.T @ score_grid
    cross = score_grid[1:].T @ score_grid[:-1]
    meat += 0.5 * (cross + cross.T)
    bread = np.linalg.inv(design.T @ design)
    covariance = 4 / (4 - 2) * bread @ meat @ bread
    expected_se = np.sqrt(covariance[0, 0]) * 1200
    assert result["n"] == 4
    assert result["calendar_months"] == 5
    assert np.isclose(result["alpha_se_annual_percent"], expected_se)


def test_block_bootstrap_is_deterministic_for_fixed_seed():
    months = pd.period_range("2016-01", periods=60, freq="M")
    baseline = pd.Series(np.sin(np.arange(60)) / 100, index=months)
    managed = baseline * 1.2 + 0.001
    first = bootstrap_sharpe_difference(managed, baseline, 6, 100, 22)
    second = bootstrap_sharpe_difference(managed, baseline, 6, 100, 22)
    assert first == second


def test_paired_forecast_loss_bootstrap_is_deterministic_and_matched():
    months = pd.period_range("2016-01", periods=60, freq="M")
    realized = pd.Series(np.linspace(0.001, 0.003, 60), index=months)
    better = realized * 1.05
    worse = realized * 2.0
    first = bootstrap_forecast_loss_difference(better, worse, realized, 6, 100, 12)
    second = bootstrap_forecast_loss_difference(better, worse, realized, 6, 100, 12)
    assert first == second
    assert first["n_common"] == 60
    assert first["mean_qlike_difference_a_minus_b"] < 0


def test_paired_bootstraps_keep_calendar_gaps_in_resampling_blocks():
    months = pd.period_range("2016-01", periods=60, freq="M")
    baseline = pd.Series(np.sin(np.arange(60)) / 100, index=months)
    managed = baseline * 1.2 + 0.001
    managed.loc[pd.Period("2018-03", freq="M")] = np.nan
    sharpe_result = bootstrap_sharpe_difference(managed, baseline, 6, 100, 4)
    forecast_a = baseline.abs() + 0.1
    forecast_a.loc[pd.Period("2018-03", freq="M")] = np.nan
    forecast_result = bootstrap_forecast_loss_difference(forecast_a, baseline.abs() + 0.1,
                                                         baseline.abs() + 0.2, 6, 100, 4)
    assert sharpe_result["n"] == 59
    assert sharpe_result["calendar_months"] == 60
    assert forecast_result["n_common"] == 59
    assert forecast_result["calendar_months"] == 60