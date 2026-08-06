from __future__ import annotations

import numpy as np


def draw_sankey_like(ax, flow_matrix):
    ax.clear()
    if flow_matrix is None or flow_matrix.empty or len(flow_matrix) < 2:
        ax.text(0.5, 0.5, "Calcule uma simulação para visualizar os fluxos.", ha="center", va="center")
        ax.axis("off"); return
    members = [c for c in flow_matrix.columns if c not in ("Origem \\ Destino", "Total enviado kWh")]
    origins = flow_matrix[flow_matrix["Origem \\ Destino"] != "Total recebido kWh"]
    y = {m: i for i, m in enumerate(members)}
    max_flow = max([float(origins.loc[origins["Origem \\ Destino"] == o, d].iloc[0])
                    for o in members for d in members if o != d] + [1.0])
    for m in members:
        ax.text(0.02, y[m], m, va="center", ha="left", fontweight="bold")
        ax.text(0.98, y[m], m, va="center", ha="right", fontweight="bold")
    for o in members:
        row = origins[origins["Origem \\ Destino"] == o]
        if row.empty: continue
        for d in members:
            if o == d: continue
            value = float(row[d].iloc[0])
            if value <= 0: continue
            lw = 0.5 + 10 * value / max_flow
            ax.plot([0.18, 0.82], [y[o], y[d]], linewidth=lw, alpha=0.45)
            ax.text(0.5, (y[o] + y[d]) / 2, f"{value:,.0f}", fontsize=8, ha="center")
    ax.set_xlim(0, 1); ax.set_ylim(-1, max(len(members), 1)); ax.axis("off")
    ax.set_title("Fluxos agregados de energia (kWh)")


def draw_member_map(ax, locations, members_df=None):
    ax.clear()
    if not locations:
        ax.text(0.5, 0.5, "Defina coordenadas dos membros.", ha="center", va="center")
        ax.axis("off"); return
    for member, loc in locations.items():
        ax.scatter([loc.longitude], [loc.latitude], s=100)
        ax.text(loc.longitude, loc.latitude, f"  {member}", va="center")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude"); ax.set_title("Localização dos membros")
    ax.grid(True, alpha=0.2)
