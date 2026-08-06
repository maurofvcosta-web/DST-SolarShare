import pandas as pd
from solarshare.advanced import InvestmentConfig, financial_metrics, BatteryConfig, apply_batteries


def test_financial_metrics():
    r = financial_metrics(InvestmentConfig(1000, 0, 10, 5), 200)
    assert 4.9 < r["Payback anos"] < 5.1
    assert "VAL €" in r


def test_battery_dispatch():
    idx = pd.date_range("2025-01-01", periods=4, freq="15min")
    c = pd.DataFrame({"A": [1,1,1,1], "Período Tarifário": "Simples"}, index=idx)
    p = pd.DataFrame({"A": [3,3,0,0], "Período Tarifário": "Simples"}, index=idx)
    _, p2, log = apply_batteries(c,p,{"A":BatteryConfig(2,4)})
    assert not log.empty
    assert p2["A"].iloc[0] <= p["A"].iloc[0]
