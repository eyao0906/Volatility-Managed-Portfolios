"""Parser for Kenneth French library CSVs stored inside ZIP archives."""

import csv
import io
import re
import zipfile

import pandas as pd


ALIASES = {"MKT-RF": "mkt_rf", "MKT_RF": "mkt_rf", "SMB": "smb_ff3", "HML": "hml",
           "RMW": "rmw", "CMA": "cma", "RF": "rf", "MOM": "mom"}


def parse_french_text(text, frequency):
    """Find the factor header and parse only valid dated observations.

    Returns the source percentage-point values unchanged; unit conversion is
    deliberately owned by preprocess.py and occurs exactly once there.
    """
    if frequency not in {"daily", "monthly"}:
        raise ValueError("frequency must be 'daily' or 'monthly'")
    rows = list(csv.reader(io.StringIO(text)))
    header_index = None
    for index, row in enumerate(rows):
        normalized = [cell.strip().upper() for cell in row]
        if ("MKT-RF" in normalized or "MKT_RF" in normalized
            or ("SMB" in normalized and "HML" in normalized)
                or [cell for cell in normalized if cell] == ["MOM"]):
            header_index = index
            break
    if header_index is None:
        raise ValueError("Could not locate a French factor header row")
    raw_header = [cell.strip() for cell in rows[header_index]]
    columns = [ALIASES.get(name.upper(), name.strip()) for name in raw_header]
    date_length = 8 if frequency == "daily" else 6
    dates, records = [], []
    for row in rows[header_index + 1:]:
        if not row:
            continue
        date_text = row[0].strip()
        if not re.fullmatch(rf"\d{{{date_length}}}", date_text):
            continue
        if len(row) < len(columns):
            continue
        try:
            date = pd.to_datetime(date_text, format="%Y%m%d" if date_length == 8 else "%Y%m")
        except ValueError:
            continue
        values = []
        for cell in row[1:len(columns)]:
            value = cell.strip()
            try:
                parsed = float(value)
            except ValueError:
                parsed = float("nan")
            values.append(float("nan") if parsed in {-99.99, -999.0, -999.99, -9999.0} else parsed)
        dates.append(date)
        records.append(values)
    if not records:
        raise ValueError(f"No {frequency} observations found after the French header")
    index = pd.DatetimeIndex(dates, name="date")
    if index.has_duplicates:
        raise ValueError("Duplicate date rows in French source")
    data = pd.DataFrame(records, index=index, columns=columns[1:]).sort_index()
    return data


def parse_french_zip(path, frequency):
    with zipfile.ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".csv") or name.lower().endswith(".txt")]
        if len(members) != 1:
            raise ValueError(f"Expected one CSV/TXT member in {path}, found {members}")
        with archive.open(members[0]) as stream:
            text = stream.read().decode("utf-8-sig", errors="replace")
    return parse_french_text(text, frequency)