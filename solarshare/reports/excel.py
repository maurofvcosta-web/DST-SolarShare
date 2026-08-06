from pathlib import Path
import pandas as pd
from solarshare.domain import SimulationResults

def export_results_excel(results: SimulationResults, path: str | Path) -> None:
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        results.members.to_excel(writer, index=False, sheet_name="Membros")
        results.monthly.to_excel(writer, index=False, sheet_name="Mensal")
        results.flow_matrix.to_excel(writer, index=False, sheet_name="Matriz Fluxos")
        results.flows.to_excel(writer, index=False, sheet_name="Fluxos")
        results.diagnostics.to_excel(writer, index=False, sheet_name="Diagnostico")
        results.detail.to_excel(writer, index=False, sheet_name="Detalhe")
