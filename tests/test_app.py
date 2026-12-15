from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from etl import ROOT
from etl.generate_sample import sample
from etl.transform import transform


class TestDashboard(unittest.TestCase):
    def test_month_rep_and_missing_denominator(self):
        with TemporaryDirectory() as tmp:
            mart = Path(tmp) / "kpi_mart.csv"
            app = AppTest.from_file(str(ROOT / "streamlit_app" / "app.py"), default_timeout=30)
            with patch("etl.MART", mart):
                app.run()
                self.assertIn("generate_sample", app.info[0].value)
                transform(sample()).to_csv(mart, index=False)
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual([x.value for x in app.metric], ["50.0%", "43.8%"])
                self.assertEqual(len(app.dataframe[0].value), 3)
                self.assertEqual(len(app.dataframe[1].value), 2)
                app.multiselect[0].set_value(["C"]).run()
                self.assertEqual([x.value for x in app.metric], ["37.5%", "33.3%"])
                app.multiselect[1].set_value(["2025-02"]).run()
                self.assertEqual([x.value for x in app.metric], ["0.0%", "対象なし"])
                app.multiselect[0].set_value([]).run()
                self.assertFalse(app.exception)
                self.assertTrue(app.info)
                self.assertFalse(app.metric)
