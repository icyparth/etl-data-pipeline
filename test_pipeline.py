import csv
import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from pipeline import run, transform


class PipelineTests(unittest.TestCase):
    def test_validation(self):
        rows, rejected, duplicates = transform([
            {'id': 1, 'title': 'A', 'category': 'HOME', 'price': 1},
            {'id': 1, 'title': 'B', 'category': 'home', 'price': 2},
            {'id': 2, 'title': '', 'category': 'home', 'price': 3},
        ])
        self.assertEqual(rows, [(1, 'B', 'home', 2.0)])
        self.assertEqual(len(rejected), 1)
        self.assertEqual(duplicates, 1)

    def test_demo_and_repeat(self):
        with tempfile.TemporaryDirectory() as directory:
            result = run('data/products.csv', 'data/products.json', directory)
            self.assertEqual(result, {'accepted_unique': 5, 'rejected': 3, 'duplicates': 1, 'report_categories': 3})
            run('data/products.csv', 'data/products.json', directory)
            with closing(sqlite3.connect(Path(directory) / 'products.db')) as db, db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM products').fetchone()[0], 5)
                self.assertEqual(db.execute('SELECT price FROM products WHERE id=2').fetchone()[0], 4)
            with open(Path(directory) / 'report.csv') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 3)
            self.assertEqual(len(json.loads((Path(directory) / 'rejected.json').read_text())), 3)


if __name__ == '__main__':
    unittest.main()
