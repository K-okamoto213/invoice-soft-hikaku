#!/usr/bin/env python3
"""data.json → site/(index.html、status.json、sitemap.xml、robots.txt、privacy.html)。依存なし。

- 全行に出典URL・確認日・確認区分が無ければビルド失敗(薄い比較・根拠のない記載の防止)。
- 確認日が STALE_DAYS を超えた行は status.json の stale に載せる → 毎日の点検(check.py)が失敗し issue で通知。
- 広告のリンク(affiliate_url)がある行が 1 つでもあれば、冒頭に【PR】表記を自動で出し、リンクに rel="sponsored" を付ける(景品表示法のステマ規制)。
- GOATCOUNTER_CODE があるときだけ Cookie なしの計測タグを入れる。外部リンクのクリックは GoatCounter のイベントとして数える。
"""
import datetime, html, json, os, pathlib, shutil, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import guides  # 国税庁など一次資料だけの解説ページ(t_83681024)
import invoice_tool, invoiceno_tool, denchoho_tool, csvdup_tool, jikantanka_tool  # invoice-no-check.html の入力式判定と Pro 区画(t_2327ba8b)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = os.environ.get("SITE_URL", "https://k-okamoto213.github.io/invoice-soft-hikaku/")
GC = os.environ.get("GOATCOUNTER_CODE", "").strip()
INDEXNOW_KEY = "c3be910d8b7e2ed4252cca908f8e5f50"  # 公開が前提の鍵(秘密ではない。IndexNow の仕様で site/ に置く)
_V = ROOT / "google-site-verification.txt"  # Search Console の「HTML タグ」の content の値(公開される値で秘密ではない)。無ければ何も入れない
GSV = _V.read_text(encoding="utf-8").strip() if _V.exists() else ""
STALE_DAYS = 30
JST = datetime.timezone(datetime.timedelta(hours=9))
e = html.escape
today = datetime.datetime.now(JST).date()
data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
errs, stale = [], []
for r in data["rows"]:
    for k in ("name", "free", "price", "limit", "source_url", "checked", "basis"):
        if not r.get(k):
            errs.append(f"{r.get('name')}: {k} が空")
    if r.get("checked") and (today - datetime.date.fromisoformat(r["checked"])).days > STALE_DAYS:
        stale.append(f"{r['name']}: 確認から {(today - datetime.date.fromisoformat(r['checked'])).days} 日")
if errs:
    raise SystemExit("BUILD FAIL:\n" + "\n".join(errs))
has_ad = any(r.get("affiliate_url") for r in data["rows"])
tag = (f'<script data-goatcounter="https://{e(GC)}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>' if GC else "")


def link(r):
    if r.get("affiliate_url"):
        return f'<a href="{e(r["affiliate_url"])}" rel="sponsored noopener" data-goatcounter-click="out-{e(r["name"])}">公式サイト(広告)</a>'
    return f'<a href="{e(r["source_url"])}" rel="nofollow noopener" data-goatcounter-click="out-{e(r["name"])}">公式の料金ページ</a>'


rows = "\n".join(
    f"<tr><th>{e(r['name'])}</th><td>{e(r['free'])}</td><td>{e(r['price'])}</td><td>{e(r['limit'])}</td>"
    f"<td>{link(r)}<br><span class=m>{e(r['checked'])} 確認・{e(r['basis'])}</span></td></tr>" for r in data["rows"])
pr = ('<p class="pr">【PR】このページには広告(アフィリエイトのリンク)を含みます。リンクから申し込みがあると、運営者が紹介料を受け取ることがあります。比較の内容と順位は紹介料の有無で変えていません。</p>'
      if has_ad else "")


LT = json.loads((ROOT / "longtail.json").read_text(encoding="utf-8"))
LT_PAGES = [  # (path, 短い名前, 題材)。題材は検索の需要が見込める長い尾(需要は推測)
    ("free-plan.html", "無料プランで比べる", "請求書ソフトの無料プラン比較"),
    ("freelance.html", "フリーランス向け", "フリーランス・個人事業主向け請求書ソフトの選び方"),
    ("by-volume.html", "件数別の年額", "請求書の発行数別の年額の早見表"),
    ("invoice-system.html", "インボイス・電帳法", "インボイス制度・電子帳簿保存法の対応の比較"),
    ("csv-dup-check.html", "重複請求チェック表(無料)", "請求書 CSV の重複請求チェック表(Excel・ods)の無料配布"),
    ("invoice-no-check.html", "登録番号チェック表(無料)", "インボイス登録番号の形式・検査数字チェック表(Excel・ods)の無料配布"),
    ("denchoho-filename.html", "電帳法のファイル名チェック表(無料)", "電子帳簿保存法の電子取引データのファイル名(日付・取引先・金額)を整えるチェック・リネーム表(Excel・ods)の無料配布"),
    ("invoice-contents.html", "適格請求書の記載事項(6項目)", "適格請求書(インボイス)の記載事項 6 項目のチェックリスト(国税庁の記載)"),
    ("tokurei.html", "2割特例・3割特例", "インボイスの 2 割特例の期間と、令和9・10年分の個人事業者向け 3 割特例(国税庁の記載)"),
    ("retention.html", "請求書・領収書の保存期間", "請求書・領収書の保存期間(個人事業主・法人・インボイス、国税庁の記載)"),
    (jikantanka_tool.PATH, "時間単価の計算(無料)", "受注額と作業時間から時間単価・見積との差を出す入力欄と無料の簡易シート(Excel・ods)"),
]
for v in LT["vendors"]:
    for k in ("name", "source_url", "checked", "basis", "free", "paid", "invoice", "invoice_url"):
        if not v.get(k):
            errs.append(f"{v.get('name')}: {k} が空")
    if (today - datetime.date.fromisoformat(v["checked"])).days > STALE_DAYS:
        stale.append(f"{v['name']}: 確認から {(today - datetime.date.fromisoformat(v['checked'])).days} 日")
if errs:
    raise SystemExit("BUILD FAIL:\n" + "\n".join(errs))


EX = {x["id"]: x for x in LT.get("extra", [])}
for x in EX.values():
    for k in ("name", "plan", "source_url", "checked", "basis"):
        if not x.get(k):
            errs.append(f"{x.get('name')}: {k} が空")
    if (today - datetime.date.fromisoformat(x["checked"])).days > STALE_DAYS:
        stale.append(f"{x['name']}: 確認から {(today - datetime.date.fromisoformat(x['checked'])).days} 日")
