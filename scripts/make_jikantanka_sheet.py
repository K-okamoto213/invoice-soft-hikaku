#!/usr/bin/env python3
"""時間単価の無料簡易版(downloads/jikan-tanka-sheet*.xlsx・.ods)を作る(t_2e6a25ae)。ビルド(build.py)は使わない。手で一度だけ実行して生成物をコミットする。
使い方: python3 -I scripts/make_jikantanka_sheet.py   (openpyxl と LibreOffice(soffice)が要る)
定めの正本は ai-revenue の prototypes/project-time-rate/SPEC.md。その一部の列だけ(作業ログのシートを持たず、実績時間と修正時間を案件の行に直接入力する。最大 50 案件)。
数式は IF・OR・N・SUMIFS・COUNTIF・COUNTIFS・SUMPRODUCT だけ。マクロ・外部参照なし。税・源泉徴収・手数料・経費は扱わない。
"""
import pathlib
import subprocess
import sys
import tempfile

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "downloads"
FIRST, LAST = 2, 51  # 案件の行(50 件)
INPUT_FILL = PatternFill("solid", fgColor="FFF8DC")
HEAD_FILL = PatternFill("solid", fgColor="E8EEF7")
SAMPLE = [  # 架空(案件名・金額・時間はすべて説明用)
    ("A-001", "サンプル: ロゴ制作", 10, 30000, 12.5, 2),
    ("A-002", "サンプル: バナー 3 点", 6, 18000, 5, 0),
    ("A-003", "サンプル: LP のコーディング", 20, 80000, 31, 8),
    ("A-004", "サンプル: 記事 5 本", 15, 25000, None, None),
    ("A-005", "サンプル: 受注額未定の相談", 3, None, 2, 0),
]
SAMPLE_TARGET = 3000


def build(path, sample):
    wb = openpyxl.Workbook()
    st = wb.active
    st.title = "設定"
    st.append(["項目", "値", "メモ"])
    st.append(["目標時間単価(円/時)", SAMPLE_TARGET if sample else None, "空なら 0 円として判定します(未入力は「目標以上」になります)"])
    pj = wb.create_sheet("案件")
    pj.append(["案件ID", "案件メモ", "見積時間", "受注額(円)", "実績時間", "うち修正時間", "見積との差(時間)", "入力額÷実績時間(円/時)", "目標との差(円/時)", "判定"])
    for r in range(FIRST, LAST + 1):
        if sample and r - FIRST < len(SAMPLE):
            i, memo, est, amt, hrs, rev = SAMPLE[r - FIRST]
            pj.append([i, memo, est, amt, hrs, rev])
        else:
            pj.append([None] * 6)
        pj[f"G{r}"] = f'=IF(OR(A{r}="",C{r}="",N(E{r})<=0),"",E{r}-C{r})'
        pj[f"H{r}"] = f'=IF(OR(A{r}="",D{r}="",N(E{r})<=0),"",D{r}/E{r})'
        pj[f"I{r}"] = f'=IF(H{r}="","",H{r}-設定!$B$2)'
        pj[f"J{r}"] = f'=IF(A{r}="","",IF(D{r}="","受注額入力待ち",IF(N(E{r})<=0,"記録待ち",IF(H{r}>=設定!$B$2,"目標以上","目標未満"))))'
        for col in "ABCDEF":
            pj[f"{col}{r}"].fill = INPUT_FILL
        for col in "CEFGI":
            pj[f"{col}{r}"].number_format = "0.0#"
        for col in "DHI":
            pj[f"{col}{r}"].number_format = "#,##0.##"
    sm = wb.create_sheet("集計")
    rng = lambda c: f"案件!{c}{FIRST}:{c}{LAST}"
    sm.append(["項目", "値"])
    sm.append(["登録案件数", f'=SUMPRODUCT(--({rng("A")}<>""))'])
    sm.append(["実績時間のある案件数", f'=COUNTIFS({rng("A")},"<>",{rng("E")},">0")'])
    sm.append(["入力額の合計(円)", f'=SUMIFS({rng("D")},{rng("A")},"<>")'])
    sm.append(["実績時間の合計", f'=SUMIFS({rng("E")},{rng("A")},"<>")'])
    sm.append(["修正時間の合計", f'=SUMIFS({rng("F")},{rng("A")},"<>")'])
    sm.append(["目標未満の案件数", f'=COUNTIF({rng("J")},"目標未満")'])
    us = wb.create_sheet("使い方")
    for line in [
        "時間単価の簡易シート(無料版)。受注額÷実績時間と、見積時間との差・目標との差を出します。",
        "1. 「設定」に目標時間単価(円/時)を入れる。",
        "2. 「案件」の黄色い列(案件ID・案件メモ・見積時間・受注額・実績時間・うち修正時間)に入れる。案件 ID は重複させない。最大 50 案件。",
        "3. 白い列(見積との差・入力額÷実績時間・目標との差・判定)は数式です。上書きしない。",
        "見積との差 = 実績時間 − 見積時間(プラスは見積超過)。入力額÷実績時間 = 入力した受注額 ÷ 入力した実績時間。",
        "判定: 受注額入力待ち / 記録待ち(実績時間が 0 か空)/ 目標以上 / 目標未満。算術の表示で、価格や採算の良し悪しを保証しません。",
        "税・源泉徴収・消費税・手数料・必要経費・請求や入金・記録していない時間は反映しません。手取りや所得を示すものではありません。",
        "顧客名・連絡先・契約の内容は案件メモに書かないでください。数値以外(文字)を入れたセルは 0 とみなされます。",
        "有料版との違い: 有料版は作業ログのシートに日付・作業区分・時間を記録して案件ごとに自動集計します(最大 100 案件・400 行)。この簡易版は実績時間を直接入力します。",
        "マクロ・外部リンクは使っていません。Excel・Google スプレッドシートでの動作は未確認です(LibreOffice Calc で再計算して検算)。",
    ]:
        us.append([line])
    us.column_dimensions["A"].width = 130
    for ws in (st, pj, sm):
        for c in ws[1]:
            c.font = Font(bold=True)
            c.fill = HEAD_FILL
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGHIJ", (10, 30, 10, 12, 10, 12, 14, 18, 16, 16)):
        pj.column_dimensions[col].width = w
    st.column_dimensions["A"].width = 24
    st.column_dimensions["C"].width = 60
    st["B2"].fill = INPUT_FILL
    sm.column_dimensions["A"].width = 26
    pj.freeze_panes = "C2"
    wb.save(path)


def to_ods(xlsx, outdir):
    with tempfile.TemporaryDirectory(dir=None) as prof:
        r = subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{prof}", "--convert-to", "ods", "--outdir", str(outdir), str(xlsx)],
                           capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise SystemExit(r.stderr[-500:])


def main():
    OUT.mkdir(exist_ok=True)
    for name, sample in (("jikan-tanka-sheet", False), ("jikan-tanka-sheet-sample", True)):
        x = OUT / f"{name}.xlsx"
        build(x, sample)
        to_ods(x, OUT)
        print(x, OUT / f"{name}.ods")


if __name__ == "__main__":
    sys.exit(main())
