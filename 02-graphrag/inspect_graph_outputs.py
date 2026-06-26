import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(r"D:\gr_enquetes\02-graphrag")
OUTPUT_DIR = BASE_DIR / "output"


def inspect_parquet():
    docs_path = OUTPUT_DIR / "documents.parquet"
    units_path = OUTPUT_DIR / "text_units.parquet"

    print("=== documents.parquet ===")
    if docs_path.exists():
        df_docs = pd.read_parquet(docs_path)
        print("Columns:", df_docs.columns.tolist())
        with pd.option_context("display.max_colwidth", 200):
            print(df_docs.head(5))

        # Filtre sur ICSID / Zenith / Tunisia
        mask = df_docs.apply(
            lambda row: any(
                s in str(row).upper()
                for s in ["ZENITH", "TUNISIA", "ICSID", "ARB/23/18", "REPUBLIC OF TUNISIA"]
            ),
            axis=1,
        )
        df_docs_zenith = df_docs[mask]
        print("\n[documents.parquet] Rows mentioning Zenith / Tunisia / ICSID:")
        print(df_docs_zenith.head(20))

    else:
        print("documents.parquet not found")

    print("\n=== text_units.parquet ===")
    if units_path.exists():
        df_units = pd.read_parquet(units_path)
        print("Columns:", df_units.columns.tolist())
        with pd.option_context("display.max_colwidth", 200):
            print(df_units.head(5))

        mask_u = df_units.apply(
            lambda row: any(
                s in str(row).upper()
                for s in ["ZENITH", "TUNISIA", "ICSID", "ARB/23/18", "REPUBLIC OF TUNISIA"]
            ),
            axis=1,
        )
        df_units_zenith = df_units[mask_u]
        print("\n[text_units.parquet] Units mentioning Zenith / Tunisia / ICSID:")
        print(df_units_zenith.head(20))

        # Si une colonne JSON potentielle existe, on la décode
        for col in df_units.columns:
            if any(k in col.lower() for k in ["graph", "metadata", "covariate"]):
                print(f"\nTrying to decode JSON-like column: {col}")
                sample = df_units[col].dropna().head(5)
                for i, val in enumerate(sample, start=1):
                    print(f"\nRow {i}:")
                    try:
                        parsed = json.loads(val) if isinstance(val, str) else val
                        print(parsed)
                    except Exception as e:
                        print("Not JSON / parse error:", e, "value:", val)

    else:
        print("text_units.parquet not found")


if __name__ == "__main__":
    inspect_parquet()