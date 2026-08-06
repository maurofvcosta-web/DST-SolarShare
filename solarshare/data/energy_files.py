from __future__ import annotations

from pathlib import Path
import pandas as pd

PERIOD_COLUMN = "Período Tarifário"

def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def read_energy_file(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() in {".xlsx", ".xlsm", ".xls"}:
        df = pd.read_excel(path)
    elif path.suffix.lower() == ".csv":
        df = pd.read_csv(path, sep=None, engine="python")
    else:
        raise ValueError("Formato não suportado. Use XLSX, XLS ou CSV.")

    df = _normalise_columns(df)
    if "Data/Hora" not in df.columns:
        raise ValueError("O ficheiro tem de incluir a coluna 'Data/Hora'.")

    if "Hora" in df.columns:
        dates = pd.to_datetime(df["Data/Hora"], errors="coerce", dayfirst=True)
        times = df["Hora"].astype(str).str.replace(".0", "", regex=False).str.strip()
        times = times.apply(lambda x: x if ":" in x else x.zfill(4)[:2] + ":" + x.zfill(4)[2:4])
        index = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + times, errors="coerce")
        df = df.drop(columns=["Data/Hora", "Hora"])
    else:
        index = pd.to_datetime(df.pop("Data/Hora"), errors="coerce", dayfirst=True)

    df.index = pd.DatetimeIndex(index, name="Data/Hora")
    df = df.loc[~df.index.isna()].sort_index()
    df = df[~df.index.duplicated(keep="first")]

    if PERIOD_COLUMN not in df.columns:
        df[PERIOD_COLUMN] = "Simples"
    df[PERIOD_COLUMN] = df[PERIOD_COLUMN].astype(str).str.strip().replace("", "Simples")

    for col in [c for c in df.columns if c != PERIOD_COLUMN]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).clip(lower=0)

    return df


