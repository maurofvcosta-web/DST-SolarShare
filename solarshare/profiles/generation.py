from __future__ import annotations

from typing import Dict
import numpy as np
import pandas as pd

DISTRICT_LATITUDES = {
    "Aveiro": 40.64, "Beja": 38.02, "Braga": 41.55, "Bragança": 41.81,
    "Castelo Branco": 39.82, "Coimbra": 40.20, "Évora": 38.57,
    "Faro": 37.02, "Guarda": 40.54, "Leiria": 39.74, "Lisboa": 38.72,
    "Portalegre": 39.30, "Porto": 41.16, "Santarém": 39.24,
    "Setúbal": 38.52, "Viana do Castelo": 41.69, "Vila Real": 41.30,
    "Viseu": 40.66, "Açores - Ponta Delgada": 37.74,
    "Madeira - Funchal": 32.67,
}


def annual_profile(
    index: pd.DatetimeIndex,
    annual_kwh: float,
    profile: str = "Residencial",
    normalize_full_year: bool = False,
) -> np.ndarray:
    """Cria uma série de consumo de 15 minutos a partir de um valor anual.

    Perfis suportados: Residencial, Indústria, Escola, Hotel e Uniforme.
    O quarto argumento é mantido por compatibilidade com a interface.
    """
    if annual_kwh <= 0 or len(index) == 0:
        return np.zeros(len(index), dtype=float)

    hour = index.hour.to_numpy() + index.minute.to_numpy() / 60.0
    weekday = index.dayofweek.to_numpy()
    is_weekday = weekday < 5

    if profile == "Indústria":
        weights = np.where(
            is_weekday,
            np.where((hour >= 7) & (hour < 19), 1.8, 0.35),
            0.25,
        )
    elif profile == "Escola":
        weights = np.where(
            is_weekday & (hour >= 8) & (hour < 18),
            1.9,
            0.12,
        )
    elif profile == "Hotel":
        weights = (
            0.55
            + 0.55 * np.exp(-((hour - 8) / 2.3) ** 2)
            + 0.85 * np.exp(-((hour - 20) / 3.0) ** 2)
        )
    elif profile == "Uniforme":
        weights = np.ones(len(index), dtype=float)
    else:  # Residencial
        weights = (
            0.20
            + 0.55 * np.exp(-((hour - 8) / 2.0) ** 2)
            + 1.00 * np.exp(-((hour - 20) / 2.8) ** 2)
        )
        weights *= np.where(is_weekday, 1.0, 1.12)

    weights = np.maximum(np.asarray(weights, dtype=float), 0.0)
    total_weight = float(weights.sum())
    if total_weight <= 0:
        return np.zeros(len(index), dtype=float)

    year = int(index[0].year)
    full_intervals = int(
        (pd.Timestamp(year + 1, 1, 1) - pd.Timestamp(year, 1, 1)).total_seconds() / 900
    )
    period_fraction = min(len(index) / full_intervals, 1.0)
    energy_for_period = annual_kwh if normalize_full_year else annual_kwh * period_fraction
    return energy_for_period * weights / total_weight


def production_annual_profile(
    index: pd.DatetimeIndex,
    annual_kwh: float,
    profile: str = "Perfil local por distrito",
    district: str = "Braga",
    manual_distribution: Dict[str, float] | None = None,
) -> np.ndarray:
    """Cria uma série FV de 15 minutos a partir de um valor anual.

    Modos:
    - Perfil local por distrito: curva solar sintética dependente da latitude;
    - Solar simplificado: curva solar genérica;
    - Uniforme: produção constante ao longo de todos os intervalos;
    - Distribuição manual diária: reparte a energia por quatro blocos horários.
    """
    if annual_kwh <= 0 or len(index) == 0:
        return np.zeros(len(index), dtype=float)

    hour = index.hour.to_numpy() + index.minute.to_numpy() / 60
    day = index.dayofyear.to_numpy()

    if profile == "Perfil local por distrito":
        latitude = DISTRICT_LATITUDES.get(district, DISTRICT_LATITUDES["Braga"])
        lat_r = np.deg2rad(latitude)
        decl = np.deg2rad(23.44) * np.sin(2 * np.pi * (284 + day) / 365.0)
        cos_h0 = np.clip(-np.tan(lat_r) * np.tan(decl), -1, 1)
        h0 = np.arccos(cos_h0)
        day_length = 24 * h0 / np.pi
        sunrise = 12 - day_length / 2
        sunset = 12 + day_length / 2
        phase = np.pi * (hour - sunrise) / np.maximum(sunset - sunrise, 0.1)
        weights = np.where(
            (hour >= sunrise) & (hour <= sunset),
            np.maximum(np.sin(np.clip(phase, 0, np.pi)), 0),
            0,
        )
        seasonal = np.maximum(0.65 + 0.35 * np.sin(2 * np.pi * (day - 80) / 365.25), 0.2)
        weights *= seasonal
    elif profile == "Distribuição manual diária":
        dist = manual_distribution or {"Manhã": 20, "Meio-dia": 50, "Tarde": 30, "Noite": 0}
        blocks = [
            ((hour >= 6) & (hour < 10), float(dist.get("Manhã", 0))),
            ((hour >= 10) & (hour < 15), float(dist.get("Meio-dia", 0))),
            ((hour >= 15) & (hour < 19), float(dist.get("Tarde", 0))),
            (((hour >= 19) | (hour < 6)), float(dist.get("Noite", 0))),
        ]
        weights = np.zeros(len(index), dtype=float)
        for mask, percentage in blocks:
            count = int(mask.sum())
            if count > 0 and percentage > 0:
                weights[mask] = percentage / count
        seasonal = np.maximum(0.65 + 0.35 * np.sin(2 * np.pi * (day - 80) / 365.25), 0.2)
        weights *= seasonal
    elif profile == "Uniforme":
        weights = np.ones(len(index), dtype=float)
    else:
        daylight = np.maximum(np.sin(np.pi * (hour - 6) / 12), 0)
        seasonal = np.maximum(0.65 + 0.35 * np.sin(2 * np.pi * (day - 80) / 365.25), 0.2)
        weights = daylight * seasonal

    weights = np.maximum(np.asarray(weights, dtype=float), 0)
    if weights.sum() == 0:
        return np.zeros(len(index), dtype=float)

    year = int(index[0].year)
    full_intervals = int((pd.Timestamp(year + 1, 1, 1) - pd.Timestamp(year, 1, 1)).total_seconds() / 900)
    period_fraction = min(len(index) / full_intervals, 1.0)
    return annual_kwh * period_fraction * weights / weights.sum()


