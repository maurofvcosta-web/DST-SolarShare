from __future__ import annotations

import math
from typing import Dict, Iterable

import numpy as np
import pandas as pd

from .models import BatteryConfig, EVConfig, InvestmentConfig


def apply_ev_profiles(consumption: pd.DataFrame, configs: Dict[str, EVConfig]) -> pd.DataFrame:
    result = consumption.copy()
    for member, cfg in configs.items():
        if member not in result.columns or cfg.vehicles <= 0:
            continue
        daily_total = cfg.vehicles * cfg.daily_kwh_per_vehicle
        idx = result.index
        if cfg.start_hour < cfg.end_hour:
            mask = (idx.hour >= cfg.start_hour) & (idx.hour < cfg.end_hour)
        else:
            mask = (idx.hour >= cfg.start_hour) | (idx.hour < cfg.end_hour)
        counts = pd.Series(mask, index=idx).groupby(idx.normalize()).transform("sum").replace(0, np.nan)
        add = np.where(mask, daily_total / counts.to_numpy(), 0.0)
        result[member] = pd.to_numeric(result[member], errors="coerce").fillna(0).to_numpy() + np.nan_to_num(add)
    return result


def apply_batteries(consumption: pd.DataFrame, production: pd.DataFrame, configs: Dict[str, BatteryConfig]):
    c = consumption.copy()
    p = production.copy()
    logs = []
    for member, cfg in configs.items():
        if member not in c.columns or member not in p.columns or cfg.capacity_kwh <= 0 or cfg.power_kw <= 0:
            continue
        soc = cfg.capacity_kwh * cfg.min_soc_pct / 100.0
        min_soc = soc
        max_soc = cfg.capacity_kwh * cfg.max_soc_pct / 100.0
        step_h = 0.25
        max_step = cfg.power_kw * step_h
        for ts in c.index.intersection(p.index):
            load = float(c.at[ts, member]); gen = float(p.at[ts, member])
            surplus = max(gen - load, 0.0); deficit = max(load - gen, 0.0)
            charge_in = min(surplus, max_step, max((max_soc - soc) / max(cfg.efficiency, 1e-9), 0.0))
            soc += charge_in * cfg.efficiency
            discharge_out = min(deficit, max_step, max((soc - min_soc) * cfg.efficiency, 0.0))
            soc -= discharge_out / max(cfg.efficiency, 1e-9)
            p.at[ts, member] = gen - charge_in + discharge_out
            logs.append({"Data/Hora": ts, "Membro": member, "Carga bateria kWh": charge_in,
                         "Descarga bateria kWh": discharge_out, "SOC kWh": soc})
    return c, p, pd.DataFrame(logs)


def financial_metrics(config: InvestmentConfig, annual_benefit_eur: float) -> dict:
    net = annual_benefit_eur - config.annual_opex_eur
    payback = config.investment_eur / net if net > 0 else math.inf
    rate = config.discount_rate_pct / 100.0
    cashflows = [-config.investment_eur] + [net] * max(config.lifetime_years, 1)
    npv = sum(cf / ((1 + rate) ** year) for year, cf in enumerate(cashflows))

    def npv_at(r):
        return sum(cf / ((1 + r) ** year) for year, cf in enumerate(cashflows))

    lo, hi = -0.99, 10.0
    irr = None
    if npv_at(lo) * npv_at(hi) <= 0:
        for _ in range(120):
            mid = (lo + hi) / 2
            if npv_at(lo) * npv_at(mid) <= 0:
                hi = mid
            else:
                lo = mid
        irr = (lo + hi) / 2 * 100
    return {"Investimento €": config.investment_eur, "Benefício anual líquido €": net,
            "Payback anos": payback, "VAL €": npv, "TIR %": irr}


def optimize_coefficients(detail: pd.DataFrame, members: Iterable[str], objective: str = "Equilíbrio") -> pd.DataFrame:
    members = list(members)
    scores = {}
    for m in members:
        deficit = float(detail.get(f"Défice {m}", pd.Series(dtype=float)).sum())
        received = float(detail.get(f"Total recebido {m}", pd.Series(dtype=float)).sum())
        unmet = max(deficit - received, 0.0)
        if objective == "Maximizar energia partilhada":
            score = deficit
        elif objective == "Maximizar poupança":
            value = float(detail.get(f"Valor energia recebida ao preço {m}", pd.Series(dtype=float)).sum())
            score = unmet + value
        else:
            score = math.sqrt(max(deficit, 0.0))
        scores[m] = max(score, 0.0)
    total = sum(scores.values())
    if total <= 0:
        coefs = {m: 1 / len(members) for m in members} if members else {}
    else:
        coefs = {m: scores[m] / total for m in members}
    return pd.DataFrame([{"Membro": m, "Coeficiente recomendado": coefs[m],
                          "Percentagem %": coefs[m] * 100, "Objetivo": objective} for m in members])


def build_consultant(results, members_df: pd.DataFrame) -> pd.DataFrame:
    k = results.kpis
    rows = []
    export = float(k.get("Exportação à rede kWh", 0)); imp = float(k.get("Importação da rede kWh", 0))
    share = float(k.get("Energia partilhada kWh", 0)); prod = float(k.get("Produção total kWh", 0))
    coverage = float(k.get("Cobertura do consumo %", 0)); self_rate = float(k.get("Taxa de autoconsumo %", 0))
    if export > 0.15 * max(prod, 1):
        rows.append({"Prioridade": "Alta", "Diagnóstico": "Excedente elevado enviado à rede",
                     "Recomendação": "Adicionar consumo diurno, carregamento inteligente de VE ou bateria.",
                     "Indicador": f"{export:,.0f} kWh exportados"})
    if imp > share:
        rows.append({"Prioridade": "Alta", "Diagnóstico": "Importação da rede superior à partilha",
                     "Recomendação": "Aumentar produção nos períodos de défice ou integrar fornecedores complementares.",
                     "Indicador": f"{imp:,.0f} kWh importados"})
    if coverage < 50:
        rows.append({"Prioridade": "Média", "Diagnóstico": "Cobertura do consumo reduzida",
                     "Recomendação": "Testar aumento de potência FV e perfis de produção complementares.",
                     "Indicador": f"Cobertura {coverage:.1f}%"})
    if self_rate < 70:
        rows.append({"Prioridade": "Média", "Diagnóstico": "Taxa de autoconsumo melhorável",
                     "Recomendação": "Deslocar cargas para horas solares e avaliar armazenamento.",
                     "Indicador": f"Autoconsumo {self_rate:.1f}%"})
    if members_df is not None and not members_df.empty:
        rec = members_df.sort_values("Energia recebida kWh", ascending=False).head(1)
        if not rec.empty:
            rows.append({"Prioridade": "Informativa", "Diagnóstico": f"Maior recetor: {rec.iloc[0]['Membro']}",
                         "Recomendação": "Rever tarifa, coeficiente e oportunidades de geração local.",
                         "Indicador": f"{rec.iloc[0]['Energia recebida kWh']:,.0f} kWh recebidos"})
    if not rows:
        rows.append({"Prioridade": "Informativa", "Diagnóstico": "Sem alertas críticos",
                     "Recomendação": "Comparar cenários de bateria, VE e potência FV para melhoria incremental.",
                     "Indicador": "Operação equilibrada"})
    return pd.DataFrame(rows)
