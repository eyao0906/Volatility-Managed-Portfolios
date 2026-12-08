# Research Sign-off Summary

- **VERIFIED:** 3 ledger claims: configured committed inputs are present, selected July 1926 realized variance matches an independent calculation, and the 2016–2025 Market frozen-scale Sharpe matches an independent calculation.
- **PARTIALLY VERIFIED:** 8 ledger claims cover the inferred endpoint and sample counts, selected normalization/return/regression calculations, Market drawdown, common-sample forecast losses, one GARCH forecast recursion, and one cost scenario. See `evidence_ledger.csv` for values and qualifications.
- **UNVERIFIED:** 0 ledger claims. This does not mean every model fit or the entire research workflow was independently reproduced.
- **Software tests:** 33 tests passed. They support code-level behavior but do not validate the full empirical workflow end to end.
- **End-to-end scope:** A full workflow run from a fresh checkout was not completed. The reported empirical results are supported by the saved outputs and the bounded independent checks listed in the ledger; rolling GARCH parameter estimation was not independently refitted.

The evidence ledger is authoritative per claim. Full replication is not signed off as exact because the April 2015 endpoint is inferred and the FIZ vintage is later than the paper's. The 2016–2025 data are revised history. The GARCH forecast calculation is independently checked for a selected fit, but the rolling estimation process is not independently re-estimated end to end. No instructor or user approval is implied.
