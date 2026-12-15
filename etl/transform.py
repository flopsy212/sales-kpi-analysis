"""案件ごとの到達段階を、初回アポ月・担当者ごとの累積件数へ変換する。"""
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd


FIELDS = ["opportunity_id", "appointment_date", "rep", "stage"]
STAGES = {"appointment", "negotiation", "won"}
COUNTS = ["num_appointments", "num_negotiations", "num_successes"]


def transform(raw: pd.DataFrame) -> pd.DataFrame:
    if sorted(raw.columns) != sorted(FIELDS):
        raise ValueError(f"入力は次の4列にしてください: {FIELDS}")
    if raw.empty:
        raise ValueError("入力が空です")
    df = raw[FIELDS].apply(lambda col: col.astype("string").str.strip())
    if df.isna().any().any() or df.eq("").any().any():
        raise ValueError("必須項目が空です")
    if not df["stage"].isin(STAGES).all():
        raise ValueError("未知の進捗段階です")
    if not df["appointment_date"].str.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}").all():
        raise ValueError("アポ日はYYYY-MM-DDで指定してください")
    dates = pd.to_datetime(df["appointment_date"], format="%Y-%m-%d", errors="raise")
    if dates.isna().any():
        raise ValueError("アポ日が不正です")

    # 同一案件の再送分だけ取り除く。更新時刻のない相違は推測せず停止する。
    df = df.drop_duplicates()
    if df["opportunity_id"].duplicated().any():
        raise ValueError("同じ案件IDに異なる内容が含まれています")

    df["month"] = df["appointment_date"].str[:7]
    df["num_appointments"] = 1
    df["num_negotiations"] = df["stage"].isin(["negotiation", "won"]).astype(int)
    df["num_successes"] = df["stage"].eq("won").astype(int)
    return df.groupby(["month", "rep"], as_index=False)[COUNTS].sum()


def _percent(count: int, total: int) -> str:
    if total == 0:
        return "対象なし"
    pct = Decimal(int(count)) * 100 / Decimal(int(total))
    return f"{pct.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def rates(appointments: int, negotiations: int, successes: int) -> tuple[str, str]:
    """分母ゼロは実績ゼロと区別する。絞り込み後に件数を合算してから渡す。"""
    return _percent(negotiations, appointments), _percent(successes, negotiations)


def summarize(mart: pd.DataFrame, key: str) -> pd.DataFrame:
    totals = mart.groupby(key, as_index=False)[COUNTS].sum()
    ratios = [rates(*row) for row in totals[COUNTS].itertuples(index=False, name=None)]
    totals["アポ → 商談"] = [r[0] for r in ratios]
    totals["商談 → 成約"] = [r[1] for r in ratios]
    return totals.rename(columns={
        "month": "アポ月", "rep": "担当者", "num_appointments": "アポ数",
        "num_negotiations": "商談数", "num_successes": "成約数",
    })
