from __future__ import annotations

import pandas as pd

def classify_tariff(ts: pd.Timestamp, tariff_type: str) -> str:
    h = ts.hour + ts.minute / 60
    if tariff_type == "Bi-horário":
        return "Vazio" if h >= 22 or h < 8 else "Fora de vazio"
    if tariff_type == "Tetra-horário":
        if h >= 22 or h < 6: return "Super vazio"
        if 6 <= h < 8: return "Vazio normal"
        if 9 <= h < 11 or 18 <= h < 21: return "Ponta"
        return "Cheias"
    return "Simples"


