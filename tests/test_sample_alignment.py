from src.replication_final import _evaluate_endpoint, load_historical_inputs


def test_april_2015_endpoint_naturally_matches_published_panel_a_counts():
    monthly, variance, _ = load_historical_inputs()
    evaluated, _ = _evaluate_endpoint(monthly, variance, "1926-01", "2015-04")
    counts = evaluated.groupby("factor").size().to_dict()
    assert counts["mkt_rf"] == 1065
    assert counts["smb_ff3"] == 1065
    assert counts["hml"] == 1065
    assert counts["mom"] == 1060
    assert counts["rmw"] == 621
    assert counts["cma"] == 621


def test_december_2015_legacy_endpoint_keeps_eight_more_observations():
    monthly, variance, _ = load_historical_inputs()
    april, _ = _evaluate_endpoint(monthly, variance, "1926-01", "2015-04")
    december, _ = _evaluate_endpoint(monthly, variance, "1926-01", "2015-12")
    april_market_n = len(april[april.factor == "mkt_rf"])
    december_market_n = len(december[december.factor == "mkt_rf"])
    assert december_market_n - april_market_n == 8