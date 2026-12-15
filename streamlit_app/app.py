"""初回アポを取った月と担当者で絞り込む。"""
import pandas as pd
import streamlit as st

from etl import MART
from etl.transform import COUNTS, rates, summarize


st.set_page_config(page_title="営業活動の転換率", layout="wide")
st.title("アポから成約までの転換率")
st.caption("架空の営業活動 ｜ 初回アポを取った月で集計。成約した案件も商談数とアポ数に含みます。")

if not MART.is_file():
    st.info("python -m etl.generate_sample と python -m etl.run_etl を順に実行してください。")
    st.stop()

mart = pd.read_csv(MART, dtype={"rep": str}, keep_default_na=False)
reps = sorted(mart.rep.unique())
months = sorted(mart.month.unique())
selected = st.sidebar.multiselect("担当者", reps, default=reps)
period = st.sidebar.multiselect("初回アポ月", months, default=months)
filtered = mart[mart.rep.isin(selected) & mart.month.isin(period)]
if filtered.empty:
    st.info("該当する案件がありません。担当者と月を選択してください。")
    st.stop()

appointments, negotiations, successes = filtered[COUNTS].sum()
first, second = rates(appointments, negotiations, successes)
st.subheader(f"アポ {appointments:,}件 → 商談 {negotiations:,}件 → 成約 {successes:,}件")
left, right = st.columns(2)
left.metric("アポ → 商談", first)
right.metric("商談 → 成約", second)
st.caption("分母が0の場合は「対象なし」と表示します。")
counts = pd.DataFrame({"段階": ["アポ", "商談", "成約"], "件数": [appointments, negotiations, successes]})
st.bar_chart(counts, x="段階", y="件数", sort=False, horizontal=True, height=190)

for label, key in [("担当者別", "rep"), ("初回アポ月別", "month")]:
    st.subheader(label)
    st.dataframe(summarize(filtered, key), hide_index=True)