if errs:
    raise SystemExit("BUILD FAIL:\n" + "\n".join(errs))
EX_METHOD = ("追記した補足表(確定申告ソフト・買い切りの PC ソフト)の金額は、AI の補助で各社の公式ページの本文を取得して抜き出し、"
             "公式ページの表示と照合しました。人が画面で見て確かめた作業ではなく、取得したページ本文との照合です。")


def extra_table(h2, lead, ids, vendor_ids=()):
    """補足の料金表。行ごとに出典 URL と確認日を付ける。広告・順位づけ・価格の構造化データはなし。"""
    rows = ""
    for i in vendor_ids:
        v = next(v for v in V if v["id"] == i)
        rows += f"<tr><th>{e(v['name'])}</th><td>{e(v['paid'])}</td><td>{e(v['free'])}</td><td>{src(v)}</td></tr>"
    for i in ids:
        x = EX[i]
        rows += (f"<tr><th>{e(x['name'])}</th><td>{e(x['plan'])}</td><td>{e(x['note'])}</td>"
                 f"<td>{src(x)}</td></tr>")
    return (f"<h2>{e(h2)}</h2><p class=m>補足の料金表</p><p>{e(lead)}</p><div style=\"overflow-x:auto\"><table><tr><th>サービス</th><th>公式の料金(税抜)</th><th>補足</th>{THEAD_SRC}</tr>{rows}</table></div>")


def ref_block(h2, lead, ids, vendor_ids):
    return extra_table(h2, lead, ids, vendor_ids) + f"<p class=m>{e(EX_METHOD)}</p>"


def navlinks(cur=""):
    items = [("", "3 社の料金比較(トップ)")] + [(p, n) for p, n, _ in LT_PAGES]
    return "<nav><p class=m>関連: " + " / ".join(f'<a href="{BASE}{p}">{e(n)}</a>' for p, n in items if p != cur) + "</nav>"


