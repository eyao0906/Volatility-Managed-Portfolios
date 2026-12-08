import numpy as np
import pandas as pd

from src.garch_forecasts import forecast_garch_month, forecast_ar1_log_variance
from src.run_extensions import _forecast_scores, _test_outcomes


def test_garch_forecast_uses_only_daily_observations_through_decision_month():
    rng = np.random.default_rng(974)
    dates = pd.bdate_range("2014-01-01", "2016-03-31")
    returns = pd.Series(rng.normal(0, 0.01, len(dates)), index=dates)
    first = forecast_garch_month(returns, "2016-01", len(returns.loc[:"2016-01-31"]), 21)
    altered = returns.copy()
    altered.loc[altered.index > "2016-01-31"] = 5
    second = forecast_garch_month(altered, "2016-01", len(returns.loc[:"2016-01-31"]), 21)
    assert first["status"] == second["status"]
    assert np.isclose(first["forecast_variance_21d"], second["forecast_variance_21d"])
    assert np.isclose(first["alpha1"], second["alpha1"])
    assert np.isclose(first["beta1"], second["beta1"])
    assert 0 <= first["standardized_residual_arch_lm_p"] <= 1
    assert 0 <= first["standardized_residual_jarque_bera_p"] <= 1


def test_ar1_log_variance_returns_positive_bias_corrected_forecast():
    months = pd.period_range("2000-01", periods=60, freq="M")
    variance = pd.Series(np.exp(np.linspace(-8, -5, len(months))), index=months)
    forecast = forecast_ar1_log_variance(variance, months[-1])
    assert forecast["forecast_variance_21d"] > 0
    assert forecast["bias_correction"] == "exp(mu + residual_variance / 2)"


def test_forecast_loss_comparison_uses_explicit_common_month_intersection():
    rows = []
    for method, forecasts in (("lagged_realized_variance", [1.0, 1.0]),
                              ("AR1_log_realized_variance", [1.2, 1.2]),
                              ("Gaussian_GARCH11", [np.nan, 0.9])):
        for month, forecast in zip(pd.period_range("2016-01", periods=2, freq="M"), forecasts):
            rows.append({"factor": "mkt_rf", "forecast_method": method, "outcome_month": month,
                         "forecast_variance_21d": forecast, "target_variance_21d": 1.1})
    result = _forecast_scores(pd.DataFrame(rows))
    common = result[result.sample_design == "common_all_forecasts"]
    assert set(common.n) == {1}
    assert set(common.excluded_test_months) == {"2016-01"}


def test_forecast_outcome_window_excludes_training_observations():
    months = pd.PeriodIndex(["2015-12", "2016-01", "2025-12", "2026-01"], freq="M")
    frame = pd.DataFrame({"outcome_month": months, "forecast": [1, 2, 3, 4]})
    selected = _test_outcomes(frame, "2016-01", "2025-12")
    assert selected.forecast.tolist() == [2, 3]