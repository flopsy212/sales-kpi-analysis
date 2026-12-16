# 営業活動の転換率を追うダッシュボード

「アポから商談へ進んだ割合」と「商談から成約へ進んだ割合」を、担当者と初回アポ月で比較します。
架空の案件データをPythonで生成し、重複を検査してCSVとSQLiteに集計します。
Streamlitで条件を切り替え、SQLで画面と同じ数字になるかを照合できます。

[実行手順](#ローカルで再現する) · [入力例の生成](etl/generate_sample.py) · [集計SQL](sql/funnel.sql) · [テスト](tests/test_etl.py)

<picture>
  <source media="(max-width: 640px)" srcset="docs/funnel-mobile.png">
  <img src="docs/funnel.png" alt="担当Aはアポ12件から商談8件、成約3件。担当Bは12件から5件、3件。担当Cは8件から3件、1件。">
</picture>

**サンプル全体では、32件のアポから16件が商談に進み、7件が成約しました。**
商談への転換率は50.0%、商談から成約への転換率は43.8%です。

<details>
<summary>担当者別の件数と転換率を表で確認する</summary>

| 担当者 | アポ | 商談 | 成約 | アポ → 商談 | 商談 → 成約 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 12 | 8 | 3 | 66.7% | 37.5% |
| B | 12 | 5 | 3 | 41.7% | 60.0% |
| C | 8 | 3 | 1 | 37.5% | 33.3% |

</details>

AとBはアポ数も成約数も同じですが、途中の商談数は8件と5件です。
成約件数だけでは見えない違いを、段階別に確認する例です。データは説明用に設計したもので、担当者の能力や転換率の差が生じた原因は判断できません。

## ローカルで再現する

検証環境は Windows、Python 3.13。リポジトリのルートで実行してください。

```sh
python -m venv .venv
```

Windowsのコマンドプロンプトでは `.venv\Scripts\activate.bat`、
PowerShellでは `.\.venv\Scripts\Activate.ps1`、
macOS / Linuxでは `source .venv/bin/activate` で仮想環境を有効にします。
有効化できない場合は、下の `python` を `.\.venv\Scripts\python.exe` に置き換えてください。

```sh
python -m pip install -r requirements.txt
python -m etl.generate_sample
python -m etl.run_etl
python -m unittest discover -s tests -v
python -m streamlit run streamlit_app/app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
```

ETLの出力

```text
入力 33行 / 重複 1行 / 集計 6行
アポ 32件 → 商談 16件 → 成約 7件
```

起動時に表示されたURLを開き、担当者を **C**、初回アポ月を **2025-02** に絞ってみてください。
アポ2件、商談0件、成約0件になり、1段階目の率は **0.0%**、2段階目は **対象なし** です。

## 集計の単位と判断基準

- [生成処理](etl/generate_sample.py) が毎回同じ内容の `data/raw/activities.csv` を作ります。異なる内容の既存ファイルがある場合は停止します。
- 1行は、案件ID `opportunity_id` ごとの初回アポ日 `appointment_date`、担当者 `rep`、集計時点までの到達段階 `stage` を表します。活動履歴の行数を数えると、同じ案件で複数回商談したときに分母が増えるため、案件ごとに数えます。
- [読み込み](etl/extract.py) と [変換](etl/transform.py) で4列を検査します。全項目が同じ再送分だけを除きます。同じIDで内容が異なる場合は最新の状態を判断できないため、処理を止めます。欠損、不正な日付、未知の段階もエラーにします。

| 到達段階 | アポに算入 | 商談に算入 | 成約に算入 |
| --- | :---: | :---: | :---: |
| appointment | ○ | — | — |
| negotiation | ○ | ○ | — |
| won | ○ | ○ | ○ |

**集計期間は初回アポ月です。** 1月のアポが2月に成約した場合も、1月分の成約に含めます。
案件金額や決着済み案件の勝率を扱うCRM分析とは集計目的が異なります。
ここでは未決着の商談も分母に入るので、進行中の案件がある月の転換率は今後変わり得ます。

- アポ → 商談 ＝ 商談数 ÷ アポ数
- 商談 → 成約 ＝ 成約数 ÷ 商談数

複数月を選んだ場合は、件数を合計してから割ります。
例えばBの商談から成約への転換率は、1月が1/1、2月が2/4です。2か月合計では3/5の60.0%になります。
分母が0なら画面は「対象なし」、SQLは `NULL` を返します。

## 出力と照合

[ETL](etl/run_etl.py) が初回アポ月と担当者の組ごとに1行を作り、次の2か所に保存します。

- `data/processed/kpi_mart.csv` を [Streamlit画面](streamlit_app/app.py) が読みます。
- `db/app.sqlite` の `kpi_mart` 表で、月と担当者の組を主キーにし、アポ数 ≧ 商談数 ≧ 成約数 ≧ 0 を制約にしています。[保存処理](etl/load.py) は毎回1トランザクションで全件を入れ替えます。DBとCSVを同時に確定する仕組みはありません。

[担当者別SQL](sql/funnel.sql) をPythonから実行して、冒頭の表と比較できます。

```sh
python -c "import sqlite3, pathlib; db=sqlite3.connect('db/app.sqlite'); print(db.execute(pathlib.Path('sql/funnel.sql').read_text(encoding='utf-8')).fetchall()); db.close()"
```

入力先や保存先を指定する場合の例です。画面と同梱SQLは下記の既定値を前提とするため、専用のサンプル表を使ってください。

```sh
python -m etl.run_etl --input data/raw --output data/processed --db db/app.sqlite --table kpi_mart
```

[自動テスト](tests) では、重複と矛盾の区別、分母ゼロ、担当者別・月別の実数、再実行、
不正な更新のロールバック、CSVとSQLの照合、画面の絞り込みと未選択を確認します。

---

[作品一覧](https://github.com/flopsy212)　·　関連作品　[決着した商談に絞って受注率を算出するCRM](https://github.com/flopsy212/crm-kpi-dashboard)
