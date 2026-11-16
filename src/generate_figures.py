"""Create realized-variance diagnostics for market and momentum."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def generate_variance_figures(variance, output_dir=None):
    output_dir = Path(output_dir or ROOT / "results" / "figures")
    output_dir.mkdir(parents=True, exist_ok=True)
    for factor in ("mkt_rf", "mom"):
        rows = variance[(variance.factor == factor) & (variance.specification == "paper_demeaned_sum")]
        if rows.empty:
            continue
        fig, axis = plt.subplots(figsize=(10, 4))
        for vintage, series in rows.groupby("data_vintage"):
            axis.plot(pd.to_datetime(series.date), series.realized_variance, linewidth=0.8, label=vintage)
        axis.set(title=f"Monthly realized variance: {factor}", ylabel="Decimal return squared", xlabel="Month")
        axis.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(output_dir / f"realized_variance_{factor}.png", dpi=160)
        plt.close(fig)