def page(title, body, path, ld=None, desc=None):
    desc = desc or data['lead'][:120]
    ldj = (f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else "")
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{BASE}{path}">
<meta property="og:type" content="article"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:locale" content="ja_JP"><meta name="twitter:card" content="summary">{ldj}{f'<meta name="google-site-verification" content="{e(GSV)}">' if GSV else ""}
<style>body{{font:16px/1.75 system-ui,sans-serif;max-width:900px;margin:0 auto;padding:1em;color:#222}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.45em;vertical-align:top;font-size:14px;text-align:left}}
.pr{{background:#fff3cd;padding:.6em;border:1px solid #e0c870}}.m{{color:#666;font-size:.85em}}
footer{{margin-top:3em;font-size:.85em;color:#555;border-top:1px solid #ddd;padding-top:1em}}</style>{tag}</head><body>
{body}{navlinks(path)}<footer>最終確認 {e(data['updated'])}。料金は各社の公式ページを出典とし、変更されることがあります。申し込みの前に公式の最新の表示を確認してください。
<a href="{BASE}privacy.html">プライバシー・運営について</a> / <a href="https://k-okamoto213.github.io/">公開サイト一覧</a> / <a href="https://k-okamoto213.github.io/jp-tender-weekly/">入札の週報(同じ運営)</a></footer></body></html>"""


body = f"""<h1>{e(data['title'])}</h1>{pr}<p>{e(data['lead'])}</p>
<h2>比較表(税抜・{e(data['updated'])} 時点)</h2><div style="overflow-x:auto"><table>
<tr><th>サービス</th><th>無料プラン</th><th>有料プラン</th><th>主な上限・違い</th><th>出典</th></tr>{rows}</table></div>
<h2>選び方</h2>{''.join(f'<p>{e(p)}</p>' for p in data['guide'])}
<h2>この比較の作り方・限界</h2><p>{e(data['method'])}</p>"""
SITE.mkdir(exist_ok=True)
# 構造化データ: 記事(日付)と、比べた製品の一覧(名前と公式の料金ページだけ。料金は入れない=古い値を検索結果に出さない)
ld = {"@context": "https://schema.org", "@type": "Article", "headline": data["title"], "inLanguage": "ja",
      "datePublished": "2026-12-20", "dateModified": data["updated"], "description": data["lead"][:120],
      "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}, "mainEntityOfPage": BASE,
      "about": {"@type": "ItemList", "itemListElement": [
          {"@type": "ListItem", "position": n, "name": r["name"], "url": r["source_url"]} for n, r in enumerate(data["rows"], 1)]}}
(SITE / "index.html").write_text(page(data["title"], body, "", ld=ld), encoding="utf-8")
privacy = """<h1>プライバシー・運営について</h1><p>このサイトは Cookie を使わず、個人を特定する情報を集めません。訪問数とリンクのクリック数を数える場合は GoatCounter(IP アドレスを保存しない集計)だけを使います。</p>
<p>ページは公開情報をもとに自動の検査(出典・確認日の必須化と 30 日の鮮度の点検)を通して生成しています。広告を掲載するときは、ページの冒頭に広告であることを表示します。</p>
<p>誤りの指摘は <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へお願いします。</p>"""
(SITE / "privacy.html").write_text(page("プライバシー・運営について", privacy, "privacy.html"), encoding="utf-8")
# ---- 長い尾の比較ページ(longtail.json の公式の料金だけが出典。件数別の年額は定価の掛け算・足し算で、広告・順位づけはしない) ----
V = LT["vendors"]
VOLS = ["5", "10", "15", "50", "100"]
THEAD_SRC = "<th>出典・確認</th>"


def src(v, url=None):
    return f'<a href="{e(url or v["source_url"])}" rel="nofollow noopener">公式ページ</a><br><span class=m>{e(v["checked"])} 確認・{e(v["basis"])}</span>'


def yen(n):
    return f"{n:,} 円"


def lt_page(path, h1, desc, lead, table_html, extra_html=""):
    title = f"{h1} | 請求書ソフト比較"
    url = BASE + path
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1, "inLanguage": "ja", "datePublished": "2026-12-20", "dateModified": data["updated"],
         "description": desc, "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}, "mainEntityOfPage": url},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": h1, "item": url}]},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": n, "name": v["name"], "url": v["source_url"]} for n, v in enumerate(V, 1)]}]}
    body = (f"<h1>{e(h1)}</h1>{pr}<p>{e(lead)}</p><div style=\"overflow-x:auto\">{table_html}</div>{extra_html}"
            f"<h2>この表の作り方・限界</h2><p>{e(LT['checked'])} に各社の公式ページ(料金ページ・製品ページ・ヘルプ)で確認した記載だけを使っています。"
            f"金額はすべて税抜で、公式の定価です(キャンペーン・割引は別記)。「年額」は公式の月額・年額から掛け算した計算で、各社が示した数字ではありません。"
            f"実際に使った感想・画面の検証は含みません(未実施)。公式の表示が変わることがあるので、申し込みの前に出典の公式ページを確認してください。"
            f"{EX_METHOD if '補足の料金' in extra_html else ''}"
            f"<a href=\"{BASE}\">3 社の料金の比較(トップ)</a>も参照してください。</p>")
    (SITE / path).write_text(page(title, body, path, ld=ld, desc=desc), encoding="utf-8")


rows_free = "".join(f"<tr><th>{e(v['name'])}</th><td>{e(v['free'])}</td><td>{e(v['paid'])}</td><td>{src(v)}</td></tr>" for v in V)
lt_page("free-plan.html", "請求書ソフトの無料プラン比較(Misoca・freee・Square・MF・ジョブカン)",
        "請求書ソフト 5 社の無料プランの範囲と、有料に進むときの料金を公式ページだけで比較。Misoca は月 10 通、freee は個別発行が無制限、Square は決済手数料のみ。",
        "無料プランが恒久であるのは Misoca・freee請求書・Square 請求書の 3 社で、マネーフォワードは 1 か月のトライアル、ジョブカンは 30 日のお試しです。無料の「範囲」(件数・機能・費用の出どころ)がそれぞれ違うので、並べて比べます。",
        f"<table><tr><th>サービス</th><th>無料の範囲</th><th>有料プラン</th>{THEAD_SRC}</tr>{rows_free}</table>")

cheap = sorted(V, key=lambda v: v["annual_by_volume"]["10"]["yen"])
rows_fl = "".join(
    f"<tr><th>{e(v['name'])}</th><td>{yen(v['annual_by_volume']['10']['yen'])}</td><td>{e(v['annual_by_volume']['10']['note'])}</td><td>{e(v['note'])}</td><td>{src(v)}</td></tr>" for v in cheap)
lt_page("freelance.html", "フリーランス・個人事業主の請求書ソフト: 月 10 通以内なら年額いくらか",
        "フリーランス・個人事業主が月 10 通以内の請求書を出すときの年額(税抜)を、公式の定価から計算して安い順に並べた表。無料から使える 3 社と、有料の 2 社。",
        "月に出す請求書が 10 通以内のとき、各社でいちばん安い入口のプランの年額を、安い順に並べました。0 円の 3 社は『何が無料の対象か』(件数・機能・決済手数料)を右の欄で確認してください。",
        f"<table><tr><th>サービス</th><th>年額(月 10 通)</th><th>どのプランか</th><th>補足</th>{THEAD_SRC}</tr>{rows_fl}</table>",
        "<h2>確認するときの 3 点</h2><p>① 月の発行数が 10 通を超えそうか(Misoca は 10 通まで無料、超えるとプラン15 年 8,800 円)。② 一括発行・郵送代行が要るか(freee は無料プランでは使えず、スタンダード年払い 23,760 円から)。③ 取引先の登録数(マネーフォワードのパーソナルミニは 15 件まで)。</p>"
        + extra_table("請求書だけ 0 円で済ませる場合と、確定申告ソフトまで 1 社で揃える場合",
                      "請求書は上の表のとおり Misoca・freee請求書・Square 請求書の無料プランで 0 円にできます。確定申告のソフトも同じ会社で揃えたいときの公式の料金を並べます(請求書機能の有無・範囲は各社で違うため、ここでは比べていません)。",
                      ["yayoi_shiro", "yayoi_ao_ol", "mf_kakutei"]))

head = "<tr><th>サービス</th>" + "".join(f"<th>月 {n} 通</th>" for n in VOLS) + f"{THEAD_SRC}</tr>"
rows_vol = "".join(
    f"<tr><th>{e(v['name'])}</th>" + "".join(f"<td>{yen(v['annual_by_volume'][n]['yen'])}<br><span class=m>{e(v['annual_by_volume'][n]['note'])}</span></td>" for n in VOLS)
    + f"<td>{src(v)}</td></tr>" for v in V)
lt_page("by-volume.html", "請求書の発行数別 年額の早見表(月 5・10・15・50・100 通、税抜)",
        "請求書を月 5・10・15・50・100 通出すときの年額(税抜)を、Misoca・freee・マネーフォワード・Square・ジョブカンの公式の定価から計算した早見表。",
        "月の請求書の発行数ごとに、各社の公式の定価で年間いくらかかるかを 1 枚にまとめました。件数の上限が料金ページに無いサービス(マネーフォワード、ジョブカン)は、上限なしとは断定せず、表の補足に従ってください。",
        f"<table>{head}{rows_vol}</table>",
        "<h2>読み方</h2><p>Misoca は月の作成数でプランが分かれ、上限を超える請求書は 1 通 70 円(税抜)の別料金です。freee の無料プランは個別発行・送付なら枚数の上限がなく、一括発行・郵送代行を使うときに有料になります。Square は請求書の送信が無制限で、カード等で支払いを受けたときだけ決済手数料(3.25%)がかかります。</p>"
        + extra_table("年額のサブスクではなく買い切りの PC ソフトで出す場合",
                      "月々の発行数に関係なく、買い切りの販売管理ソフトを使う場合の公式の価格です(購入時の価格で、年額ではありません。弥生はサポートのプランごとの価格が公式にあり、ここでは最も安いセルフプラン付きの価格を主に示しています)。",
                      ["yayoi_hanbai27", "sori_hanbai"]))

rows_inv = "".join(f"<tr><th>{e(v['name'])}</th><td>{e(v['invoice'])}</td><td>{src(v, v['invoice_url'])}</td></tr>" for v in V)
lt_page("invoice-system.html", "インボイス制度・電子帳簿保存法に対応した請求書ソフトの比較(公式の記載)",
        "請求書ソフト 5 社がインボイス制度(適格請求書)と電子帳簿保存法への対応を公式ページでどう説明しているかを並べた表。確認できなかった点は未確認と明記。",
        "対応の可否を各社の公式ページの記載で並べます。「対応」の説明の細かさは各社で違い、要件の充足を第三者が検証した結果ではありません。税務の判断は税理士や国税庁の案内で確認してください。",
        f"<table><tr><th>サービス</th><th>公式の記載</th>{THEAD_SRC}</tr>{rows_inv}</table>",
        f"<h2>ソフトを選ぶ前後に使える無料の表</h2><p>取引先の登録番号の書き方は<a href=\"{BASE}invoice-no-check.html\">登録番号の形式・検査数字チェック表</a>、"
        f"電子取引のデータのファイル名(取引日・取引先・金額)を統一するには<a href=\"{BASE}denchoho-filename.html\">電帳法のファイル名チェック・リネーム表</a>、"
        f"請求書の CSV の二重請求の確認は<a href=\"{BASE}csv-dup-check.html\">重複請求チェック表</a>が使えます(いずれも Excel・ods、無料)。</p>"
        + extra_table("買い切りのデスクトップ会計・青色申告ソフトの公式の料金(参考)",
                      "インボイス・電帳法への対応の記載は、ここでは確認していません(料金だけの参考表です)。対応の可否は各社の公式ページで確認してください。",
                      ["yayoi_ao27", "yayoi_kaikei27", "sori_aoiro", "sori_kaikei"]))

_REF_LEAD = "表を使ったあとに請求書ソフトを選ぶときの参考として、公式の料金だけを並べます(機能の対応の可否は、このページでは確認していません。順位づけもしていません)。"
REF_T = ref_block("請求書ソフトの公式の料金(参考)", _REF_LEAD, [], ["misoca", "square", "freee"])
REF_I = ref_block("請求書・確定申告ソフトの公式の料金(参考)", _REF_LEAD, ["yayoi_ao_ol", "mf_kakutei"], ["misoca", "freee"])
REF_N = ref_block("請求書・確定申告ソフトの公式の料金(参考)", _REF_LEAD, ["yayoi_shiro", "yayoi_ao_ol", "mf_kakutei"], ["misoca", "freee"])
# ---- 無料の道具: 請求書 CSV の重複請求チェック表(downloads/ の xlsx・ods。検算の結果は ai-revenue の prototypes/csv-dup-check) ----
DL = ROOT / "downloads"
(SITE / "downloads").mkdir(exist_ok=True)
for f in sorted(list(DL.glob("seikyusho-chofuku-check*")) + list(DL.glob("toroku-bango-check*")) + list(DL.glob("denchoho-filename-check*"))):
    shutil.copy(f, SITE / "downloads" / f.name)
TP = "csv-dup-check.html"
T_URL = BASE + TP
T_FILES = {k: f"{BASE}downloads/seikyusho-chofuku-check{k}" for k in (".xlsx", ".ods", "-sample.xlsx", "-sample.ods")}
T_TITLE = "請求書 CSV の重複請求チェック表(Excel・LibreOffice、無料)"
T_DESC = "請求書の CSV を貼るだけで、取引先・請求番号・請求日・金額が近い行に印がつく無料の Excel・ods の表。数式のみでマクロなし、500 行まで。使い方と限界つき。"
T_STEPS = [
    ("CSV を開く", "会計ソフト・請求書ソフトから出力した CSV を Excel か LibreOffice で開き、取引先・請求番号・請求日・金額の 4 列を用意します。"),
    ("4 列を貼り付ける", "チェック表の「請求書」シートの A〜D 列(2 行目から最大 500 行)に、値として貼り付けます。サンプルの行は消してかまいません。"),
    ("請求日を日付にする", "請求日が 2026/11/5 のような日付の表示になっているか確認します。文字のままだと「日付が日付になっていない」と出ます。"),
    ("許容を決める", "「設定」シートで、日付が近いとみなす日数(初期値は前後 3 日)と金額が近いとみなす差(初期値は 100 円)を決めます。"),
    ("判定の出た行を原本で確かめる", "J 列に判定が出た行が赤くなります。請求書の原本・取引の記録と見比べて、本当に二重かを確認します。"),
]
T_HEAD = "<tr><th>判定</th><th>印がつく条件(同じ取引先の中で)</th></tr>"
T_ROWS = [("1 請求番号が重複", "請求番号が同じ行が他にある"), ("2 同額・同日", "金額も請求日も同じ行が他にある(番号は違ってよい)"),
          ("3 同額・近い日", "金額が同じで、請求日が設定の日数以内にずれた行が他にある"),
          ("4 近い額・近い日", "請求日が設定の日数以内で、金額の差が設定の円以内(同額を除く)の行が他にある"),
          ("5 取引先名の表記ゆれ?", "請求番号と金額が同じで、取引先名だけ違う行が他にある(「(株)」の有無など)")]
t_table = f"<table>{T_HEAD}" + "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in T_ROWS) + "</table>"
t_body = f"""<h1>{e(T_TITLE)}</h1><p>{e(T_DESC)}</p>
{csvdup_tool.tool_html()}{csvdup_tool.script()}{invoice_tool.pro_block()}
<h2>ダウンロード(無料・登録不要)</h2>
<ul><li>空の表: <a href="{T_FILES['.xlsx']}">seikyusho-chofuku-check.xlsx</a>(Excel) / <a href="{T_FILES['.ods']}">seikyusho-chofuku-check.ods</a>(LibreOffice)</li>
<li>架空のサンプル入り: <a href="{T_FILES['-sample.xlsx']}">xlsx</a> / <a href="{T_FILES['-sample.ods']}">ods</a>(取引先・金額はすべて架空です)</li></ul>
<p>数式だけで作り、マクロは使っていません。Google スプレッドシートには「ファイル → インポート」で取り込めるはずですが、こちらでは試していません(未確認)。</p>
<h2>使い方</h2><ol>{''.join(f'<li><b>{e(a)}</b>: {e(b)}</li>' for a, b in T_STEPS)}</ol>
<h2>何に印がつくか</h2>{t_table}
<p>「集計」シートに、判定ごとの行数と金額の合計が出ます。複数の条件に当たる行は、番号が小さい判定が優先して表示されます(E〜I 列には条件ごとの該当する行数が出ます)。</p>
<h2>限界(先に読んでください)</h2><ul>
<li>疑いを示すだけです。二重請求かどうかは、請求書の原本と取引の記録で確認してください。分割払い・毎月同額の定期請求も「同額・近い日」で印がつくことがあります。</li>
<li>取引先名は完全に同じ文字列でだけ照合します(大文字・小文字は区別しません)。「株式会社」と「(株)」は別の取引先として扱い、5 の判定で拾えることがあるだけです。</li>
<li>取引先名・請求番号に * ? ~ が入ると照合がずれることがあります。請求番号が数字だけのとき、0001 と 1 は同じと見なされます。</li>
<li>対象は 500 行までです。月をまたぐ・年をまたぐ重複は、期間を分けずに同じ表へ貼れば見つかります。</li>
<li>CSV の取り込み・文字コードの変換は含みません。日付が文字になっている CSV は、日付に直してから貼ってください。</li></ul>
<h2>検算について</h2><p>LibreOffice で再計算した結果を、別に書いた Python の計算と全行(境界値の行を足した 500 行)で照合し、一致を確認しました(xlsx と ods の両方)。数式をわざと壊した 9 通りのコピーは、すべて検算で見つかりました。Excel と Google スプレッドシート自体での動作確認はしていません。
配布物の使用は自己責任でお願いします。誤りは <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へ。</p>
{REF_T}<p>請求書ソフトそのものの比較は <a href="{BASE}">3 社の料金の比較(トップ)</a>・<a href="{BASE}free-plan.html">無料プランの比較</a>・<a href="{BASE}invoice-system.html">インボイス・電帳法の対応</a>を参照してください。取引先の登録番号の書き方を確かめるときは<a href="{BASE}invoice-no-check.html">登録番号の形式・検査数字チェック表</a>、受け取った請求書データのファイル名を整えるときは<a href="{BASE}denchoho-filename.html">電帳法のファイル名チェック・リネーム表</a>も使えます。</p>"""
t_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "SoftwareApplication", "name": "請求書 CSV の重複請求チェック表", "applicationCategory": "BusinessApplication",
     "operatingSystem": "Excel, LibreOffice Calc", "inLanguage": "ja", "description": T_DESC, "url": T_URL,
     "downloadUrl": T_FILES[".xlsx"], "fileFormat": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.oasis.opendocument.spreadsheet"],
     "datePublished": "2026-12-20", "dateModified": data["updated"], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
     "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}},
    {"@type": "HowTo", "name": "請求書 CSV から重複請求を見つける", "inLanguage": "ja", "totalTime": "PT10M",
     "tool": [{"@type": "HowToTool", "name": "Excel または LibreOffice Calc"}],
     "step": [{"@type": "HowToStep", "position": n, "name": a, "text": b, "url": T_URL} for n, (a, b) in enumerate(T_STEPS, 1)]},
    {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "重複請求チェック表", "item": T_URL}]}]}
(SITE / TP).write_text(page(T_TITLE + " | 請求書ソフト比較", t_body, TP, ld=t_ld, desc=T_DESC), encoding="utf-8")

# ---- 無料の道具 2: インボイス登録番号の形式・検査数字チェック表(検算の結果は ai-revenue の prototypes/invoice-no-check) ----
IP = "invoice-no-check.html"
I_URL = BASE + IP
I_FILES = {k: f"{BASE}downloads/toroku-bango-check{k}" for k in (".xlsx", ".ods", "-sample.xlsx", "-sample.ods")}
I_TITLE = "インボイス登録番号の形式・検査数字チェック表(Excel・LibreOffice、無料)"
I_DESC = "T+13 桁の登録番号を列に貼るだけで、T の有無・全角・ハイフン・桁数の崩れと、法人番号の検査数字(チェックデジット)の合否に印がつく無料の Excel・ods の表。数式のみでマクロなし。"
I_STEPS = [
    ("番号の列をコピーする", "請求書・取引先の一覧などから、登録番号(T+13 桁)の列をコピーします。"),
    ("A 列に貼り付ける", "チェック表の「登録番号」シートの A 列(2 行目から最大 500 行)に、値として貼り付けます。サンプルの行は消してかまいません。"),
    ("判定の列を見る", "K 列の判定が 0 で始まる行は赤(形式の誤り)、2 で始まる行は黄色(検査数字が合わない)になります。"),
    ("注意の列で直す点を知る", "全角・ハイフン・空白・T の有無は L 列に出ます。表は元の番号を書き換えないので、直すのは自分で行います。"),
    ("登録の有無は公表サイトで確かめる", "表で形式と検査数字が合っても、登録されているかは分かりません。国税庁の適格請求書発行事業者公表サイトで確認します(表の外の作業です)。"),
]
I_ROWS = [("0 数字以外の文字がある(または空)", "T と数字以外の文字が残る(英字の O と数字の 0 の取り違いなど)、または数字部分が空"),
          ("0 桁数が 13 でない", "T を除いた数字が 12 桁・14 桁など"),
          ("1 形式 OK・検査数字が一致", "13 桁の数字で、先頭の検査数字が法人番号の式の計算値と同じ"),
          ("2 形式 OK・検査数字が不一致", "13 桁の数字だが、先頭の検査数字が計算値と違う(入力の誤りの疑い。個人事業者の番号は下の限界を参照)")]
i_table = "<table><tr><th>判定</th><th>条件</th></tr>" + "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in I_ROWS) + "</table>"
NTA_C = "https://www.houjin-bangou.nta.go.jp/documents/houjinbangounokousei.pdf"
NTA_CD = "https://www.houjin-bangou.nta.go.jp/documents/checkdigit.pdf"
NTA_TUTATSU = "https://www.nta.go.jp/law/tsutatsu/kihon/shohi/01/07.htm"
NTA_KOHYO = "https://www.invoice-kohyo.nta.go.jp/"
i_body = f"""<h1>{e(I_TITLE)}</h1><p>{e(I_DESC)}</p>
{invoiceno_tool.tool_html(NTA_C, NTA_CD, NTA_TUTATSU, NTA_KOHYO, guides.CHECKED)}{invoiceno_tool.script()}{invoice_tool.pro_block()}
<h2>ダウンロード(無料・登録不要)</h2>
<ul><li>空の表: <a href="{I_FILES['.xlsx']}">toroku-bango-check.xlsx</a>(Excel) / <a href="{I_FILES['.ods']}">toroku-bango-check.ods</a>(LibreOffice)</li>
<li>サンプル入り: <a href="{I_FILES['-sample.xlsx']}">xlsx</a> / <a href="{I_FILES['-sample.ods']}">ods</a>(サンプルの番号は、国税庁の公開資料にある例と、検査数字を計算して作った例、わざと崩した例です。実在の事業者の登録を示すものではありません)</li></ul>
<p>数式だけで作り、マクロは使っていません。Google スプレッドシートには「ファイル → インポート」で取り込めるはずですが、こちらでは試していません(未確認)。</p>
<h2>使い方</h2><ol>{''.join(f'<li><b>{e(a)}</b>: {e(b)}</li>' for a, b in I_STEPS)}</ol>
<h2>何に印がつくか</h2>{i_table}
<p>登録番号は「T」+13 桁の数字です。表は、全角の数字・Ｔ・全角空白、各種のハイフン(-、－、ー など)を半角にそろえたうえで、T が付いているか(小文字の t は注意に出ます)、ハイフン・空白が入っているかを注意の列に出します。「集計」シートに、判定ごとの行数と、全角・ハイフン・T なしの行数が出ます。</p>
<h2>検査数字の式と出典</h2>
<p>法人番号は 13 桁で、先頭の 1 桁が検査用数字(チェックデジット)、残りの 12 桁が基礎番号です。国税庁の「法人番号の構成」によると、検査用数字は <b>9 −(基礎番号の各桁 Pn × Qn の和を 9 で割った余り)</b> で計算します。Pn は基礎番号の最下位の桁を 1 桁目としたときの n 桁目の数字、Qn は n が奇数なら 1、偶数なら 2 です(財務省令第 2 条)。</p>
<p>例(国税庁「チェックデジットの計算」の例): 基礎番号 700110005901 は、最下位から数えて奇数桁の和が 11、偶数桁の和が 13 なので、11 + 13×2 = 37、37 を 9 で割った余り 1、9 − 1 = 8。法人番号は 8700110005901 になります。表のサンプルにこの例を入れてあり、一致と判定されます。</p>
<p>出典: <a href="{NTA_C}" rel="nofollow noopener">国税庁「法人番号の構成」(PDF)</a>・<a href="{NTA_CD}" rel="nofollow noopener">国税庁「チェックデジットの計算」(PDF)</a>。登録番号の構成(法人番号を有する課税事業者は「T+法人番号」、それ以外は「T+13 桁の数字」で、個人番号は使わず法人番号とも重複しない)は<a href="{NTA_TUTATSU}" rel="nofollow noopener">消費税法基本通達 1-7-2</a>。</p>
<h2>限界(先に読んでください)</h2><ul>
<li><b>個人事業者などの番号</b>(法人番号がない「T+13 桁」)の検査数字の式は、上の通達や国税庁の登録申請書の記載要領・Q&amp;A では確認できませんでした。表は法人番号の式をすべての番号に当てているので、「2 … 不一致」が出ても、個人事業者の番号なら誤りとは限りません。その場合は形式(T+13 桁の数字)の確認だけの結果として読んでください。</li>
<li>「形式 OK・一致」は、形式と検査数字の整合だけの結果です。その番号が登録されているか、誰の番号か、登録が有効かは分かりません。</li>
<li>登録の有無・登録日・失効は、<a href="{NTA_KOHYO}" rel="nofollow noopener">国税庁の適格請求書発行事業者公表サイト</a>で番号を入力して確かめてください。この表と本サイトは、そのサイトへ照会しません(表の外の作業です)。</li>
<li>タブ・改行・上記以外の記号は取り除かないので「数字以外の文字がある」になります。対象は 500 行までです。</li></ul>
<h2>検算について</h2><p>LibreOffice で再計算した結果を、別に書いた Python の計算(国税庁の式をそのまま実装)と 500 行(国税庁の例・全角・ハイフンの各種・桁数違い・数字の取り違い・隣り合う数字の入れ替えを含む)で照合し、一致を確認しました(xlsx と ods の両方)。数式をわざと壊した 17 通りのコピーは、すべて検算で見つかりました。検算の途中で、Excel の「=」が大文字・小文字を区別しないため小文字の t を T と見なす誤りが見つかり、EXACT 関数に直しました。Excel と Google スプレッドシート自体での動作確認はしていません。
配布物の使用は自己責任でお願いします。誤りは <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へ。</p>
{REF_I}<p>請求書ソフトそのものの比較は <a href="{BASE}">3 社の料金の比較(トップ)</a>・<a href="{BASE}invoice-system.html">インボイス・電帳法の対応</a>・<a href="{BASE}free-plan.html">無料プランの比較</a>を、インボイスの記載事項(6項目)は<a href="{BASE}invoice-contents.html">適格請求書の記載事項</a>を、請求書の CSV の確認は<a href="{BASE}csv-dup-check.html">重複請求チェック表</a>を、電子取引データのファイル名の整え方は<a href="{BASE}denchoho-filename.html">電帳法のファイル名チェック・リネーム表</a>を参照してください。</p>"""
i_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "SoftwareApplication", "name": "インボイス登録番号の形式・検査数字チェック表", "applicationCategory": "BusinessApplication",
     "operatingSystem": "Excel, LibreOffice Calc", "inLanguage": "ja", "description": I_DESC, "url": I_URL,
     "downloadUrl": I_FILES[".xlsx"], "fileFormat": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.oasis.opendocument.spreadsheet"],
     "datePublished": "2026-12-20", "dateModified": data["updated"], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
     "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}},
    {"@type": "HowTo", "name": "登録番号の形式と検査数字を表でまとめて確かめる", "inLanguage": "ja", "totalTime": "PT5M",
     "tool": [{"@type": "HowToTool", "name": "Excel または LibreOffice Calc"}],
     "step": [{"@type": "HowToStep", "position": n, "name": a, "text": b, "url": I_URL} for n, (a, b) in enumerate(I_STEPS, 1)]},
    {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "登録番号チェック表", "item": I_URL}]}]}
(SITE / IP).write_text(page(I_TITLE + " | 請求書ソフト比較", i_body, IP, ld=i_ld, desc=I_DESC), encoding="utf-8")

# ---- 無料の道具 3: 電子帳簿保存法のファイル名チェック・リネーム表(検算の結果は ai-revenue の prototypes/denchoho-filename) ----
FN_MUT = 44
NP = "denchoho-filename.html"
N_URL = BASE + NP
N_FILES = {k: f"{BASE}downloads/denchoho-filename-check{k}" for k in (".xlsx", ".ods", "-sample.xlsx", "-sample.ods")}
N_TITLE = "電子帳簿保存法のファイル名の付け方・一括リネーム表(Excel・LibreOffice、無料)"
N_DESC = "取引日・取引先・金額・書類の種類を入れると「20261220_株式会社○○_11000_請求書.pdf」の形のファイル名ができ、使えない文字・長さ・日付の形式の誤りに印がつく無料の Excel・ods の表。リネームのコマンドも出る。数式のみでマクロなし。"
N_STEPS = [
    ("4 項目を貼り付ける", "チェック表の「ファイル名」シートの A〜D 列(2 行目から最大 500 行)に、取引日・取引先・金額・書類の種類(任意)を値として貼り付けます。サンプルの行は消してかまいません。"),
    ("現在のファイル名を入れる(任意)", "E 列に、いま付いているファイル名(フォルダ名なし)を入れると、K・L 列にリネームのコマンドが出ます。拡張子は現在のファイル名から引き継ぎます。"),
    ("判定を見る", "F 列が「0 誤りあり」の行は赤(新しいファイル名は出ません)、「1 注意あり」は黄色、「2 問題なし」はそのまま使えます。理由は H・I・J 列に出ます。"),
    ("新しいファイル名で保存し直す", "G 列の名前を使って、手でファイル名を変えるか、K・L 列のコマンドで一括して変えます(下の「一括リネーム」)。コマンドの実行は表の外の作業です。"),
]
N_ROWS = [("0 誤りあり", "取引日が日付の形式でない・存在しない日付、取引先が空、金額が 0 以上の整数でない、取引先・書類の種類に使えない文字(\\ / : * ? \" < > | とタブ・改行)がある、ファイル名が 255 文字を超える"),
          ("1 注意あり", "取引先名・書類の種類に区切りの _ が含まれる、ファイル名が 100 文字を超える、同じ名前になる行が複数ある、現在のファイル名にフォルダの区切りがある"),
          ("2 問題なし", "上のどれにも当たらない。新しいファイル名がそのまま使える")]
n_table = "<table><tr><th>判定</th><th>条件</th></tr>" + "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in N_ROWS) + "</table>"
NTA_QA = "https://www.nta.go.jp/law/joho-zeikaishaku/sonota/jirei/r0807denshi/02.htm"
NTA_QA_IDX = "https://www.nta.go.jp/law/joho-zeikaishaku/sonota/jirei/r0807denshi/index.htm"
n_body = f"""<h1>{e(N_TITLE)}</h1><p>{e(N_DESC)}</p>
{denchoho_tool.tool_html(NTA_QA, guides.CHECKED)}{denchoho_tool.script()}{invoice_tool.pro_block()}
<h2>ダウンロード(無料・登録不要)</h2>
<ul><li>空の表: <a href="{N_FILES['.xlsx']}">denchoho-filename-check.xlsx</a>(Excel) / <a href="{N_FILES['.ods']}">denchoho-filename-check.ods</a>(LibreOffice)</li>
<li>サンプル入り: <a href="{N_FILES['-sample.xlsx']}">xlsx</a> / <a href="{N_FILES['-sample.ods']}">ods</a>(取引先はすべて架空です。国税庁の資料にある「㈱霞商店」の例の行を 1 つ含みます)</li></ul>
<p>数式だけで作り、マクロは使っていません。Google スプレッドシートには「ファイル → インポート」で取り込めるはずですが、こちらでは試していません(未確認)。</p>
<h2>国税庁の資料が示していること</h2>
<p>国税庁の「電子帳簿保存法一問一答【電子取引関係】」(2026-12-20 に本文を取得して確認)は、電子取引のデータの保存では、<b>取引年月日その他の日付・取引金額・取引先</b>で検索できる状態が必要だとしています(問48)。保存用のシステムがない場合の方法の 1 つとして、<b>ファイル名に「取引年月日その他の日付」「取引金額」「取引先」を含め、統一した順序で入力しておく</b>ことで、検索の要件を満たすものと考えられる、と示しています(問49)。例は、2021 年 1 月 31 日付の株式会社霞商店からの 110,000 円の請求書データ →「20210131_㈱霞商店_110000」です(問19・問49)。日付は和暦でも西暦でもよいが、混在は検索の妨げになるのでどちらかに統一する、とも書かれています(問49)。</p>
<p>金額のない書類は、金額を空欄または 0 円とする(空欄の場合は空欄で検索できるようにしておく)(問56)、1 つのデータに複数の取引があるときの日付・金額の取り方は自社で一貫させる(問55)とされています。この表は、これに沿って「取引日(西暦 8 桁)_取引先_金額_書類の種類.拡張子」の順に<b>固定</b>して、ばらつきを防ぎます(書類の種類は国税庁の例にはない、この表の追加の項目です)。</p>
<p>出典: <a href="{NTA_QA}" rel="nofollow noopener">国税庁「電子帳簿保存法一問一答【電子取引関係】Ⅱ 適用要件」</a>(問19・48・49・51・52・55・56)。一覧は<a href="{NTA_QA_IDX}" rel="nofollow noopener">同・目次</a>。</p>
<h2>使い方</h2><ol>{''.join(f'<li><b>{e(a)}</b>: {e(b)}</li>' for a, b in N_STEPS)}</ol>
<h2>何に印がつくか</h2>{n_table}
<p>取引日は、2026/12/20・2026-12-20・20261220・2026年12月20日・全角・Excel の日付の値を受け付け、8 桁にそろえます(和暦は扱いません)。金額の「,」や「円」・全角は直します。「集計」シートに、判定ごと・原因ごとの行数が出ます。</p>
<h2>一括リネーム(表の外の作業)</h2>
<p>この表はファイルに触りません。名前の変更は、次のどちらかで自分で行います。</p>
<ul><li><b>1 つずつ</b>: Windows はファイルを選んで F2 キー、Mac はファイルを選んで Return キーで名前を変更し、G 列の名前を貼ります。</li>
<li><b>まとめて(コマンド)</b>: E 列に現在のファイル名を入れた行には、K 列に Windows の PowerShell 用、L 列に Mac のターミナル用のコマンドが出ます。Windows は、フォルダをエクスプローラーで開き、アドレスバーに <code>powershell</code> と入力して Enter、開いた画面に K 列を貼ります。Mac は、ターミナルで <code>cd </code>(最後に空白)と入力してフォルダをドラッグし Enter、L 列を貼ります。Mac の <code>mv -n</code> は同じ名前のファイルがあっても上書きしません。</li></ul>
<p>コマンドは、貼る前に中身を読み、先に 1 ファイルで試してください。コマンドの実行は利用者の作業で、この表も本サイトも実行しません。<b>Windows・Mac 上でのコマンドの実行は、こちらでは試していません(未確認)</b>。表の中で確かめたのは、コマンドの文字列が想定どおりに作られることです。</p>
<h2>限界(先に読んでください)</h2><ul>
<li><b>要件の判定ではありません。</b>この表が見るのは、ファイル名の形と、Windows・Mac で名前に使えない文字だけです。電子取引のデータ保存には、ほかにも要件(改ざん防止の措置など)があります。ファイル名で検索の要件を満たす方法は、税務職員のダウンロードの求めに応じられることが前提とされています(問49)。</li>
<li>基準期間の売上高が 5,000 万円以下の事業者などは、検索機能の確保が不要になる場合があります(問48・51・52)。自分が当てはまるか、いつの取引から適用されるかは、国税庁の資料や税理士で確認してください。法的な助言ではありません。</li>
<li>ファイル名の長さ(255 文字・100 文字)と使えない文字は、Windows・Mac の一般的な制約にもとづくこの表の目安で、国税庁の要件ではありません。Windows の予約名(CON・NUL など)、先頭のピリオド、フォルダを含めた全体の長さは見ません。</li>
<li>取引先名の表記ゆれ(㈱ と 株式会社 など)は直しません。どちらにそろえるかは自分で決めてください。</li>
<li>セル内の改行は、LibreOffice では数式から見えず、使えない文字として数えられません(Excel では数える設計ですが、Excel での確認はしていません)。</li>
<li>対象は 500 行までです。</li></ul>
<h2>検算について</h2><p>LibreOffice で再計算した結果を、別に書いた Python の計算と全行(日付・金額・取引先・長さの境界値、全角・各種の区切り・使えない文字・同名・コマンドの引用符を含む 500 行)で照合し、一致を確認しました(xlsx と ods の両方)。数式をわざと壊した {FN_MUT} 通りのコピーは、すべて検算で見つかりました。Excel と Google スプレッドシート自体での動作確認はしていません。
配布物の使用は自己責任でお願いします。誤りは <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へ。</p>
{REF_N}<p>請求書ソフトそのものの比較は <a href="{BASE}">3 社の料金の比較(トップ)</a>・<a href="{BASE}invoice-system.html">インボイス・電帳法の対応</a>・<a href="{BASE}free-plan.html">無料プランの比較</a>を、請求書・領収書の保存期間は<a href="{BASE}retention.html">請求書・領収書の保存期間</a>を、取引先の登録番号の確認は<a href="{BASE}invoice-no-check.html">登録番号の形式・検査数字チェック表</a>を、請求書 CSV の確認は<a href="{BASE}csv-dup-check.html">重複請求チェック表</a>を参照してください。</p>"""
n_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "SoftwareApplication", "name": "電子帳簿保存法のファイル名チェック・リネーム表", "applicationCategory": "BusinessApplication",
     "operatingSystem": "Excel, LibreOffice Calc", "inLanguage": "ja", "description": N_DESC, "url": N_URL,
     "downloadUrl": N_FILES[".xlsx"], "fileFormat": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.oasis.opendocument.spreadsheet"],
     "datePublished": "2026-12-20", "dateModified": data["updated"], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
     "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}},
    {"@type": "HowTo", "name": "電子取引データのファイル名を取引日・取引先・金額でそろえる", "inLanguage": "ja", "totalTime": "PT10M",
     "tool": [{"@type": "HowToTool", "name": "Excel または LibreOffice Calc"}],
     "step": [{"@type": "HowToStep", "position": n, "name": a, "text": b, "url": N_URL} for n, (a, b) in enumerate(N_STEPS, 1)]},
    {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "電帳法のファイル名チェック表", "item": N_URL}]}]}
(SITE / NP).write_text(page(N_TITLE + " | 請求書ソフト比較", n_body, NP, ld=n_ld, desc=N_DESC), encoding="utf-8")

# ---- 時間単価の計算(jikan-tanka.html。入力欄・無料の簡易シート・booth_url の区画は jikantanka_tool.py) ----
jikantanka_tool.copy_downloads(SITE)
_jt = jikantanka_tool.page_parts(BASE, data["updated"])
(SITE / jikantanka_tool.PATH).write_text(page(_jt[0] + " | 請求書ソフト比較", _jt[2], jikantanka_tool.PATH, ld=_jt[3], desc=_jt[1]), encoding="utf-8")

# ---- 国税庁など一次資料だけの解説ページ(guides.py。出典・確認日つき。広告・順位づけなし) ----
for g_path, g_short, g_h1, g_desc, g_body, g_cites in guides.guides(BASE):
    g_url = BASE + g_path
    g_ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": g_h1, "inLanguage": "ja", "datePublished": guides.CHECKED, "dateModified": guides.MODIFIED.get(g_path, guides.CHECKED),
         "description": g_desc, "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}, "mainEntityOfPage": g_url,
         "citation": [{"@type": "WebPage", "name": n, "url": u} for n, u in g_cites]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": g_short, "item": g_url}]}]}
    (SITE / g_path).write_text(page(g_h1 + " | 請求書ソフト比較", g_body, g_path, ld=g_ld, desc=g_desc), encoding="utf-8")

_GUIDE_PATHS = {g[0] for g in guides.guides(BASE)}  # 解説ページは確認日(guides.CHECKED)を lastmod にする。入口は関連リンクを足したので同じ日
urls = [("", guides.CHECKED), ("privacy.html", data["updated"])] + [(p, guides.MODIFIED.get(p, guides.CHECKED) if p in _GUIDE_PATHS else data["updated"]) for p, _, _ in LT_PAGES]
(SITE / "sitemap.xml").write_text('<?xml version="1.0" encoding="utf-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
    "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{m}</lastmod></url>" for p, m in urls) + "</urlset>", encoding="utf-8")
(SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
(SITE / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
status = {"built_at": datetime.datetime.now(JST).isoformat(timespec="seconds"), "updated": data["updated"],
          "rows": len(data["rows"]), "has_ad": has_ad, "stale": stale, "analytics": bool(GC), "indexnow_key": INDEXNOW_KEY}
(SITE / "status.json").write_text(json.dumps(status, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(status, ensure_ascii=False))
