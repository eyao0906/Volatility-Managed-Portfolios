"""Simple transparent turnover-cost and financing sensitivity calculations."""

import numpy as np
import pandas as pd


def apply_transaction_costs(returns, weights, cost_bps, annual_financing_bps=0):
    returns = pd.Series(returns, dtype=float)
    weights = pd.Series(weights, dtype=float).reindex(returns.index)
    turnover = weights.diff().abs()
    if len(turnover):
        turnover.iloc[0] = abs(weights.iloc[0])
    trading_cost = turnover * cost_bps / 10_000
    financing_cost = (weights - 1).clip(lower=0) * annual_financing_bps / 10_000 / 12
    net = returns - trading_cost - financing_cost
    return pd.DataFrame({"gross_return": returns, "weight": weights, "turnover": turnover,
                         "trading_cost": trading_cost, "financing_cost": financing_cost,
                         "net_return": net})