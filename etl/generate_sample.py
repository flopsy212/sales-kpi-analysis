"""Create a small, deterministic appointment cohort with one duplicate delivery."""
from pathlib import Path

import pandas as pd

from etl import RAW


# アポを取った月、担当者、アポ数、商談到達数、成約到達数
GROUPS = [
    ("2025-01", "A", 8, 5, 2),
    ("2025-01", "B", 4, 1, 1),
    ("2025-01", "C", 6, 3, 1),
    ("2025-02", "A", 4, 3, 1),
    ("2025-02", "B", 8, 4, 2),
    ("2025-02", "C", 2, 0, 0),
]


def sample() -> pd.DataFrame:
    rows = []
    for month, rep, appointments, negotiations, successes in GROUPS:
        stages = (
            ["won"] * successes
            + ["negotiation"] * (negotiations - successes)
            + ["appointment"] * (appointments - negotiations)
        )
        for day, stage in enumerate(stages, start=1):
            rows.append({
                "opportunity_id": f"demo-{len(rows) + 1:03d}",
                "appointment_date": f"{month}-{day:02d}",
                "rep": rep,
                "stage": stage,
            })
    rows.append(rows[0].copy())
    return pd.DataFrame(rows)


def generate(directory: Path) -> Path:
    path = directory / "activities.csv"
    directory.mkdir(parents=True, exist_ok=True)
    text = sample().to_csv(index=False, lineterminator="\n")
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise FileExistsError(f"既存の入力ファイルを保護するため中止しました: {path}")
    path.write_text(text, encoding="utf-8")
    return path


if __name__ == "__main__":
    print(generate(RAW).name)
