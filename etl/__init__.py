"""Default paths shared by the generator, ETL and dashboard."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MART = ROOT / "data" / "processed" / "kpi_mart.csv"
DB = ROOT / "db" / "app.sqlite"
