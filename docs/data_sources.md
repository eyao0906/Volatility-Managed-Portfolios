# Data Sources and Lineage

| Data | Authority | Current | Historical |
|---|---|---|---|
| Fama-French 3 factors, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Fama-French 5 factors, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Momentum, monthly/daily | Kenneth French Data Library | `ftp/` current files | `ftp_202412/` December 2024 FIZ archive |
| Volatility-managed monthly factors | Tyler Muir data page | Updated author CSV | Author-published extended series |

Exact URLs are stored in `config/sources.yaml`. `data/manifest.json` records URL, download/reuse time, raw filename, byte size, SHA-256, vintage, frequency, return units, and acquisition status. Raw archives are downloaded as bytes and not rewritten. Existing files are reused unless `--force-download` is specified; offline mode never makes a network request.

The official three-factor historical archive index lists July 2015 and July 2016 monthly archives. Their linked CSV ZIP endpoints under `Historical_Archives/08 2015 Update/ftp/` and `Historical_Archives/08 2016 Update/ftp/` returned HTTP 404 when probed for this run. The available December 2024 FIZ daily/monthly files were retrieved instead. Consequently there is no matched daily/monthly FIZ vintage from around the paper's 2015 endpoint in this repository; this does not imply the archived files never existed.

Historical means December 2024 FIZ, not the 2017 paper's exact data snapshot. The current source page identifies January 2025 onward as CRSP CIZ-based. The current daily URL and each archive endpoint are validated by HTTP status at acquisition time.