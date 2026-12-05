import numpy as np
import pandas as pd

from src.out_of_sample import apply_frozen_scales


def test_frozen_scale_exposure_uses_previous_month_variance():
    months = pd.period_range("2015-12", periods=4, freq="M")
    returns = pd.DataFrame({"mkt_rf": [0.01, 0.02, 0.03, -0.04]}, index=months)
    variance = pd.DataFrame({"mkt_rf": [0.5, 0.25, 0.125, 0.0625]}, index=months)
    output = apply_frozen_scales(returns, variance, {"mkt_rf": 0.1}, "2016-01", "2016-03")
    assert output.iloc[0].prior_month_realized_variance == 0.5
    assert output.iloc[0].weight == 0.2
    assert output.iloc[0].managed_return == 0.004


def test_changing_future_month_return_does_not_change_earlier_weights():
    months = pd.period_range("2015-12", periods=5, freq="M")
    returns = pd.DataFrame({"mom": [0.01, 0.02, 0.03, 0.04, 0.05]}, index=months)
    variance = pd.DataFrame({"mom": [0.4, 0.3, 0.2, 0.1, 0.08]}, index=months)
    original = apply_frozen_scales(returns, variance, {"mom": 0.07}, "2016-01", "2016-04")
    returns.iloc[-1, 0] = -999
    modified = apply_frozen_scales(returns, variance, {"mom": 0.07}, "2016-01", "2016-04")
    assert np.allclose(original.loc[:2, "weight"], modified.loc[:2, "weight"])