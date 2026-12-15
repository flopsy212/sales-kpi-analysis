from pathlib import Path

import pandas as pd


def extract_csv(csv_path: Path) -> pd.DataFrame:
    """文字列のIDを維持し、数値や欠損への暗黙の変換を避ける。"""
    return pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
