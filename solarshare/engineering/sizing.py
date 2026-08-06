from __future__ import annotations

import math
import numpy as np
import pandas as pd


def recommend_pv_scale(consumption: pd.DataFrame, production: pd.DataFrame, target_coverage_pct: float = 70.0) -> pd.DataFrame:
    """Recomendação simples de escala FV por membro.

    A recomendação usa energia anual e procura aproximar a produção do alvo de
    cobertura definido. É um pré-dimensionamento; não substitui PVsyst/PVSOL.
    """
    members = sorted(set(consumption.columns).intersection(production.columns) - {"Período Tarifário"})
    rows = []
    target = max(target_coverage_pct, 0.0) / 100.0
    for member in members:
        c = float(pd.to_numeric(consumption[member], errors="coerce").fillna(0).sum())
        p = float(pd.to_numeric(production[member], errors="coerce").fillna(0).sum())
        desired = c * target
        factor = desired / p if p > 0 else (1.0 if desired <= 0 else math.inf)
        rows.append({
            "Membro": member,
            "Consumo kWh": c,
            "Produção atual kWh": p,
            "Cobertura atual %": (p / c * 100.0) if c > 0 else 0.0,
            "Cobertura alvo %": target_coverage_pct,
            "Fator FV recomendado": factor,
            "Aumento produção recomendado kWh": max(desired - p, 0.0),
            "Observação": "Sem produção base; introduzir potência/produção de referência" if math.isinf(factor) else "Pré-dimensionamento energético",
        })
    return pd.DataFrame(rows)


def recommend_battery(detail: pd.DataFrame, members: list[str], autonomy_hours: float = 2.0) -> pd.DataFrame:
    """Pré-dimensiona bateria a partir do excedente e défice de cada membro."""
    rows = []
    for member in members:
        surplus = pd.to_numeric(detail.get(f"Excedente {member}", pd.Series(dtype=float)), errors="coerce").fillna(0)
        deficit = pd.to_numeric(detail.get(f"Défice {member}", pd.Series(dtype=float)), errors="coerce").fillna(0)
        daily_surplus = surplus.groupby(pd.to_datetime(detail["Data/Hora"]).dt.date).sum() if "Data/Hora" in detail else pd.Series(dtype=float)
        daily_deficit = deficit.groupby(pd.to_datetime(detail["Data/Hora"]).dt.date).sum() if "Data/Hora" in detail else pd.Series(dtype=float)
        usable = min(float(daily_surplus.quantile(0.75)) if not daily_surplus.empty else 0.0,
                     float(daily_deficit.quantile(0.75)) if not daily_deficit.empty else 0.0)
        capacity = max(usable / 0.85, 0.0)
        power = capacity / max(autonomy_hours, 0.25)
        rows.append({
            "Membro": member,
            "Capacidade recomendada kWh": capacity,
            "Potência recomendada kW": power,
            "Autonomia alvo h": autonomy_hours,
            "Excedente anual kWh": float(surplus.sum()),
            "Défice anual kWh": float(deficit.sum()),
            "Critério": "P75 diário limitado pelo menor entre excedente e défice",
        })
    return pd.DataFrame(rows)


def recommend_contracted_power(consumption: pd.DataFrame, quantile: float = 0.995) -> pd.DataFrame:
    """Recomenda potência contratada aproximada a partir da potência média em 15 min."""
    rows = []
    for member in [c for c in consumption.columns if c != "Período Tarifário"]:
        energy = pd.to_numeric(consumption[member], errors="coerce").fillna(0)
        power_kw = energy * 4.0
        recommended = float(power_kw.quantile(quantile)) if len(power_kw) else 0.0
        peak = float(power_kw.max()) if len(power_kw) else 0.0
        rows.append({
            "Membro": member,
            "Pico observado kW": peak,
            "Potência recomendada kW": recommended,
            "Percentil usado": quantile * 100.0,
            "Margem face ao pico %": ((peak - recommended) / peak * 100.0) if peak > 0 else 0.0,
            "Nota": "Validar com máximos de 15 min, potência contratada disponível e penalizações do contrato",
        })
    return pd.DataFrame(rows)


def build_cashflow(investment_eur: float, annual_benefit_eur: float, annual_opex_eur: float,
                   lifetime_years: int, discount_rate_pct: float, degradation_pct: float = 0.5) -> tuple[pd.DataFrame, dict]:
    rate = discount_rate_pct / 100.0
    degradation = degradation_pct / 100.0
    rows = []
    cumulative = -investment_eur
    discounted_cumulative = -investment_eur
    rows.append({"Ano": 0, "Benefício bruto €": 0.0, "OPEX €": 0.0, "Fluxo líquido €": -investment_eur,
                 "Fluxo descontado €": -investment_eur, "Acumulado €": cumulative})
    payback = None
    for year in range(1, max(int(lifetime_years), 1) + 1):
        benefit = annual_benefit_eur * ((1.0 - degradation) ** (year - 1))
        net = benefit - annual_opex_eur
        discounted = net / ((1.0 + rate) ** year)
        cumulative += net
        discounted_cumulative += discounted
        if payback is None and cumulative >= 0:
            payback = year
        rows.append({"Ano": year, "Benefício bruto €": benefit, "OPEX €": annual_opex_eur,
                     "Fluxo líquido €": net, "Fluxo descontado €": discounted, "Acumulado €": cumulative})
    metrics = {
        "Investimento €": investment_eur,
        "Benefício anual inicial €": annual_benefit_eur,
        "VAL €": discounted_cumulative,
        "Payback simples anos": payback if payback is not None else math.inf,
        "Rentabilidade acumulada %": ((cumulative + investment_eur) / investment_eur * 100.0) if investment_eur > 0 else 0.0,
    }
    return pd.DataFrame(rows), metrics


def compare_investments(base_benefit_eur: float, pv_cost_eur: float, battery_cost_eur: float,
                        combined_cost_eur: float, lifetime_years: int = 20,
                        discount_rate_pct: float = 5.0) -> pd.DataFrame:
    scenarios = [
        ("Sem investimento", 0.0, base_benefit_eur),
        ("Mais FV", pv_cost_eur, base_benefit_eur * 1.18),
        ("Bateria", battery_cost_eur, base_benefit_eur * 1.12),
        ("FV + bateria", combined_cost_eur, base_benefit_eur * 1.28),
    ]
    rows = []
    for name, investment, benefit in scenarios:
        _, m = build_cashflow(investment, benefit, investment * 0.01, lifetime_years, discount_rate_pct)
        rows.append({"Cenário": name, **m})
    return pd.DataFrame(rows)
