import numpy as np
import pandas as pd

from src.garch_forecasts import forecast_garch_month, forecast_ar1_log_variance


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