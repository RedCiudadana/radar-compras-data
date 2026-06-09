"""
Produce entidades_unspsc_familias_2026.csv — entity × UNSPSC family purchase matrix.

Inputs:
    data/raw/guatemala_ocds/2026.jsonl
    data/reference/unspcs--en-espanol.csv
    scripts/entidades.jsonl

Output:
    data/output/entidades_unspsc_familias_2026.csv
    N rows (entities) × M columns (3 metadata + UNSPSC family counts)

Usage:
    uv run scripts/generate_segmentacion.py
    uv run scripts/generate_segmentacion.py --limit 10000
"""

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
DATA_FILE = ROOT / "data/raw/guatemala_ocds/2026.jsonl"
UNSPSC_FILE = ROOT / "data/reference/unspcs--en-espanol.csv"
ENTIDADES_FILE = ROOT / "scripts/entidades.jsonl"
OUTPUT_FILE = ROOT / "data/output/entidades_unspsc_familias_2026.csv"


def normalizar(texto):
    if not isinstance(texto, str):
        return ""
    texto = texto.upper().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", texto)


def hacer_hash(texto):
    return hashlib.sha1(normalizar(texto).encode()).hexdigest()[:10]


def stream_records(path, n=None):
    with open(path) as f:
        for i, line in enumerate(f):
            if n is not None and i >= n:
                break
            line = line.strip()
            if line:
                yield json.loads(line)


def main(limit=None):
    print("Loading UNSPSC taxonomy...")
    unspsc_raw = pd.read_csv(UNSPSC_FILE)
    fam_nombres = (
        unspsc_raw[["Código Familia", "Nombre Familia"]]
        .drop_duplicates()
        .set_index("Código Familia")["Nombre Familia"]
        .to_dict()
    )
    prod_to_fam = (
        unspsc_raw[["Código Producto", "Código Familia"]]
        .drop_duplicates(subset="Código Producto")
        .set_index("Código Producto")["Código Familia"]
        .to_dict()
    )
    fam_valid = set(fam_nombres.keys())

    print(f"Streaming OCDS records from {DATA_FILE} ...")
    item_rows = []
    for rec in stream_records(DATA_FILE, n=limit):
        buyer_name = rec.get("buyer", {}).get("name", "")

        gcuc_entidad_id = None
        for party in rec.get("parties", []):
            if "buyer" not in party.get("roles", []):
                continue
            idf = party.get("identifier", {})
            if idf.get("scheme") == "GT-GCUC":
                raw_id = str(idf.get("id", ""))
                gcuc_entidad_id = raw_id.split("-")[0]
                break

        for item in rec.get("tender", {}).get("items", []):
            clf = item.get("classification", {})
            code_str = str(clf.get("id", "")).strip()
            if not code_str or len(code_str) != 8:
                continue
            try:
                prod_code = int(code_str)
            except ValueError:
                continue
            fam_code = int(str(prod_code)[:4])
            if fam_code not in fam_valid:
                continue
            item_rows.append(
                {
                    "buyer_name": buyer_name,
                    "gcuc_entidad_id": gcuc_entidad_id,
                    "fam_code": fam_code,
                }
            )

    print(f"  {len(item_rows):,} item rows extracted")
    df_mapped = pd.DataFrame(item_rows)

    print("Building entity × family matrix...")
    counts = (
        df_mapped.groupby(["buyer_name", "gcuc_entidad_id", "fam_code"], dropna=False)
        .size()
        .reset_index(name="n")
    )

    matriz = counts.pivot_table(
        index=["buyer_name", "gcuc_entidad_id"],
        columns="fam_code",
        values="n",
        fill_value=0,
        aggfunc="sum",
    )
    matriz.columns = [f"fam_{c}" for c in matriz.columns]
    matriz = matriz.reset_index()
    matriz["nombre_hash"] = matriz["buyer_name"].apply(hacer_hash)

    cols_meta = ["buyer_name", "gcuc_entidad_id", "nombre_hash"]
    cols_fam = [c for c in matriz.columns if c.startswith("fam_")]
    matriz = matriz[cols_meta + cols_fam]

    rename_map = {
        f"fam_{code}": f"{code} – {fam_nombres.get(code, str(code))}"
        for code in [int(c.split("_")[1]) for c in cols_fam]
    }
    rename_map.update({"buyer_name": "nombre_entidad", "gcuc_entidad_id": "entidad_id"})
    export_df = matriz.rename(columns=rename_map)

    fam_cols_export = [c for c in export_df.columns if " – " in c]
    export_df["_total"] = export_df[fam_cols_export].sum(axis=1)
    export_df = export_df.sort_values("_total", ascending=False).drop(columns="_total")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    export_df.to_csv(OUTPUT_FILE, index=False)
    print(f"Written: {OUTPUT_FILE}  ({export_df.shape[0]} entities × {len(fam_cols_export)} families)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate entity × UNSPSC family matrix")
    parser.add_argument("--limit", type=int, default=None, help="Max OCDS records (default: all)")
    args = parser.parse_args()
    main(limit=args.limit)
