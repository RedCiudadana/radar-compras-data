"""
Produce analisis_summary_2026.json — key procurement statistics for 2026.

Inputs:
    data/raw/guatemala_ocds/2026.jsonl

Output:
    data/output/analisis_summary_2026.json
    Keys: total_procesos, monto_total_gtq, top_compradores, top_proveedores,
          por_mes, por_metodo, top_categorias_unspsc_segmento

Usage:
    uv run scripts/generate_analisis.py
    uv run scripts/generate_analisis.py --limit 10000
    uv run scripts/generate_analisis.py --top 20
"""

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_FILE = ROOT / "data/raw/guatemala_ocds/2026.jsonl"
OUTPUT_FILE = ROOT / "data/output/analisis_summary_2026.json"


def stream_records(path, n=None):
    with open(path) as f:
        for i, line in enumerate(f):
            if n is not None and i >= n:
                break
            line = line.strip()
            if line:
                yield json.loads(line)


def extract_award_amount_gtq(awards):
    if not isinstance(awards, list):
        return 0.0
    total = 0.0
    for a in awards:
        v = a.get("value", {})
        if isinstance(v, dict) and v.get("currency") == "GTQ":
            total += v.get("amount", 0) or 0
    return total


def main(limit=None, top_n=10):
    print(f"Streaming from {DATA_FILE} ...")

    total = 0
    monto_total = 0.0
    compradores: Counter = Counter()
    proveedores: Counter = Counter()
    por_mes: Counter = Counter()
    por_metodo: Counter = Counter()
    categorias_unspsc: Counter = Counter()

    for rec in stream_records(DATA_FILE, n=limit):
        total += 1

        tender = rec.get("tender", {})
        buyer = tender.get("procuringEntity", {}).get("name", "") or rec.get("buyer", {}).get("name", "")
        if buyer:
            compradores[buyer] += 1

        awards = rec.get("awards", [])
        monto_total += extract_award_amount_gtq(awards)

        for a in awards if isinstance(awards, list) else []:
            for s in a.get("suppliers", []):
                name = s.get("name", "")
                if name:
                    proveedores[name] += 1

        pub_date = rec.get("publishedDate") or rec.get("date", "")
        if pub_date and len(pub_date) >= 7:
            por_mes[pub_date[:7]] += 1

        metodo = tender.get("procurementMethod", "") or tender.get("procurementMethodDetails", "")
        if metodo:
            por_metodo[metodo] += 1

        for item in tender.get("items", []):
            clf = item.get("classification", {})
            code = str(clf.get("id", "")).strip()
            if code and len(code) >= 2:
                categorias_unspsc[code[:2]] += 1

    print(f"  Processed {total:,} records")

    summary = {
        "total_procesos": total,
        "monto_total_gtq": round(monto_total, 2),
        "top_compradores": [
            {"nombre": k, "procesos": v}
            for k, v in compradores.most_common(top_n)
        ],
        "top_proveedores": [
            {"nombre": k, "procesos": v}
            for k, v in proveedores.most_common(top_n)
        ],
        "por_mes": [
            {"mes": k, "procesos": v}
            for k, v in sorted(por_mes.items())
        ],
        "por_metodo": [
            {"metodo": k, "procesos": v}
            for k, v in por_metodo.most_common()
        ],
        "top_categorias_unspsc_segmento": [
            {"segmento": k, "items": v}
            for k, v in categorias_unspsc.most_common(top_n)
        ],
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"Written: {OUTPUT_FILE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate procurement analysis summary JSON")
    parser.add_argument("--limit", type=int, default=None, help="Max OCDS records (default: all)")
    parser.add_argument("--top", type=int, default=10, help="Top N buyers/suppliers (default: 10)")
    args = parser.parse_args()
    main(limit=args.limit, top_n=args.top)
