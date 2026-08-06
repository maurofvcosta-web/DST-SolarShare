from __future__ import annotations

import gzip
import json
import pickle
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

DB_PATH = Path.home() / ".solarshare" / "history.sqlite3"
STATE_VERSION = 1


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "CREATE TABLE IF NOT EXISTS simulations ("
        "id INTEGER PRIMARY KEY, created_at TEXT, name TEXT, kpis TEXT, state BLOB)"
    )

    # Migração automática de bases criadas por versões anteriores.
    columns = {row[1] for row in con.execute("PRAGMA table_info(simulations)").fetchall()}
    if "state" not in columns:
        con.execute("ALTER TABLE simulations ADD COLUMN state BLOB")
    return con


def _encode_state(state: dict[str, Any] | None) -> bytes | None:
    if state is None:
        return None
    payload = {"version": STATE_VERSION, "state": state}
    return gzip.compress(pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL))


def _decode_state(blob: bytes | None) -> dict[str, Any] | None:
    if not blob:
        return None
    payload = pickle.loads(gzip.decompress(blob))
    if not isinstance(payload, dict) or "state" not in payload:
        raise ValueError("Estado guardado inválido.")
    return payload["state"]


def save_simulation(name: str, kpis: dict, state: dict[str, Any] | None = None) -> int:
    with _connect() as con:
        cursor = con.execute(
            "INSERT INTO simulations(created_at, name, kpis, state) VALUES (?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                name,
                json.dumps(kpis, ensure_ascii=False),
                _encode_state(state),
            ),
        )
        return int(cursor.lastrowid)


def list_simulations():
    with _connect() as con:
        rows = con.execute(
            "SELECT id, created_at, name, kpis, "
            "CASE WHEN state IS NULL THEN 0 ELSE 1 END AS has_state "
            "FROM simulations ORDER BY id DESC"
        ).fetchall()
    return rows


def load_simulation(simulation_id: int) -> dict[str, Any] | None:
    with _connect() as con:
        row = con.execute(
            "SELECT state FROM simulations WHERE id = ?", (int(simulation_id),)
        ).fetchone()
    if row is None:
        raise KeyError(f"Simulação {simulation_id} não encontrada.")
    return _decode_state(row[0])


def delete_simulation(simulation_id: int) -> None:
    with _connect() as con:
        con.execute("DELETE FROM simulations WHERE id = ?", (int(simulation_id),))
