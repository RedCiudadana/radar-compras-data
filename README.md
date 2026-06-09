# Radar Compras Data

Analysis workspace for Guatemala's public procurement data in the [Open Contracting Data Standard (OCDS)](https://standard.open-contracting.org/) format, sourced from [GuateCompras / MINFIN](https://guatecompras.gt).

Maintained by [Red Ciudadana](https://redciudadana.org).

---

## Folder structure

```
radar-compras-data/
├── data/
│   ├── raw/          # gitignored — large JSONL files, download separately (see below)
│   ├── reference/    # committed — small reference datasets (UNSPSC taxonomy)
│   └── output/       # gitignored — generated CSV/JSON outputs
├── notebooks/        # Jupyter notebooks for exploration and analysis
├── scripts/          # Standalone Python scripts (pipelines, generators)
├── ocds-lab/         # OCDS schema tooling (Node.js + Python)
├── laws/             # Guatemala public contracting law PDFs (reference)
├── pyproject.toml    # Python environment (managed with uv)
└── requirements.txt  # Pinned dependencies
```

---

## Quickstart

### 1. Install uv
Check instructions:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Clone and set up environment

```bash
git clone https://github.com/redciudadana/radar-compras-data.git
cd radar-compras-data
uv sync
```

### 3. Download raw data

The raw OCDS bulk files are too large for git. Place them in `data/raw/`. Check https://data.open-contracting.org/en/publication/142 or https://ocds.guatecompras.gt/api-ocds. 

```bash
mkdir -p data/raw/guatemala_ocds

wget -O data/raw/guatemala_ocds/2026.jsonl.gz https://data.open-contracting.org/en/publication/142/download?name=2026.jsonl.gz
gunzip data/raw/guatemala_ocds/2026.jsonl.gz
```

Reference data (`data/reference/unspcs--en-espanol.csv`) is already in the repo — no download needed.

### 4. Launch Jupyter

```bash
uv run jupyter lab
```

Open `notebooks/` to explore the analysis notebooks.

---

## Notebooks

| Notebook | Purpose |
|----------|---------|
| `notebooks/EDA.ipynb` | Schema exploration — understand OCDS field structure |
| `notebooks/analisis_2026.ipynb` | Full statistical analysis — trends, top buyers/suppliers, UNSPSC categories |
| `notebooks/segmentacion_entidades.ipynb` | Entity segmentation — entity × UNSPSC family purchase matrix |

All notebooks stream data from `data/raw/` — set `N_RECORDS = 5000` at the top for fast exploration on a sample.

---

## Scripts

### Production pipeline

```bash
# Extract chart-ready JSON outputs (buyers, suppliers, items, categories)
uv run scripts/trend_extractor_v2.py
```

Outputs 6 JSON files to `data/output/`:
- `summary.json`, `top_buyers.json`, `top_suppliers.json`
- `top_items_amount.json`, `top_categories.json`, `item_descriptions.json`

See `scripts/README.md` for full CLI options and Chart.js integration guide.

### Data generators

```bash
# Generate entity × UNSPSC family matrix CSV
uv run scripts/generate_segmentacion.py
# → data/output/entidades_unspsc_familias_2026.csv

# Generate procurement analysis summary JSON
uv run scripts/generate_analisis.py
# → data/output/analisis_summary_2026.json

# Sample runs (faster, for testing)
uv run scripts/generate_segmentacion.py --limit 10000
uv run scripts/generate_analisis.py --limit 10000 --top 20
```

### Entity data

```bash
# Deduplicate scraped entity registry
uv run scripts/json_to_jsonl.py
# → scripts/entidades_unique.jsonl
```

---

## Data sources

| Dataset | Location | Notes |
|---------|----------|-------|
| OCDS 2026 bulk | `data/raw/guatemala_ocds/2026.jsonl` | ~143K records, gitignored |
| UNSPSC taxonomy (Spanish) | `data/reference/unspcs--en-espanol.csv` | 49K product codes, committed |
| Entity registry | `scripts/entidades.jsonl` | 4,507 GuateCompras buying units, committed |
| Legal framework | `laws/` | Decree 57-92 and annotated version |

---

## ocds-lab (schema tooling)

```bash
cd ocds-lab
npm install

# Merge all OCDS extension schemas
python merge_schemas.py
# → ocds-lab/merged-schema.json

# Optionally generate TypeScript types
npx json-schema-to-typescript merged-schema.json -o merged-schema.d.ts
```

---

## Contributing

1. Fork → branch → PR
2. Run `uv sync` to install dependencies
3. Keep notebooks clean — data generation logic belongs in `scripts/`, not notebook cells
4. `data/raw/` and `data/output/` are gitignored — never commit large data files
