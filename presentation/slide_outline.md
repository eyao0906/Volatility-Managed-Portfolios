# Presentation Outline (22 minutes)

| # | Slide | Central takeaway | Display | Time |
|---:|---|---|---|---:|
| 1 | Research question | Does inverse-RV timing survive replication and a later sample? | Title + question | 0:45 |
| 2 | Economic motivation | Volatility varies more predictably than short-horizon expected returns | `results/replication_final/figures/figure1_market_volatility_sorts.png` | 1:20 |
| 3 | Original contribution | Moreira-Muir report broad historical alphas, not a guaranteed future premium | Paper result summary | 1:15 |
| 4 | Algorithm | Prior-month demeaned daily RV sets next-month exposure | Equations (1)–(2) | 1:30 |
| 5 | Data and vintages | FIZ and CIZ stay separate; factor definitions matter | Lineage diagram/table | 1:20 |
| 6 | Endpoint audit | April 2015 exactly matches N, but remains an inference | Published vs observed N table | 1:30 |
| 7 | Table I replication | Alphas are close, not exact; exact HC1 output is archived | `results/replication_final/table_i_panel_a_b.csv` | 1:30 |
| 8 | Historical path | Managed market path is approximate and vintage-sensitive | `results/replication_final/figures/figure3_market_cumulative_drawdown.png` | 1:15 |
| 9 | Independent test | Market Sharpe falls; Momentum rises modestly | `results/out_of_sample/figures/sharpe_by_factor.png` | 1:30 |
| 10 | Statistical uncertainty | Every paired Sharpe interval contains zero | `results/out_of_sample/statistical_inference.csv` | 1:20 |
| 11 | Regimes | Results vary across 2016–19, 2020–22, 2023–25 | `results/out_of_sample/figures/regime_sharpe.png` | 1:20 |
| 12 | Exposure risk | The Market rule can reach >4x exposure | `results/out_of_sample/figures/exposure_mkt_rf.png` | 1:30 |
| 13 | GARCH forecasts | GARCH has lower QLIKE, which is not the same as better utility | `results/extensions/figures/variance_forecasts_mkt_rf.png` | 1:40 |
| 14 | Caps and costs | Caps control exposure; simple costs reduce gross benefits | `results/extensions/figures/strategy_comparison_mkt_rf.png` | 1:30 |
| 15 | Critical assessment | Revised history and aggregate factors limit investment claims | `docs/critical_assessment.md` | 1:20 |
| 16 | Conclusion and questions | Mixed OOS evidence supports caution, not a universal conclusion | `docs/research_summary.md` | 1:15 |

Total planned speaking time: approximately 22 minutes, leaving 2–3 minutes for questions. Figures are generated from local tables and scripts, not screenshots of the paper.