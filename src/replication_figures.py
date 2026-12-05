"""Faithful, explicitly labeled reconstructions of the paper's main figures."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.replication_final import ROOT


LABELS = {"mkt_rf": "Mkt-RF", "smb_ff3": "SMB", "hml": "HML", "mom": "Momentum", "rmw": "RMW", "cma": "CMA"}


def build_market_sort_frame(monthly_returns, realized_variance, start="1926-01", end="2015-12"):
    outcome_months = pd.period_range(start, end, freq="M")
    market_returns = monthly_returns["mkt_rf"].reindex(outcome_months)
    previous_variance_values = realized_variance["mkt_rf"].reindex(outcome_months - 1).to_numpy(dtype=float)
    return pd.DataFrame({"market_excess_return": market_returns.to_numpy(dtype=float),
                         "previous_month_rv": previous_variance_values}, index=outcome_months).dropna()


def build_replication_figures(output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "replication_final" / "figures")
    output_dir.mkdir(parents=True, exist_ok=True)
    monthly = pd.read_parquet(ROOT / "data" / "processed" / "historical" / "factors_monthly.parquet")
    monthly.index = pd.PeriodIndex(monthly.index, freq="M")
    rv = pd.read_csv(ROOT / "results" / "original_algorithm" / "realized_variance_monthly.csv", parse_dates=["date"])
    rv = rv[(rv.data_vintage == "historical") & (rv.specification == "paper_demeaned_sum")]
    rv_wide = rv.pivot(index="date", columns="factor", values="realized_variance")
    rv_wide.index = pd.DatetimeIndex(rv_wide.index).to_period("M")
    start, end = pd.Period("1926-01", "M"), pd.Period("2015-12", "M")

    sorts = build_market_sort_frame(monthly, rv_wide, str(start), str(end))
    sorts["volatility_bucket"] = pd.qcut(sorts.previous_month_rv.rank(method="first"), 5,
                                         labels=["Low vol", "2", "3", "4", "High vol"])
    sort_rows = []
    for bucket, group in sorts.groupby("volatility_bucket", observed=True):
        series = group.market_excess_return
        sort_rows.append({"bucket": str(bucket), "n": len(group),
            "average_next_month_excess_return_percent": series.mean() * 100,
            "next_month_standard_deviation_percent": series.std(ddof=1) * 100,
            "annualized_average_next_month_excess_return_percent": series.mean() * 1200,
            "annualized_next_month_standard_deviation_percent": series.std(ddof=1) * np.sqrt(12) * 100,
            "mean_return_over_variance_decimal_inverse": series.mean() / series.var(ddof=1),
            "mean_lagged_realized_variance": group.previous_month_rv.mean(),
            "return_units": "monthly percent; E[R]/Var(R) uses decimal returns"})
    sort_table = pd.DataFrame(sort_rows)
    sort_table.to_csv(output_dir / "figure1_volatility_sort_statistics.csv", index=False)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    x_values = np.arange(len(sort_table))
    axes[0].bar(x_values, sort_table.annualized_average_next_month_excess_return_percent, color="#176b87")
    axes[0].set_title("Average return")
    axes[0].set_ylabel("Percent per year")
    axes[1].bar(x_values, sort_table.annualized_next_month_standard_deviation_percent, color="#d4842b")
    axes[1].set_title("Standard deviation")
    axes[1].set_ylabel("Percent per year")
    axes[2].bar(x_values, sort_table.mean_return_over_variance_decimal_inverse, color="#3d8061")
    axes[2].set_title("Mean return / variance")
    for axis in axes:
        axis.set_xticks(x_values, sort_table.bucket)
    fig.suptitle("Market returns sorted by prior-month realized variance, annualized, 1926-2015")
    fig.tight_layout()
    fig.savefig(output_dir / "figure1_market_volatility_sorts.png", dpi=180)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(11, 5.2))
    for factor, label in LABELS.items():
        if factor not in rv_wide:
            continue
        annualized_volatility = np.sqrt(rv_wide[factor].clip(lower=0) * 12) * 100
        annualized_volatility = annualized_volatility.loc[(annualized_volatility.index >= start) & (annualized_volatility.index <= end)]
        axis.plot(annualized_volatility.index.to_timestamp("M"), annualized_volatility, linewidth=0.8, label=label)
    axis.set(title="Annualized realized volatility by factor, 1926-2015", ylabel="Percent per year", xlabel="Month")
    axis.legend(ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(output_dir / "figure2_factor_volatility.png", dpi=180)
    plt.close(fig)

    managed_path = ROOT / "results" / "replication_final" / "managed_returns.csv"
    managed = pd.read_csv(managed_path, parse_dates=["date"])
    managed = managed[(managed.factor == "mkt_rf") & (managed.sample_specification == "legacy_December_2015") & managed.valid]
    managed["month"] = managed.date.dt.to_period("M")
    managed = managed.set_index("month")
    buy_hold_total = managed.original_monthly_return + managed.rf
    managed_total = managed.volatility_managed_return + managed.rf
    wealth_buy_hold = (1 + buy_hold_total).cumprod()
    wealth_managed = (1 + managed_total).cumprod()
    drawdown_buy_hold = wealth_buy_hold / wealth_buy_hold.cummax().clip(lower=1) - 1
    drawdown_managed = wealth_managed / wealth_managed.cummax().clip(lower=1) - 1
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    axes[0].plot(wealth_buy_hold.index.to_timestamp("M"), wealth_buy_hold, label="Buy-and-hold market")
    axes[0].plot(wealth_managed.index.to_timestamp("M"), wealth_managed, label="Volatility-managed")
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Growth of $1, compounded")
    axes[0].legend(frameon=False)
    axes[1].plot(drawdown_buy_hold.index.to_timestamp("M"), drawdown_buy_hold, label="Buy-and-hold market")
    axes[1].plot(drawdown_managed.index.to_timestamp("M"), drawdown_managed, label="Volatility-managed")
    axes[1].set_ylabel("Drawdown")
    axes[1].set_xlabel("Month")
    axes[1].legend(frameon=False)
    fig.suptitle("Market total-return proxy and drawdowns, 1926-2015")
    fig.tight_layout()
    fig.savefig(output_dir / "figure3_market_cumulative_drawdown.png", dpi=180)
    plt.close(fig)

    notes = """# Figure Notes

- Figure 1 is an approximate reconstruction of the paper's time-series quintile sort: each monthly market excess return is assigned using the preceding month's paper realized variance; average returns are annualized by 12 and standard deviations by sqrt(12). The volatility profile is visually close, but the average-return profile differs in the middle buckets under the 2024 FIZ vintage. No NBER recession panel is shown because an authoritative recession-date series was not included in the preserved source set.
- Figure 2 plots annualized volatility as 100 * sqrt(12 * monthly realized variance) and uses the historical FIZ 2024-12 daily factor files. No recession shading is added without a sourced chronology.
- Figure 3 compounds monthly market total-return proxy (Mkt-RF + RF) and volatility-managed excess return plus RF, beginning with $1. It is an approximate reconstruction: the historical source is a later FIZ vintage, normalization uses the inferred April endpoint for the main table but the legacy December endpoint here, and excess factor returns are not a directly traded NAV series.
"""
    (output_dir / "figure_notes.md").write_text(notes, encoding="utf-8")