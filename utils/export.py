from __future__ import annotations

from io import BytesIO
from typing import List, Dict

import pandas as pd


def prepare_download_dataframe(rows: List[Dict[str, str]]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    if "Источник URL" in df.columns:
        df["Источник"] = df.apply(
            lambda r: f'{r.get("Источник", "")} - {r.get("Источник URL", "")}'.strip(" -"), axis=1
        )
        df = df.drop(columns=["Источник URL"])
    cols = ["Класс", "Подкласс", "Код модели", "Характеристика", "Значение", "Ед. изм.", "Источник"]
    return df[[c for c in cols if c in df.columns]]


def to_xlsx_bytes(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Характеристики", index=False)
        ws = writer.sheets["Характеристики"]
        for column_cells in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 2, 12), 60)
    return output.getvalue()
