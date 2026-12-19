#!/usr/bin/env python3
"""data.json → site/(index.html、status.json、sitemap.xml、robots.txt、privacy.html)。依存なし。

- 全行に出典URL・確認日・確認区分が無ければビルド失敗(薄い比較・根拠のない記載の防止)。
- 確認日が STALE_DAYS を超えた行は status.json の stale に載せる → 毎日の点検(check.py)が失敗し issue で通知。
- 広告のリンク(affiliate_url)がある行が 1 つでもあれば、冒頭に【PR】表記を自動で出し、リンクに rel="sponsored" を付ける(景品表示法のステマ規制)。
- GOATCOUNTER_CODE があるときだけ Cookie なしの計測タグを入れる。外部リンクのクリックは GoatCounter のイベントとして数える。
"""
import datetime, html, json, os, pathlib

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


def page(title, body, path, ld=None):
    desc = data['lead'][:120]
    ldj = (f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else "")
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{BASE}{path}">
<meta property="og:type" content="article"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{BASE}{path}"><meta property="og:locale" content="ja_JP"><meta name="twitter:card" content="summary">{ldj}{f'<meta name="google-site-verification" content="{e(GSV)}">' if GSV else ""}
<style>body{{font:16px/1.75 system-ui,sans-serif;max-width:900px;margin:0 auto;padding:1em;color:#222}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.45em;vertical-align:top;font-size:14px;text-align:left}}
.pr{{background:#fff3cd;padding:.6em;border:1px solid #e0c870}}.m{{color:#666;font-size:.85em}}
footer{{margin-top:3em;font-size:.85em;color:#555;border-top:1px solid #ddd;padding-top:1em}}</style>{tag}</head><body>
{body}<footer>最終確認 {e(data['updated'])}。料金は各社の公式ページを出典とし、変更されることがあります。申し込みの前に公式の最新の表示を確認してください。
<a href="{BASE}privacy.html">プライバシー・運営について</a></footer></body></html>"""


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
<p>ページは公開情報をもとに自動の検査(出典・確認日の必須化と 30 日の鮮度の点検)を通して生成しています。広告を掲載するときは、ページの冒頭に【PR】と表示します。</p>
<p>誤りの指摘は <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へお願いします。</p>"""
(SITE / "privacy.html").write_text(page("プライバシー・運営について", privacy, "privacy.html"), encoding="utf-8")
(SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="utf-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{BASE}</loc><lastmod>{data["updated"]}</lastmod></url><url><loc>{BASE}privacy.html</loc><lastmod>{data["updated"]}</lastmod></url></urlset>', encoding="utf-8")
(SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
(SITE / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
status = {"built_at": datetime.datetime.now(JST).isoformat(timespec="seconds"), "updated": data["updated"],
          "rows": len(data["rows"]), "has_ad": has_ad, "stale": stale, "analytics": bool(GC), "indexnow_key": INDEXNOW_KEY}
(SITE / "status.json").write_text(json.dumps(status, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(status, ensure_ascii=False))
