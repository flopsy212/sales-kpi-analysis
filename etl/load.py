from contextlib import closing
from pathlib import Path
import re
import sqlite3

import pandas as pd

from etl.transform import COUNTS


def load_to_sqlite(df: pd.DataFrame, *, db_path: Path, table_name: str) -> None:
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", table_name):
        raise ValueError("テーブル名には英数字と _ を使い、先頭は数字以外にしてください")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute(f"""
            CREATE TABLE IF NOT EXISTS "{table_name}" (
                month TEXT NOT NULL,
                rep TEXT NOT NULL,
                num_appointments INTEGER NOT NULL,
                num_negotiations INTEGER NOT NULL,
                num_successes INTEGER NOT NULL,
                PRIMARY KEY (month, rep),
                CHECK (num_appointments >= num_negotiations AND
                       num_negotiations >= num_successes AND num_successes >= 0)
            )
        """)
        db.execute(f'DELETE FROM "{table_name}"')
        db.executemany(
            f'INSERT INTO "{table_name}" (month, rep, num_appointments, num_negotiations, '
            'num_successes) VALUES (?, ?, ?, ?, ?)',
            df[["month", "rep", *COUNTS]].itertuples(index=False, name=None),
        )
