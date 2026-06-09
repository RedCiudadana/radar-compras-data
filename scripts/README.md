# Radar Compras Trend Extractor

Extracts procurement trends from OCDS Guatemala data and outputs JSON files ready for charting.

## Quick Start

```bash
# Run the extractor with UNSPSC classification names
python3 scripts/trend_extractor_v2.py "guatemala_bulk_2026.jsonl/2026.jsonl" --output outputs --unspsc unspcs--en-espanol.csv

# Or without UNSPSC (falls back to item descriptions)
python3 scripts/trend_extractor_v2.py "guatemala_bulk_2026.jsonl/2026.jsonl" --output outputs

# Outputs appear in ./outputs/
ls -lh outputs/
```

## UNSPSC Classification Enhancement

The script can cross-reference procurement items with the official **UNSPSC** (UN Standard Products and Services Code) classification system using a CSV mapping file.

### Running with UNSPSC

```bash
python3 scripts/trend_extractor_v2.py "guatemala_bulk_2026.jsonl/2026.jsonl" \
  --output outputs \
  --unspsc unspcs--en-espanol.csv
```

### What This Does

- Loads 49,022+ UNSPSC product/service classifications
- For each item in procurement data, looks up the official classification name
- Uses **official UNSPSC description** in outputs instead of truncated item descriptions
- Falls back to item description if UNSPSC code not found

### Example

**Before (item description):**
```json
"description": "MEJORAMIENTO CAMINO RURAL SECTOR EL PORTON..."
```

**After (UNSPSC classification):**
```json
"description": "Servicio de mantenimiento de calles y carreteras"
```

This creates more consistent, standardized descriptions suitable for analysis and charting.

## Output Files

### 1. **summary.json**
Overall statistics and date range.
```json
{
  "period": { "start": "2026-01-02", "end": "2026-04-08" },
  "totals": {
    "processes": 143233,
    "unique_buyers": 546,
    "unique_suppliers": 7940,
    "total_amount_gtq": 50222443389.64
  }
}
```

### 2. **top_buyers.json**
Top 10 buyers with monthly breakdown for trend charts.
```json
{
  "rank": [
    {
      "rank": 1,
      "name": "INSTITUTO GUATEMALTECO DE SEGURIDAD SOCIAL -IGSS-",
      "total_processes": 92460,
      "pct_of_total": 64.55,
      "monthly_series": [
        { "month": "2026-01", "processes": 16106 },
        { "month": "2026-02", "processes": 21406 },
        { "month": "2026-03", "processes": 43246 },
        { "month": "2026-04", "processes": 11702 }
      ]
    }
  ]
}
```

### 3. **top_suppliers.json**
Top 10 suppliers with monthly adjudication trend.
- Same structure as buyers but with `adjudicaciones` instead of `processes`

### 4. **top_items_amount.json**
Top 15 items (UNSPSC codes) ranked by total spending amount. Uses official UNSPSC descriptions.
```json
{
  "items": [
    {
      "rank": 1,
      "unspsc_id": "72141003",
      "description": "Servicio de mantenimiento de calles y carreteras",
      "total_amount_gtq": 7469277293.70,
      "pct_of_total": 14.87,
      "item_count": 8034341
    }
  ]
}
```

### 5. **top_categories.json**
Top 15 UNSPSC segments (2-digit categories) by amount.
- Includes `segment_code`, `segment_name`, amounts, and item counts

### 6. **item_descriptions.json**
Top 20 item descriptions by frequency.
```json
{
  "items": [
    {
      "rank": 1,
      "description": "MEDICINAS INYECTABLES",
      "count": 5234,
      "pct_of_total": 3.42
    }
  ]
}
```

## Chart Integration

Each JSON file is designed for direct consumption by charting libraries:

### Chart.js Example
```javascript
// Load data
const response = await fetch('outputs/top_buyers.json');
const data = await response.json();
const topBuyer = data.rank[0];

// Create line chart for monthly trend
new Chart(ctx, {
  type: 'line',
  data: {
    labels: topBuyer.monthly_series.map(m => m.month),
    datasets: [{
      label: topBuyer.name,
      data: topBuyer.monthly_series.map(m => m.processes),
      borderColor: '#c0392b'
    }]
  }
});
```

### Simple HTML + Chart.js Dashboard
```html
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<div>
  <h2>Top 5 Buyers</h2>
  <canvas id="buyersChart"></canvas>
</div>

<script>
async function loadChart() {
  const response = await fetch('outputs/top_buyers.json');
  const data = await response.json();
  
  new Chart(document.getElementById('buyersChart'), {
    type: 'bar',
    data: {
      labels: data.rank.slice(0, 5).map(b => b.name),
      datasets: [{
        label: 'Procesos',
        data: data.rank.slice(0, 5).map(b => b.total_processes),
        backgroundColor: '#2980b9'
      }]
    }
  });
}
loadChart();
</script>
```

## Key Insights from Latest Run

- **Top Buyer**: IGSS (92,460 processes, 64.5%)
  - Peak in March 2026: 43,246 processes
  - Sharp drop in April: 11,702 processes

- **Top Spending Item**: "Servicio de mantenimiento de calles y carreteras" (72141003)
  - Q7.47B (14.87% of total)
  - 8M units

- **Top Spending Category**: Infrastructure (segment 72) = Q17.06B (34%)

- **Date Range**: 2026-01-02 to 2026-04-08

- **UNSPSC**: Descriptions now standardized using official UN classification codes (49,022+ mappings)

## Performance

- Processes ~143K records in ~15 seconds
- Memory-efficient streaming (doesn't load all data into RAM)
- Outputs ~18 KB of JSON files

## Usage with Cloud

To publish outputs to AWS S3 or Cloudflare R2:

```bash
# After running extractor:
aws s3 sync outputs/ s3://your-bucket/trends/

# Or with Cloudflare:
wrangler publish  # (if using Workers)
```

Then serve from CDN and load via web:
```javascript
fetch('https://your-cdn.com/trends/top_buyers.json')
```

## Next Steps

1. **Create web dashboard** using the JSON files
2. **Schedule monthly runs** with cron or cloud function
3. **Publish outputs** to static hosting (S3, GitHub Pages, Cloudflare)
4. **Add real-time updates** with webhooks from GuateCompras API
