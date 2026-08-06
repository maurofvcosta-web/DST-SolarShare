from __future__ import annotations
from dataclasses import dataclass


@dataclass
class BatteryConfig:
    capacity_kwh: float = 0.0
    power_kw: float = 0.0
    efficiency: float = 0.92
    min_soc_pct: float = 10.0
    max_soc_pct: float = 95.0


@dataclass
class EVConfig:
    vehicles: int = 0
    daily_kwh_per_vehicle: float = 8.0
    start_hour: int = 18
    end_hour: int = 7
    smart_charging: bool = True


@dataclass
class InvestmentConfig:
    investment_eur: float = 0.0
    annual_opex_eur: float = 0.0
    lifetime_years: int = 20
    discount_rate_pct: float = 5.0


@dataclass
class MemberLocation:
    latitude: float = 41.15
    longitude: float = -8.61
