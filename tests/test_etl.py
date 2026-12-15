from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from etl import ROOT
from etl.generate_sample import generate, sample
from etl.load import load_to_sqlite
from etl.run_etl import run
from etl.transform import COUNTS, rates, summarize, transform


class TestPipeline(unittest.TestCase):
    def test_snapshots_and_weighted_rates(self):
        raw = sample()
        self.assertEqual(len(raw), 33)
        mart = transform(raw)
        self.assertEqual(len(mart), 6)
        self.assertEqual(mart[COUNTS].sum().tolist(), [32, 16, 7])
        pd.testing.assert_frame_equal(transform(raw.drop_duplicates()), mart)
        self.assertEqual(
            summarize(mart, "rep").values.tolist(),
            [
                ["A", 12, 8, 3, "66.7%", "37.5%"],
                ["B", 12, 5, 3, "41.7%", "60.0%"],
                ["C", 8, 3, 1, "37.5%", "33.3%"],
            ],
        )
        self.assertEqual(
            summarize(mart, "month").values.tolist(),
            [
                ["2025-01", 18, 9, 4, "50.0%", "44.4%"],
                ["2025-02", 14, 7, 3, "50.0%", "42.9%"],
            ],
        )

    def test_conflicting_snapshots_rejected(self):
        raw = sample()
        raw.loc[0, "stage"] = "appointment"
        with self.assertRaisesRegex(ValueError, "同じ案件ID"):
            transform(raw)

    def test_data_contract(self):
        for column, value in [("stage", "unknown"), ("rep", "  "), ("opportunity_id", None),
                              ("appointment_date", "2025-02-29"), ("appointment_date", "20250102")]:
            with self.subTest(column=column, value=value), self.assertRaises(ValueError):
                raw = sample()
                raw.loc[1, column] = value
                transform(raw)
        with self.assertRaises(ValueError):
            transform(sample().drop(columns="stage"))
        with self.assertRaises(ValueError):
            transform(sample().iloc[:0])

    def test_zero_and_rounding(self):
        self.assertEqual(rates(0, 0, 0), ("対象なし", "対象なし"))
        self.assertEqual(rates(2, 0, 0), ("0.0%", "対象なし"))
        self.assertEqual(rates(16, 1, 0), ("6.3%", "0.0%"))

    def test_repeated_run_csv_sql_and_constraints(self):
        with TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw"
            processed = Path(tmp) / "processed"
            database = Path(tmp) / "db" / "app.sqlite"
            for _ in range(2):
                generate(raw)
                expected = run(raw, processed, database)
            exported = pd.read_csv(processed / "kpi_mart.csv")
            pd.testing.assert_frame_equal(expected, exported, check_dtype=False)
            broken = expected.copy()
            broken.loc[1, "num_negotiations"] = 100
            with self.assertRaises(sqlite3.IntegrityError):
                load_to_sqlite(broken, db_path=database, table_name="kpi_mart")
            with closing(sqlite3.connect(database)) as db:
                actual = pd.read_sql_query("SELECT * FROM kpi_mart ORDER BY month, rep", db)
                pd.testing.assert_frame_equal(actual, exported)
                sql = (ROOT / "sql" / "funnel.sql").read_text(encoding="utf-8")
                self.assertEqual(db.execute(sql).fetchall(), [
                    ("A", 12, 8, 3, 66.7, 37.5),
                    ("B", 12, 5, 3, 41.7, 60.0),
                    ("C", 8, 3, 1, 37.5, 33.3),
                ])
                db.execute("DELETE FROM kpi_mart WHERE month = '2025-01'")
                self.assertEqual(db.execute(sql).fetchall()[-1], ("C", 2, 0, 0, 0.0, None))

    def test_generation_protects_existing_input(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "activities.csv"
            path.write_text("custom", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                generate(path.parent)
            self.assertEqual(path.read_text(encoding="utf-8"), "custom")
