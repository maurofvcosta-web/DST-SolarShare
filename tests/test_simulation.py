import pandas as pd
from solarshare.domain import SimulationConfig, NetworkAccess
from solarshare.engine import run_simulation

def test_member_specific_tar_bt_mt():
    idx = pd.date_range("2025-01-01", periods=2, freq="15min")
    c = pd.DataFrame({"A": [0,0], "B": [10,10], "Período Tarifário": ["Simples"]*2}, index=idx)
    p = pd.DataFrame({"A": [10,10], "B": [0,0], "Período Tarifário": ["Simples"]*2}, index=idx)
    cfg = SimulationConfig(network_access={"A": NetworkAccess("MT", .02), "B": NetworkAccess("BT", .05)})
    result = run_simulation(c, p, cfg)
    b = result.members.set_index("Membro").loc["B"]
    assert b["Nível de tensão"] == "BT"
    assert abs(b["TAR €"] - 1.0) < 1e-9

def test_energy_balance():
    idx = pd.date_range("2025-01-01", periods=1, freq="15min")
    c = pd.DataFrame({"A": [0], "B": [6], "Período Tarifário": ["Simples"]}, index=idx)
    p = pd.DataFrame({"A": [10], "B": [0], "Período Tarifário": ["Simples"]}, index=idx)
    r = run_simulation(c, p, SimulationConfig())
    assert abs(r.kpis["Energia partilhada kWh"] - 6) < 1e-9
    assert abs(r.kpis["Exportação à rede kWh"] - 4) < 1e-9
