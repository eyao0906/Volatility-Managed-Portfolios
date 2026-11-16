# Data Dictionary

Processed Parquet files are wide tables with a date index and decimal simple-return columns. Monthly files use monthly `PeriodIndex`; daily files use `DatetimeIndex`. Factor columns: `mkt_rf`, `smb_ff3`, `hml`, `mom`, `rmw`, `cma`, and `rf`. SMB is explicitly the three-factor definition. RMW/CMA retain their five-factor definitions. Vintage is represented by directory (`historical` or `current`) and a sidecar metadata JSON that maps each factor to its source.

French source values are percentage points; divide by 100 once. Author returns are also documented in percent and compared after conversion. No log-return conversion or imputation is performed. Realized variance is in squared decimal-return units.

The realized-variance CSV is long format: `date`, `factor`, `n_daily`, `daily_mean`, `sum_squared_demeaned`, `realized_variance`, `realized_volatility`, `specification`, completeness status, and vintage. The portfolio output records the month, factor, original monthly return, previous month's RV, unnormalized and normalized weights, scaling constant, managed return, vintage, and validity/exclusion reason.