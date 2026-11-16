import numpy as np
import pandas as pd

from src.volatility_managed import construct_volatility_managed_returns


def _inputs():
    months = pd.period_range("2020-01", periods=5, freq="M")
    returns = pd.DataFrame({"factor": [0.01, -0.02, 0.03, 0.01, -0.01]}, index=months)
    variance = pd.DataFrame({"factor": [0.001, 0.002, 0.001, 0.004, 0.002]}, index=months)
    return returns, variance


def test_prior_month_variance_sets_current_weight_and_normalizes_sd():
    returns, variance = _inputs()
    managed, constants = construct_volatility_managed_returns(returns, variance, "test", "2020-02", "2020-05")
    first = managed.loc[managed["date"] == pd.Timestamp("2020-02-29")].iloc[0]
    assert first["previous_month_realized_variance"] == variance.iloc[0, 0]
    sample = managed[managed["date"].between("2020-02-29", "2020-05-31") & managed["valid"]]
    assert np.isclose(sample["volatility_managed_return"].std(ddof=1), sample["original_monthly_return"].std(ddof=1))
    assert len(constants) == 1


def test_future_returns_do_not_change_earlier_weights():
    returns, variance = _inputs()
    before, _ = construct_volatility_managed_returns(returns, variance, "test")
    returns.iloc[-1, 0] = 99
    after, _ = construct_volatility_managed_returns(returns, variance, "test")
    early = before.loc[before["date"] < "2020-05-31", "unnormalized_inverse_variance_weight"].reset_index(drop=True)
    changed = after.loc[after["date"] < "2020-05-31", "unnormalized_inverse_variance_weight"].reset_index(drop=True)
    pd.testing.assert_series_equal(early, changed)


def test_normalization_uses_only_configured_historical_sample():
    returns, variance = _inputs()
    _, before = construct_volatility_managed_returns(returns, variance, "test", "2020-02", "2020-04")
    returns.iloc[-1, 0] = 100
    _, after = construct_volatility_managed_returns(returns, variance, "test", "2020-02", "2020-04")
    assert before.loc[0, "normalization_n"] == 3
    assert np.isclose(before.loc[0, "normalization_constant"], after.loc[0, "normalization_constant"])


def test_zero_variance_is_an_explicit_exclusion():
    returns, variance = _inputs()
    variance.iloc[0, 0] = 0
    managed, _ = construct_volatility_managed_returns(returns, variance, "test")
    february = managed.loc[managed["date"] == pd.Timestamp("2020-02-29")].iloc[0]
    assert not february["valid"]
    assert "nonpositive" in february["exclusion_reason"]


def test_consistent_return_unit_change_preserves_weights():
    returns, variance = _inputs()
    base, _ = construct_volatility_managed_returns(returns, variance, "test")
    scaled, _ = construct_volatility_managed_returns(returns * 100, variance * 10_000, "test")
    valid = base.valid & scaled.valid
    assert np.allclose(base.loc[valid, "normalized_managed_weight"], scaled.loc[valid, "normalized_managed_weight"])
    assert np.allclose(base.loc[valid, "volatility_managed_return"] * 100,
                       scaled.loc[valid, "volatility_managed_return"])