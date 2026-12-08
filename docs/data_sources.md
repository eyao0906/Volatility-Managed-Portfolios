# Data Sources and Lineage

| Data | Authority | Current | Historical |
|---|---|---|---|
| Fama-French 3 factors, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Fama-French 5 factors, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Momentum, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Volatility-managed monthly factors | Tyler Muir data page | Updated author CSV | Author-published extended series |

Dataset names, raw filenames, source URLs, frequencies, and factor mappings are listed in `config/sources.yaml`. The corresponding raw ZIP/CSV files are committed under `data/raw/`; a fresh clone uses those bytes directly and never contacts the sources during analysis.

The official three-factor historical archive index lists July 2015 and July 2016 monthly archives. Their linked CSV ZIP endpoints under `Historical_Archives/08 2015 Update/ftp/` and `Historical_Archives/08 2016 Update/ftp/` returned HTTP 404 when probed. The available December 2024 FIZ daily/monthly files are used instead. Consequently there is no matched daily/monthly FIZ vintage from around the paper's 2015 endpoint in this repository; this does not imply the archived files never existed.

Historical means December 2024 FIZ, not the 2017 paper's exact data snapshot. The current French source page identifies January 2025 onward as CRSP CIZ-based. The current and historical source URLs are maintained in the configuration; raw files in the repository are the actual inputs used for the published results.