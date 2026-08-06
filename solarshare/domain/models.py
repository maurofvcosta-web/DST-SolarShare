from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict
import pandas as pd


@dataclass
class MemberTariff:
    tariff_type: str = "Simples"
    prices: Dict[str, float] = field(default_factory=lambda: {
        "Simples": 0.20, "Vazio": 0.16, "Fora de vazio": 0.23,
        "Super vazio": 0.13, "Vazio normal": 0.16,
        "Cheias": 0.21, "Ponta": 0.27,
    })


@dataclass
class NetworkAccess:
    voltage_level: str = "BT"
    tar_eur_kwh: float = 0.05


@dataclass
class SimulationConfig:
    method: str = "Proporcional"
    fixed_coefficients: Dict[str, float] = field(default_factory=dict)
    default_tar_eur_kwh: float = 0.05
    grid_sale_eur_kwh: float = 0.04
    internal_sale_eur_kwh: float = 0.10
    tariffs: Dict[str, MemberTariff] = field(default_factory=dict)
    network_access: Dict[str, NetworkAccess] = field(default_factory=dict)


@dataclass
class SimulationResults:
    detail: pd.DataFrame
    members: pd.DataFrame
    flows: pd.DataFrame
    flow_matrix: pd.DataFrame
    monthly: pd.DataFrame
    diagnostics: pd.DataFrame
    kpis: Dict[str, float]
