"""Run rolling GARCH forecasts, capped strategies, and cost sensitivity."""

from src.run_extensions import run_extensions


if __name__ == "__main__":
    scores, strategies = run_extensions()
    print(scores.to_string(index=False))
    print(strategies[["factor", "model", "annualized_sharpe", "maximum_exposure"]].to_string(index=False))