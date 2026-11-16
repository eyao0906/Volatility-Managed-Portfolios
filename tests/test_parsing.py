import pandas as pd

from src.parse_french import parse_french_text
from src.preprocess import convert_percent_to_decimal


def test_french_parser_skips_metadata_and_stops_before_annual_data():
    text = """This file was created by the French Data Library
Daily Factors
,Mkt-RF,SMB,HML,RF
20200102,1.00,-0.50,0.25,0.01
20200103,-99.99,0.10,0.20,0.01
Annual Factors
,Mkt-RF,SMB,HML,RF
2020,10.0,2.0,3.0,1.0
"""
    result = parse_french_text(text, "daily")
    assert list(result.columns) == ["mkt_rf", "smb_ff3", "hml", "rf"]
    assert len(result) == 2
    assert result.loc[pd.Timestamp("2020-01-02"), "mkt_rf"] == 1.0
    assert pd.isna(result.loc[pd.Timestamp("2020-01-03"), "mkt_rf"])


def test_monthly_dates_are_parsed_as_month_starts():
    result = parse_french_text(",Mkt-RF,SMB,HML,RF\n192607,2.96,-2.56,-2.43,0.22\n", "monthly")
    assert result.index[0] == pd.Timestamp("1926-07-01")


def test_standalone_momentum_header_is_recognized():
    result = parse_french_text("Momentum factor\n,Mom\n192701,0.57\n", "monthly")
    assert result.iloc[0, 0] == 0.57
    assert result.columns.tolist() == ["mom"]


def test_french_percent_returns_convert_to_decimal_once():
    raw = pd.DataFrame({"Mkt-RF": [1.50, -2.0]})
    converted = convert_percent_to_decimal(raw)
    assert converted.iloc[0, 0] == 0.015
    assert converted.iloc[1, 0] == -0.02