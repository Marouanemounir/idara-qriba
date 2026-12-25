"""Quick structural profile of every raw spreadsheet (sheets, header rows, sample)."""
import sys
from pathlib import Path

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

for f in sorted(RAW.rglob("*")):
    if f.suffix.lower() not in {".xls", ".xlsx"}:
        continue
    print(f"\n######## {f.relative_to(RAW)}  ({f.stat().st_size:,} o)")
    try:
        sheets = pd.read_excel(f, sheet_name=None, header=None, dtype=str)
    except Exception as exc:  # keep going on broken files
        print("  ERREUR", exc)
        continue
    for name, df in sheets.items():
        df = df.dropna(how="all").dropna(axis=1, how="all")
        print(f"  [{name}] {df.shape[0]} lignes x {df.shape[1]} colonnes")
        with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 30):
            print(df.head(int(sys.argv[1]) if len(sys.argv) > 1 else 6).to_string())
