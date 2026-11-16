# Data Validation Report

Status is WARN where an expected source is unavailable or a diagnostic needs interpretation.

## Historical vintage

**PASS: Coverage** Processed 14 factor-frequency summaries with observed first/last dates.
**PASS: Missingness** 0 internal monthly gaps within factor histories; leading unavailable periods are factor inception, not missing months.
**PASS: Units and numerical sanity** Decimal simple returns; 0 absolute returns exceed 100% in a single period.
**WARN: Cross-frequency consistency** 7 daily-compounded versus official-monthly comparisons are diagnostic; differences are expected and do not replace official monthly data.
**WARN** Daily weekday-gap counts are not exchange-calendar-adjusted; do not treat them as missing trading sessions.
**WARN** FIZ coverage for 2016-2025 ends in 2024-12 (108 of 120 months); the December 2024 archive predates 2025.

| Frequency | Factor | First | Last | N nonmissing | Missing | Paper N | 2016-25 N |
|---|---|---:|---:|---:|---:|---:|---:|
| monthly | mkt_rf | 1926-07 | 2024-12 | 1182 | 0 | 1074.0 | 108.0 |
| monthly | smb_ff3 | 1926-07 | 2024-12 | 1182 | 0 | 1074.0 | 108.0 |
| monthly | hml | 1926-07 | 2024-12 | 1182 | 0 | 1074.0 | 108.0 |
| monthly | rf | 1926-07 | 2024-12 | 1182 | 0 | 1074.0 | 108.0 |
| monthly | rmw | 1963-07 | 2024-12 | 738 | 444 | 630.0 | 108.0 |
| monthly | cma | 1963-07 | 2024-12 | 738 | 444 | 630.0 | 108.0 |
| monthly | mom | 1927-01 | 2024-12 | 1176 | 6 | 1068.0 | 108.0 |
| daily | mkt_rf | 1926-07-01 | 2024-12-31 | 25901 | 0 | nan | nan |
| daily | smb_ff3 | 1926-07-01 | 2024-12-31 | 25901 | 0 | nan | nan |
| daily | hml | 1926-07-01 | 2024-12-31 | 25901 | 0 | nan | nan |
| daily | rf | 1926-07-01 | 2024-12-31 | 25901 | 0 | nan | nan |
| daily | rmw | 1963-07-01 | 2024-12-31 | 15481 | 10420 | nan | nan |
| daily | cma | 1963-07-01 | 2024-12-31 | 15481 | 10420 | nan | nan |
| daily | mom | 1926-11-03 | 2024-12-31 | 25800 | 101 | nan | nan |

Missing factor cells on the union calendar (mostly pre-inception): 21835.
Daily-to-monthly diagnostic comparisons: 7; differences are not forced to zero.

## Current vintage

**PASS: Coverage** Processed 14 factor-frequency summaries with observed first/last dates.
**PASS: Missingness** 0 internal monthly gaps within factor histories; leading unavailable periods are factor inception, not missing months.
**PASS: Units and numerical sanity** Decimal simple returns; 0 absolute returns exceed 100% in a single period.
**WARN: Cross-frequency consistency** 7 daily-compounded versus official-monthly comparisons are diagnostic; differences are expected and do not replace official monthly data.
**WARN** Daily weekday-gap counts are not exchange-calendar-adjusted; do not treat them as missing trading sessions.
**PASS** Current-sample coverage for 2016-2025 is available through 2025-12 (120 months).

| Frequency | Factor | First | Last | N nonmissing | Missing | Paper N | 2016-25 N |
|---|---|---:|---:|---:|---:|---:|---:|
| monthly | mkt_rf | 1926-07 | 2026-09 | 1203 | 0 | 1074.0 | 120.0 |
| monthly | smb_ff3 | 1926-07 | 2026-09 | 1203 | 0 | 1074.0 | 120.0 |
| monthly | hml | 1926-07 | 2026-09 | 1203 | 0 | 1074.0 | 120.0 |
| monthly | rf | 1926-07 | 2026-09 | 1203 | 0 | 1074.0 | 120.0 |
| monthly | rmw | 1963-07 | 2026-09 | 759 | 444 | 630.0 | 120.0 |
| monthly | cma | 1963-07 | 2026-09 | 759 | 444 | 630.0 | 120.0 |
| monthly | mom | 1927-01 | 2026-09 | 1197 | 6 | 1068.0 | 120.0 |
| daily | mkt_rf | 1926-07-01 | 2026-09-30 | 26338 | 0 | nan | nan |
| daily | smb_ff3 | 1926-07-01 | 2026-09-30 | 26338 | 0 | nan | nan |
| daily | hml | 1926-07-01 | 2026-09-30 | 26338 | 0 | nan | nan |
| daily | rf | 1926-07-01 | 2026-09-30 | 26338 | 0 | nan | nan |
| daily | rmw | 1963-07-01 | 2026-09-30 | 15918 | 10420 | nan | nan |
| daily | cma | 1963-07-01 | 2026-09-30 | 15918 | 10420 | nan | nan |
| daily | mom | 1926-11-03 | 2026-09-30 | 26237 | 101 | nan | nan |

Missing factor cells on the union calendar (mostly pre-inception): 21835.

## Published sample-count benchmark

**WARN** Constructed counts differ from Table I; no observations were trimmed to force agreement.

| Factor | Published N | Constructed N | Difference |
|---|---:|---:|---:|
| Mkt-RF | 1065 | 1073 | 8 |
| SMB | 1065 | 1073 | 8 |
| HML | 1065 | 1073 | 8 |
| Mom | 1060 | 1068 | 8 |
| RMW | 621 | 629 | 8 |
| CMA | 621 | 629 | 8 |

The common eight-observation excess is unresolved. The paper's sample description does not identify the additional common exclusions; see `replication_diagnostics.md`.

## Interpretation

The listed dates and counts are measured from saved inputs. Business-day gaps may be exchange holidays. Daily compounded returns are a diagnostic, not replacements for official monthly series. Factor months with insufficient daily records are explicitly flagged in `daily_observations_per_month.csv`.
