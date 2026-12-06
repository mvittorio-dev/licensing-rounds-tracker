"""One Excel workbook with everything a bid team usually asks for (needs openpyxl)."""
from __future__ import annotations

import pandas as pd


def _naive(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "geometry" in out:
        out = pd.DataFrame(out.drop(columns="geometry"))
    return out


def to_excel(path, rounds: pd.DataFrame, **sheets) -> str:
    """Write ``rounds`` plus any other tables passed as keyword arguments (one sheet each)."""
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        _naive(rounds).to_excel(xw, sheet_name="rounds", index=False)
        for name, df in sheets.items():
            if df is not None and len(df):
                _naive(df).to_excel(xw, sheet_name=name[:31], index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "B2"
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 60)
    return str(path)
