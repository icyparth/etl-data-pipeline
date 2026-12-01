"""Ingest CSV and JSON, validate records, upsert into SQLite and export a report."""
import argparse
import csv
import json
import logging
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen


def extract(csv_path, json_path, api_url=None):
    with open(csv_path, encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)
    with open(json_path, encoding='utf-8') as f:
        records = json.load(f)
    if not isinstance(records, list):
        raise ValueError('JSON input must be a list of records')
    yield from records
    if api_url:
        with urlopen(api_url, timeout=10) as response:
            records = json.load(response)
        if not isinstance(records, list):
            raise ValueError('API response must be a JSON array')
        yield from records


def transform(records):
    clean, rejected, duplicates = {}, [], 0
    for index, row in enumerate(records, 1):
        try:
            if not isinstance(row, dict):
                raise ValueError('record is not an object')
            item_id = int(row['id'])
            name = str(row['title'] or '').strip()
            category = str(row['category'] or '').strip().lower()
            price = float(row['price'])
            if item_id <= 0 or not name or not category or not math.isfinite(price) or price < 0:
                raise ValueError('invalid id, title, category or price')
            if item_id in clean:
                duplicates += 1
            clean[item_id] = (item_id, name, category, round(price, 2))
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            rejected.append({'row': index, 'reason': str(exc), 'record': row})
    return list(clean.values()), rejected, duplicates


def load_and_report(rows, db_path, report_path):
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL CHECK(price >= 0))')
        db.executemany('INSERT INTO products VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, category=excluded.category, price=excluded.price', rows)
        report = db.execute('SELECT category, COUNT(*), ROUND(AVG(price),2), ROUND(SUM(price),2) FROM products GROUP BY category ORDER BY category').fetchall()
    with open(report_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['category', 'product_count', 'average_price', 'total_price'])
        writer.writerows(report)
    return report


def run(csv_path, json_path, output, api_url=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows, rejected, duplicates = transform(extract(csv_path, json_path, api_url))
    report = load_and_report(rows, output / 'products.db', output / 'report.csv')
    (output / 'rejected.json').write_text(json.dumps(rejected, indent=2), encoding='utf-8')
    summary = {'accepted_unique': len(rows), 'rejected': len(rejected), 'duplicates': duplicates, 'report_categories': len(report)}
    with (output / 'pipeline.log').open('a', encoding='utf-8') as log:
        from datetime import datetime, timezone
        log.write(f'{datetime.now(timezone.utc).isoformat()} {json.dumps(summary)}\n')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', default='data/products.csv')
    parser.add_argument('--json', default='data/products.json')
    parser.add_argument('--api', help='Optional trusted API returning objects with id,title,category,price')
    parser.add_argument('--output', default='output')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        print(json.dumps(run(args.csv, args.json, args.output, args.api), indent=2))
    except (OSError, ValueError, sqlite3.Error) as exc:
        logging.error('Pipeline failed: %s', exc)
        raise SystemExit(1)
