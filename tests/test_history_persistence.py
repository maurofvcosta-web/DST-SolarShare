import tempfile
from pathlib import Path

import pandas as pd

import solarshare.storage.history as history


def test_full_state_roundtrip(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        monkeypatch.setattr(history, "DB_PATH", Path(tmp) / "history.sqlite3")
        state = {
            "consumption": pd.DataFrame({"A": [1.0, 2.0]}),
            "settings": {"method": "Proporcional"},
        }
        ident = history.save_simulation("Teste", {"Energia": 3.0}, state)
        restored = history.load_simulation(ident)
        assert restored["settings"]["method"] == "Proporcional"
        pd.testing.assert_frame_equal(restored["consumption"], state["consumption"])
        rows = history.list_simulations()
        assert rows[0][4] == 1
