import numpy as np
import pandas as pd

from src.strategy_comparison import cap_long_exposure, common_valid_mask, inverse_variance_weights, strategy_return
from src.transaction_costs import apply_transaction_costs


def test_cap_clamps_only_out_of_range_long_weights():
    weights = pd.Series([-0.5, 0.5, 1.7])
    assert cap_long_exposure(weights, 1.5).tolist() == [0, 0.5, 1.5]


def test_transaction_costs_use_weight_turnover_and_financing_spread():
    index = pd.period_range("2020-01", periods=2, freq="M")
    returns = pd.Series([0.01, 0.02], index=index)
    weights = pd.Series([1.0, 2.0], index=index)
    result = apply_transaction_costs(returns, weights, cost_bps=10, annual_financing_bps=120)
    assert np.isclose(result.iloc[0].trading_cost, 0.001)
    assert np.isclose(result.iloc[1].financing_cost, 0.001)
    assert np.isclose(result.iloc[1].net_return, 0.018)


def test_strategy_returns_are_weight_times_factor_return():
    values = pd.Series([0.02, -0.01])
    weights = pd.Series([1.5, 0.5])
    assert np.allclose(strategy_return(values, weights), [0.03, -0.005])


def test_original_inverse_variance_preserves_raw_variance_units_and_flags_zero():
    variance = pd.Series([0.2, 0.0, np.nan])
    weights = inverse_variance_weights(variance, 0.1)
    assert weights.iloc[0] == 0.5
    assert np.isnan(weights.iloc[1])
    assert np.isnan(weights.iloc[2])


def test_common_mask_requires_every_compared_strategy_to_be_valid():
    index = pd.period_range("2020-01", periods=4, freq="M")
    returns = pd.Series([0.01, 0.02, 0.03, 0.04], index=index)
    rv_weights = pd.Series([1.0, 1.1, 1.2, 1.3], index=index)
    garch_weights = pd.Series([1.0, np.nan, 1.2, np.nan], index=index)
    mask = common_valid_mask(returns, {"rv": rv_weights, "garch": garch_weights})
    assert mask.tolist() == [True, False, True, False]