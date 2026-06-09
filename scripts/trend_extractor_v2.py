#!/usr/bin/env python3
"""
Radar Compras Trend Extractor v2
Optimized for large JSONL files - streams data instead of loading all into memory.
"""

import json
import glob
import csv
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import pandas as pd


class StreamingTrendExtractor:
    def __init__(self, jsonl_path, output_dir='./outputs', unspsc_csv=None):
        self.jsonl_path = jsonl_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Aggregators (streaming)
        self.total_processes = 0
        self.buyers = defaultdict(lambda: {'count': 0, 'monthly': defaultdict(int)})
        self.suppliers = defaultdict(lambda: {'count': 0, 'monthly': defaultdict(int)})
        self.items_amount = defaultdict(lambda: {'amount': 0.0, 'count': 0, 'desc': ''})
        self.categories = defaultdict(lambda: {'amount': 0.0, 'count': 0})
        self.item_descriptions = defaultdict(int)
        self.date_range = {'min': None, 'max': None}
        self.total_amount = 0.0

        # Load UNSPSC mappings
        self.unspsc_map = {}
        self.segment_map = {}
        if unspsc_csv:
            self._load_unspsc_csv(unspsc_csv)

    def _load_unspsc_csv(self, unspsc_csv_path):
        """Load UNSPSC product and segment classifications from CSV file."""
        print(f"📚 Loading UNSPSC classifications from {unspsc_csv_path}...")
        try:
            with open(unspsc_csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    unspsc_code = row.get('Código Producto', '').strip()
                    if unspsc_code:
                        self.unspsc_map[unspsc_code] = row.get('Nombre Producto', '')
                    seg = row.get('Código segmento', '').strip()
                    seg_name = row.get('Nombre Segmento', '').strip()
                    if seg and seg_name and seg not in self.segment_map:
                        self.segment_map[seg] = seg_name
            print(f"   Loaded {len(self.unspsc_map):,} products, {len(self.segment_map)} segments")
        except FileNotFoundError:
            print(f"   ⚠️  UNSPSC CSV not found at {unspsc_csv_path}. Proceeding with item descriptions.")
        except Exception as e:
            print(f"   ⚠️  Error loading UNSPSC CSV: {e}. Proceeding with item descriptions.")

    def get_unspsc_description(self, unspsc_id):
        """Get official UNSPSC description or fallback to stored description."""
        return self.unspsc_map.get(unspsc_id, '')

    def process_stream(self):
        """Stream through JSONL and aggregate statistics."""
        print(f"📂 Processing {self.jsonl_path}...")

        # Handle glob pattern or single file
        files = glob.glob(self.jsonl_path) if '*' in self.jsonl_path else [self.jsonl_path]
        if not files:
            raise FileNotFoundError(f"No files found matching {self.jsonl_path}")

        print(f"   Found {len(files)} file(s)")
        total_records = 0

        for filepath in sorted(files):
            print(f"   Processing {Path(filepath).name}...")
            with open(filepath, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f):
                    if i % 50000 == 0 and i > 0:
                        print(f"     {i:,} records processed...", end='\r')

                    record = json.loads(line.strip())
                    self._process_record(record)
                    total_records += 1

        print(f"✓ Processed {total_records:,} records total")
        return self

    def _process_record(self, rec):
        """Process a single OCDS record."""
        self.total_processes += 1

        # Extract date
        pub_date = rec.get('publishedDate', '')
        month = 'unknown'
        if pub_date:
            try:
                dt = pd.to_datetime(pub_date, utc=True)
                month = dt.strftime('%Y-%m')
                dt_date = dt.date()
                if self.date_range['min'] is None or dt_date < pd.to_datetime(self.date_range['min']).date():
                    self.date_range['min'] = str(dt_date)
                if self.date_range['max'] is None or dt_date > pd.to_datetime(self.date_range['max']).date():
                    self.date_range['max'] = str(dt_date)
            except Exception as e:
                month = 'unknown'

        # ===== BUYERS =====
        buyer_name = rec.get('tender', {}).get('procuringEntity', {}).get('name', 'Unknown')
        if buyer_name:
            self.buyers[buyer_name]['count'] += 1
            self.buyers[buyer_name]['monthly'][month] += 1

        # ===== AWARDS & AMOUNTS =====
        awards = rec.get('awards', [])
        total_award = 0.0
        if isinstance(awards, list):
            for award in awards:
                v = award.get('value', {})
                if v and v.get('currency') == 'GTQ':
                    total_award += v.get('amount', 0)

                # SUPPLIERS
                for supplier in award.get('suppliers', []):
                    supp_name = supplier.get('name', '')
                    if supp_name:
                        self.suppliers[supp_name]['count'] += 1
                        self.suppliers[supp_name]['monthly'][month] += 1

        self.total_amount += total_award

        # ===== ITEMS =====
        items = rec.get('tender', {}).get('items', [])
        if items and total_award > 0:
            total_qty = sum(item.get('quantity', 1) for item in items)
            if total_qty == 0:
                total_qty = 1

            for item in items:
                qty = item.get('quantity', 1)
                clf = item.get('classification', {})
                unspsc_id = clf.get('id', 'unknown')
                segment = unspsc_id[:2] if unspsc_id else 'unknown'

                # Get UNSPSC official description if available, otherwise use item description
                unspsc_desc = self.get_unspsc_description(unspsc_id)
                if unspsc_desc:
                    desc = unspsc_desc[:100]
                else:
                    desc = item.get('description', '')[:100]

                # Proportional amount
                prop_amount = (qty / total_qty) * total_award

                # Items by UNSPSC code
                self.items_amount[unspsc_id]['amount'] += prop_amount
                self.items_amount[unspsc_id]['count'] += qty
                if not self.items_amount[unspsc_id]['desc']:
                    self.items_amount[unspsc_id]['desc'] = desc

                # Categories by segment
                self.categories[segment]['amount'] += prop_amount
                self.categories[segment]['count'] += qty

                # Item descriptions
                if desc:
                    desc_upper = desc.upper()
                    self.item_descriptions[desc_upper] += qty

    def build_summary(self):
        """Build summary statistics."""
        return {
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'period': {
                'start': self.date_range['min'] or 'unknown',
                'end': self.date_range['max'] or 'unknown',
            },
            'totals': {
                'processes': self.total_processes,
                'unique_buyers': len(self.buyers),
                'unique_suppliers': len(self.suppliers),
                'total_amount_gtq': round(self.total_amount, 2),
                'total_items': int(round(sum(item['count'] for item in self.items_amount.values()))),
            }
        }

    def build_top_buyers(self):
        """Build top buyers with monthly breakdown."""
        sorted_buyers = sorted(
            self.buyers.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )[:10]

        result = []
        for rank, (name, data) in enumerate(sorted_buyers, 1):
            monthly_series = [
                {'month': month, 'processes': count}
                for month, count in sorted(data['monthly'].items())
            ]
            result.append({
                'rank': rank,
                'name': name,
                'total_processes': data['count'],
                'pct_of_total': round(data['count'] / self.total_processes * 100, 2),
                'monthly_series': monthly_series
            })

        return {'rank': result}

    def build_top_suppliers(self):
        """Build top suppliers with monthly breakdown."""
        sorted_suppliers = sorted(
            self.suppliers.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )[:10]

        result = []
        for rank, (name, data) in enumerate(sorted_suppliers, 1):
            monthly_series = [
                {'month': month, 'adjudicaciones': count}
                for month, count in sorted(data['monthly'].items())
            ]
            result.append({
                'rank': rank,
                'name': name,
                'total_adjudicaciones': data['count'],
                'pct_of_total': round(data['count'] / sum(s['count'] for s in self.suppliers.values()) * 100, 2),
                'monthly_series': monthly_series
            })

        return {'rank': result}

    def build_top_items(self):
        """Build top items by amount."""
        sorted_items = sorted(
            self.items_amount.items(),
            key=lambda x: x[1]['amount'],
            reverse=True
        )[:15]

        result = []
        for rank, (unspsc_id, data) in enumerate(sorted_items, 1):
            result.append({
                'rank': rank,
                'unspsc_id': unspsc_id,
                'description': data['desc'],
                'total_amount_gtq': round(data['amount'], 2),
                'pct_of_total': round(data['amount'] / self.total_amount * 100, 2),
                'item_count': int(round(data['count']))
            })

        return {'items': result}

    def build_top_categories(self):
        """Build top categories (UNSPSC segments)."""
        sorted_cats = sorted(
            self.categories.items(),
            key=lambda x: x[1]['amount'],
            reverse=True
        )[:15]

        result = []
        for rank, (segment, data) in enumerate(sorted_cats, 1):
            result.append({
                'rank': rank,
                'segment_code': segment,
                'segment_name': self.segment_map.get(segment, f'Segmento {segment}'),
                'total_amount_gtq': round(data['amount'], 2),
                'pct_of_total': round(data['amount'] / self.total_amount * 100, 2),
                'item_count': int(round(data['count']))
            })

        return {'categories': result}

    def build_item_descriptions(self):
        """Build top item descriptions."""
        sorted_desc = sorted(
            self.item_descriptions.items(),
            key=lambda x: x[1],
            reverse=True
        )[:20]

        total_desc = sum(self.item_descriptions.values())
        result = []
        for rank, (desc, count) in enumerate(sorted_desc, 1):
            result.append({
                'rank': rank,
                'description': desc[:100],
                'count': count,
                'pct_of_total': round(count / total_desc * 100, 2)
            })

        return {'items': result}

    def save_all(self):
        """Save all JSON outputs."""
        print("\n💾 Saving JSON outputs...\n")

        outputs = {
            'summary.json': self.build_summary(),
            'top_buyers.json': self.build_top_buyers(),
            'top_suppliers.json': self.build_top_suppliers(),
            'top_items_amount.json': self.build_top_items(),
            'top_categories.json': self.build_top_categories(),
            'item_descriptions.json': self.build_item_descriptions(),
        }

        for filename, data in outputs.items():
            filepath = self.output_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"  ✓ {filepath}")

        print(f"\n✅ All outputs saved to {self.output_dir}/")
        return self

    def run(self):
        """Execute full pipeline."""
        print("=" * 60)
        print("  Radar Compras Trend Extractor (Streaming)")
        print("=" * 60 + "\n")

        self.process_stream()
        self.save_all()

        print("\n✨ Pipeline complete!")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Extract trends from OCDS data (streaming)')
    parser.add_argument('jsonl_path', help='Path to JSONL file or glob pattern')
    parser.add_argument('--output', '-o', default='./outputs', help='Output directory')
    parser.add_argument('--unspsc', '-u', default=None, help='Path to UNSPSC CSV file (e.g., unspcs--en-espanol.csv)')

    args = parser.parse_args()

    extractor = StreamingTrendExtractor(args.jsonl_path, args.output, args.unspsc)
    extractor.run()
