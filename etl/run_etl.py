import argparse
from pathlib import Path

from etl import DB, MART, RAW
from etl.extract import extract_csv
from etl.load import load_to_sqlite
from etl.transform import transform, COUNTS


def run(input_dir: Path, output_dir: Path, db_path: Path, table: str = "kpi_mart"):
    raw = extract_csv(input_dir / "activities.csv")
    mart = transform(raw)
    output_dir.mkdir(parents=True, exist_ok=True)
    load_to_sqlite(mart, db_path=db_path, table_name=table)
    mart.to_csv(output_dir / MART.name, index=False)
    appointments, negotiations, successes = mart[COUNTS].sum()
    print(f"入力 {len(raw)}行 / 重複 {len(raw) - appointments}行 / 集計 {len(mart)}行")
    print(f"アポ {appointments}件 → 商談 {negotiations}件 → 成約 {successes}件")
    return mart


def main() -> None:
    parser = argparse.ArgumentParser(description="営業活動の月別・担当者別集計")
    parser.add_argument("--input", type=Path, default=RAW)
    parser.add_argument("--output", type=Path, default=MART.parent)
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--table", default="kpi_mart")
    args = parser.parse_args()
    run(args.input, args.output, args.db, args.table)


if __name__ == "__main__":
    main()
