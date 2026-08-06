from __future__ import annotations

import numpy as np
import pandas as pd

from solarshare.data.energy_files import PERIOD_COLUMN
from solarshare.domain.models import MemberTariff, NetworkAccess, SimulationConfig, SimulationResults
from .tariffs import classify_tariff


def align_data(consumption: pd.DataFrame, production: pd.DataFrame):
    idx = consumption.index.intersection(production.index)
    if len(idx) == 0:
        raise ValueError("Os ficheiros não têm datas/horas em comum.")
    members = list(dict.fromkeys(
        [c for c in consumption.columns if c != PERIOD_COLUMN]
        + [c for c in production.columns if c != PERIOD_COLUMN]
    ))
    c = consumption.reindex(idx).copy()
    p = production.reindex(idx).copy()
    for member in members:
        if member not in c: c[member] = 0.0
        if member not in p: p[member] = 0.0
    c[PERIOD_COLUMN] = c.get(PERIOD_COLUMN, "Simples").fillna("Simples")
    p[PERIOD_COLUMN] = p.get(PERIOD_COLUMN, "Simples").fillna("Simples")
    return c[members + [PERIOD_COLUMN]], p[members + [PERIOD_COLUMN]], members


def run_simulation(consumption, production, config: SimulationConfig, progress_callback=None):
    c, p, members = align_data(consumption, production)
    if not members:
        raise ValueError("Não existem membros para simular.")

    fixed = config.fixed_coefficients.copy()
    if config.method == "Fixo":
        total = sum(max(v, 0) for v in fixed.values())
        fixed = ({m: 1 / len(members) for m in members} if total <= 0
                 else {m: max(fixed.get(m, 0), 0) / total for m in members})

    rows, flow_rows = [], []
    matrix = {o: {d: 0.0 for d in members} for o in members}
    total_intervals = len(c.index)
    if progress_callback: progress_callback(0, 0, total_intervals)
    progress_step = max(total_intervals // 100, 1)

    for interval_number, ts in enumerate(c.index, start=1):
        cv = c.loc[ts, members].astype(float)
        pv = p.loc[ts, members].astype(float)
        self_use = np.minimum(cv, pv)
        surplus = np.maximum(pv - cv, 0)
        deficit = np.maximum(cv - pv, 0)
        max_share = float(min(surplus.sum(), deficit.sum()))

        if config.method == "Fixo":
            requested = {m: min(max_share * fixed.get(m, 0), float(deficit[m])) for m in members}
        else:
            total_deficit = float(deficit.sum())
            requested = {m: min(max_share * float(deficit[m]) / total_deficit, float(deficit[m])) if total_deficit else 0 for m in members}

        remaining = max_share - sum(requested.values())
        for _ in range(len(members)):
            eligible = [m for m in members if deficit[m] - requested[m] > 1e-9]
            if remaining <= 1e-9 or not eligible: break
            capacity = sum(float(deficit[m] - requested[m]) for m in eligible)
            for m in eligible:
                add = min(remaining * float(deficit[m] - requested[m]) / capacity, float(deficit[m] - requested[m]))
                requested[m] += add
            remaining = max_share - sum(requested.values())

        shared = float(sum(requested.values()))
        row = {
            "Data/Hora": ts, "Mês": ts.strftime("%Y-%m"),
            "Consumo Total": float(cv.sum()), "Produção Total": float(pv.sum()),
            "Autoconsumo Total": float(self_use.sum()), "Excedente Total": float(surplus.sum()),
            "Défice Total": float(deficit.sum()), "Energia Máxima Possível": max_share,
            "Energia Partilhada Total": shared,
        }
        total_tar_interval = 0.0
        for m in members:
            tariff = config.tariffs.get(m, MemberTariff())
            period = classify_tariff(ts, tariff.tariff_type)
            price = tariff.prices.get(period, tariff.prices.get("Simples", 0.20))
            network = config.network_access.get(m, NetworkAccess("BT", config.default_tar_eur_kwh))
            member_tar = float(requested[m]) * float(network.tar_eur_kwh)
            total_tar_interval += member_tar
            row.update({
                f"Consumo {m}": float(cv[m]), f"Produção {m}": float(pv[m]),
                f"Autoconsumo {m}": float(self_use[m]), f"Excedente {m}": float(surplus[m]),
                f"Défice {m}": float(deficit[m]), f"Total recebido {m}": float(requested[m]),
                f"Nível de tensão {m}": network.voltage_level,
                f"TAR unitária {m}": float(network.tar_eur_kwh),
                f"TAR imputada {m}": member_tar,
                f"Valor energia recebida ao preço {m}": float(requested[m]) * price,
            })
        row["TAR EGAC Total"] = total_tar_interval

        for origin in members:
            sent = 0.0
            for destination in members:
                if origin == destination: continue
                energy = (float(surplus[origin]) / float(surplus.sum()) * requested[destination]) if surplus.sum() > 0 else 0.0
                matrix[origin][destination] += energy
                sent += energy
                if energy > 1e-9:
                    destination_network = config.network_access.get(destination, NetworkAccess("BT", config.default_tar_eur_kwh))
                    flow_rows.append({
                        "Data/Hora": ts, "Mês": ts.strftime("%Y-%m"), "Origem": origin,
                        "Destino": destination, "Nível de tensão destino": destination_network.voltage_level,
                        "Energia kWh": energy, "TAR unitária €/kWh": destination_network.tar_eur_kwh,
                        "TAR €": energy * destination_network.tar_eur_kwh,
                        "Valor interno €": energy * config.internal_sale_eur_kwh,
                    })
            unsold = max(float(surplus[origin]) - sent, 0)
            row[f"Excedente não partilhado {origin}"] = unsold
            row[f"Receita venda à rede {origin}"] = unsold * config.grid_sale_eur_kwh
        rows.append(row)
        if progress_callback and (interval_number == total_intervals or interval_number % progress_step == 0):
            progress_callback(int(interval_number * 100 / total_intervals), interval_number, total_intervals)

    detail = pd.DataFrame(rows)
    flows = pd.DataFrame(flow_rows)
    member_rows, diagnostic_rows = [], []
    for m in members:
        sent = sum(matrix[m][d] for d in members if d != m)
        received = sum(matrix[o][m] for o in members if o != m)
        pay_internal = received * config.internal_sale_eur_kwh
        receive_internal = sent * config.internal_sale_eur_kwh
        tar = detail[f"TAR imputada {m}"].sum()
        grid_revenue = detail[f"Receita venda à rede {m}"].sum()
        network_equivalent = detail[f"Valor energia recebida ao preço {m}"].sum()
        network = config.network_access.get(m, NetworkAccess("BT", config.default_tar_eur_kwh))
        balance = receive_internal + grid_revenue - pay_internal - tar
        member_rows.append({
            "Membro": m, "Nível de tensão": network.voltage_level, "TAR €/kWh": network.tar_eur_kwh,
            "Energia recebida kWh": received, "Energia enviada kWh": sent,
            "Paga energia interna €": pay_internal, "Recebe energia interna €": receive_internal,
            "TAR €": tar, "Receita rede €": grid_revenue,
            "Poupança na compra €": network_equivalent - pay_internal - tar,
            "Balanço CER €": balance,
        })
        prod, cons = detail[f"Produção {m}"].sum(), detail[f"Consumo {m}"].sum()
        surplus_total = detail[f"Excedente {m}"].sum()
        role = "Misto" if sent > 0 and received > 0 else "Fornecedor" if sent > 0 else "Recetor" if received > 0 else "Sem fluxo"
        diagnostic_rows.append({
            "Membro": m, "Papel": role, "Nível de tensão": network.voltage_level,
            "Consumo kWh": cons, "Produção kWh": prod, "Autoconsumo kWh": detail[f"Autoconsumo {m}"].sum(),
            "Excedente kWh": surplus_total, "Défice kWh": detail[f"Défice {m}"].sum(),
            "Enviado kWh": sent, "Recebido kWh": received,
            "Explicação": "Sem excedente após autoconsumo" if prod > 0 and surplus_total <= 1e-9 else "Fluxo calculado normalmente",
        })

    matrix_rows = []
    for o in members:
        r = {"Origem \\ Destino": o}
        r.update({d: matrix[o][d] if o != d else 0.0 for d in members})
        r["Total enviado kWh"] = sum(matrix[o][d] for d in members if d != o)
        matrix_rows.append(r)
    totals = {"Origem \\ Destino": "Total recebido kWh"}
    totals.update({d: sum(matrix[o][d] for o in members if o != d) for d in members})
    totals["Total enviado kWh"] = sum(totals[d] for d in members)
    matrix_rows.append(totals)

    monthly = detail.groupby("Mês", as_index=False).agg({
        "Consumo Total": "sum", "Produção Total": "sum", "Autoconsumo Total": "sum",
        "Energia Partilhada Total": "sum", "TAR EGAC Total": "sum",
        "Excedente Total": "sum", "Défice Total": "sum",
    })
    tc, tp = detail["Consumo Total"].sum(), detail["Produção Total"].sum()
    ts, tsh, tex = detail["Autoconsumo Total"].sum(), detail["Energia Partilhada Total"].sum(), detail["Excedente Total"].sum()
    kpis = {
        "Consumo total kWh": tc, "Produção total kWh": tp, "Autoconsumo kWh": ts,
        "Energia partilhada kWh": tsh, "Importação da rede kWh": max(tc-ts-tsh, 0),
        "Exportação à rede kWh": max(tex-tsh, 0),
        "Taxa de autoconsumo %": (ts+tsh)/tp*100 if tp else 0,
        "Cobertura do consumo %": (ts+tsh)/tc*100 if tc else 0,
        "TAR EGAC €": detail["TAR EGAC Total"].sum(),
    }
    return SimulationResults(detail, pd.DataFrame(member_rows), flows, pd.DataFrame(matrix_rows), monthly, pd.DataFrame(diagnostic_rows), kpis)
