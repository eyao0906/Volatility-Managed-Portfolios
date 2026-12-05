"""Run the 2016-2025 retrospective and pseudo-out-of-sample experiment."""

from src.out_of_sample import run_out_of_sample


if __name__ == "__main__":
    performance, regressions = run_out_of_sample()
    print(performance[["factor", "model", "annualized_arithmetic_excess_return", "annualized_volatility", "annualized_sharpe", "maximum_drawdown"]].to_string(index=False))