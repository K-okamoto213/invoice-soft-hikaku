"""jikan-tanka.html(時間単価・見積の逆算。t_2e6a25ae)の本文・入力式計算・無料簡易版の案内・booth_url の区画。依存なし。
ページ内の JS だけ(外部読み込み・送信・保存・追跡なし、innerHTML 不使用)。
計算の定めの正本は ai-revenue の prototypes/project-time-rate(SPEC.md・verify.py)。SPEC に無い計算(税・社会保険・手数料・経費・目標からの逆算の見積額など)は載せない。基準実装は verify.py の expected_values()。
案件ごと: 実績時間(空は 0)・見積との差(= 実績 − 見積。見積が入り実績 > 0 のときだけ)・入力額÷実績時間(受注額が入り実績 > 0 のときだけ)・目標との差(= 上の値 − 目標)・
判定(受注額が空=受注額入力待ち / 実績 ≤ 0=記録待ち / 値 ≥ 目標=目標以上 / それ以外=目標未満)。集計: 案件数・実績あり案件数・入力額合計・実績時間合計・修正時間合計・目標未満案件数。
"""
import html
import json
import os
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = "jikan-tanka-sheet"
PATH = "jikan-tanka.html"

JS = r"""
(function(root){
  'use strict';
  var MAXROWS = 100;
  var BAD = '数値(0 以上)として読めない';
  function half(s){
    var o = '', i, cc;
    for (i = 0; i < s.length; i++){
      cc = s.charCodeAt(i);
      o += (cc >= 0xff10 && cc <= 0xff19) ? String.fromCharCode(cc - 0xfee0) : (cc === 0xff0e ? '.' : s.charAt(i));
    }
    return o;
  }
  function trim(s){ return String(s).replace(/^[ \u3000\t]+|[ \u3000\t]+$/g, ''); }
  // 空 → {e:true}、数値 → {n}、読めない → {bad:true}
  function num(raw){
    var t = half(String(raw === undefined || raw === null ? '' : raw)).replace(/[,\uff0c\u5186\u00a5\uffe5hH \u3000\t]|\u6642\u9593/g, '');
    if (t === '') return {e: true};
    if (!/^[0-9]{1,12}(\.[0-9]+)?$/.test(t)) return {bad: true};
    return {n: parseFloat(t)};
  }
  function calcRow(r, target){
    var est = num(r.est), amt = num(r.amt), hrs = num(r.hrs), rev = num(r.rev), bad = [], hours, o;
    if (est.bad) bad.push('見積時間が' + BAD);
    if (amt.bad) bad.push('受注額が' + BAD);
    if (hrs.bad) bad.push('実績時間が' + BAD);
    if (rev.bad) bad.push('修正時間が' + BAD);
    o = {id: r.id, err: bad, ok: bad.length === 0, hours: 0, diff: '', rev: 0, rate: '', gap: '', status: '', amt: 0, note: []};
    if (!o.ok) return o;
    hours = hrs.e ? 0 : hrs.n;
    o.hours = hours;
    o.rev = rev.e ? 0 : rev.n;
    o.amt = amt.e ? 0 : amt.n;
    if (!est.e && hours > 0) o.diff = hours - est.n;
    if (!amt.e && hours > 0){ o.rate = amt.n / hours; o.gap = o.rate - target; }
    if (amt.e) o.status = '受注額入力待ち';
    else if (hours <= 0) o.status = '記録待ち';
    else if (o.rate >= target) o.status = '目標以上';
    else o.status = '目標未満';
    if (o.rev > hours) o.note.push('修正時間が実績時間より大きい');
    return o;
  }
  function calcRows(rows, targetRaw){
    var t = num(targetRaw), target = t.n === undefined ? 0 : t.n, res = [], i, o, S = {count: 0, withHours: 0, amount: 0, hours: 0, rev: 0, below: 0, invalid: 0};
    for (i = 0; i < rows.length; i++){
      o = calcRow(rows[i], target);
      res.push(o);
      if (!o.ok){ S.invalid++; continue; }
      S.count++;
      if (o.hours > 0) S.withHours++;
      S.amount += o.amt; S.hours += o.hours; S.rev += o.rev;
      if (o.status === '目標未満') S.below++;
    }
    return {rows: res, summary: S, target: target, targetBad: !!t.bad};
  }
  function splitLine(line, delim){
    var out = [], cur = '', q = false, i, ch;
    for (i = 0; i < line.length; i++){
      ch = line.charAt(i);
      if (q){
        if (ch === '"'){ if (line.charAt(i + 1) === '"'){ cur += '"'; i++; } else q = false; }
        else cur += ch;
      } else if (ch === '"' && cur === '') q = true;
      else if (ch === delim){ out.push(cur); cur = ''; }
      else cur += ch;
    }
    out.push(cur);
    return out;
  }
  // 1 行 = 案件ID, 見積時間, 受注額, 実績時間, うち修正時間
  function parseText(text){
    var lines = String(text || '').split(/\r\n|\r|\n/), rows = [], i, f, k, hit = false, header = false, over = false;
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000\t,]/g, '') === '') continue;
      f = splitLine(lines[i], lines[i].indexOf('\t') >= 0 ? '\t' : ',');
      for (k = 0; k < 5; k++) f[k] = trim(f[k] === undefined ? '' : f[k]);
      if (!hit){ hit = true; if (f[0].indexOf('\u6848\u4ef6') === 0){ header = true; continue; } }
      if (rows.length >= MAXROWS){ over = true; break; }
      rows.push({id: f[0] === '' ? '(' + (i + 1) + ' 行目)' : f[0], est: f[1], amt: f[2], hrs: f[3], rev: f[4]});
    }
    return {rows: rows, header: header, over: over};
  }
  function checkText(text, target){ return calcRows(parseText(text).rows, target); }
  var API = {calcRows: calcRows, calcRow: calcRow, checkText: checkText, parseText: parseText, num: num, MAXROWS: MAXROWS};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function fmt(n, d){
    var s = n.toFixed(d), p, neg = s.charAt(0) === '-';
    if (neg) s = s.slice(1);
    p = s.split('.');
    p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    if (p[1]) p[1] = p[1].replace(/0+$/, '');
    return (neg ? '-' : '') + p[0] + (p[1] ? '.' + p[1] : '');
  }
  function sgn(n, d){ var s = fmt(n, d); return (n > 0 ? '+' : '') + s; }
  function render(res, out, extra){
    var i, o, ul, li, S = res.summary, cls, parts;
    out.textContent = '';
    if (res.targetBad) out.appendChild(el('p', '目標時間単価が' + BAD + 'ため 0 円として判定しています。', 'in-wn'));
    ul = document.createElement('ul');
    for (i = 0; i < res.rows.length; i++){
      o = res.rows[i];
      li = document.createElement('li');
      li.appendChild(el('span', o.id + ': ', ''));
      if (!o.ok){ li.appendChild(el('b', '読めない項目があります', 'in-ng')); li.appendChild(el('div', o.err.join(' / '), 'm in-ng')); ul.appendChild(li); continue; }
      cls = o.status === '目標以上' ? 'in-ok' : o.status === '目標未満' ? 'in-ng' : 'in-wn';
      li.appendChild(el('b', o.status, cls));
      parts = ['実績時間 ' + fmt(o.hours, 2) + ' 時間'];
      parts.push('見積との差 ' + (o.diff === '' ? '(見積時間と実績時間が入ると出ます)' : sgn(o.diff, 2) + ' 時間' + (o.diff > 0 ? '(見積超過)' : '')));
      parts.push('入力額÷実績時間 ' + (o.rate === '' ? '(受注額と実績時間が入ると出ます)' : fmt(o.rate, 1) + ' 円/時'));
      if (o.gap !== '') parts.push('目標との差 ' + sgn(o.gap, 1) + ' 円/時');
      if (o.rev > 0) parts.push('修正時間 ' + fmt(o.rev, 2) + ' 時間');
      li.appendChild(el('div', parts.join(' / '), 'm'));
      if (o.note.length) li.appendChild(el('div', '注意: ' + o.note.join(' / '), 'm in-wn'));
      ul.appendChild(li);
    }
    out.appendChild(el('p', '集計: 案件 ' + S.count + ' 件(実績時間あり ' + S.withHours + ' 件)/入力額の合計 ' + fmt(S.amount, 0) + ' 円/実績時間の合計 ' + fmt(S.hours, 2) + ' 時間/修正時間の合計 ' + fmt(S.rev, 2) + ' 時間/目標未満 ' + S.below + ' 件' +
      (S.invalid ? '/読めない行 ' + S.invalid + ' 件(集計に含めていません)' : '') + (extra || ''), 'in-sum'));
    out.appendChild(ul);
  }
  function runOne(){
    var out = $('jt-out1'), row = {id: '1 件', est: $('jt-est').value, amt: $('jt-amt').value, hrs: $('jt-hrs').value, rev: $('jt-rev').value};
    if (row.est === '' && row.amt === '' && row.hrs === '' && row.rev === ''){ out.textContent = ''; out.appendChild(el('p', '受注額と実績時間を入れると、その場で入力額÷実績時間が出ます。', 'm')); return; }
    render(calcRows([row], $('jt-target').value), out, '');
  }
  function runMany(){
    var out = $('jt-out2'), p = parseText($('jt-text').value);
    if (p.rows.length === 0){ out.textContent = ''; out.appendChild(el('p', '案件を貼ると、案件ごとの判定と集計が出ます(1 行に 1 案件。列は 案件ID・見積時間・受注額・実績時間・うち修正時間 の順)。', 'm')); return; }
    render(calcRows(p.rows, $('jt-target').value), out, (p.over ? '(' + MAXROWS + ' 件までを計算しました)' : '') + (p.header ? '(1 行目は見出しとして読み飛ばしました)' : ''));
  }
  function bind(){
    ['jt-est', 'jt-amt', 'jt-hrs', 'jt-rev'].forEach(function(id){ $(id).addEventListener('input', runOne); });
    $('jt-text').addEventListener('input', runMany);
    $('jt-target').addEventListener('input', function(){ runOne(); runMany(); });
    runOne(); runMany();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html():
    return """<h2 id="nyuryoku">受注額と作業時間から、時間単価を出す</h2>
<style>.in-ok{color:#0a6b2d}.in-wn{color:#8a5a00}.in-ng{color:#a40000}#jt label{display:block;margin-top:.6em}#jt textarea{font:inherit;width:100%;max-width:44em}#jt input[type=text]{width:9em;font:inherit}#jt-out1 li,#jt-out2 li{margin-bottom:.6em}</style>
<p>受託・制作の案件の<b>受注額(見積額)</b>と<b>実績の作業時間</b>から、<b>入力額÷実績時間</b>(円/時)と、見積時間との差を出します。計算はこの表(下の Excel・ods)と同じ定めで、<b>入れた数字を割るだけ</b>です。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。</p>
<div id="jt">
<label for="jt-target"><b>目標時間単価</b>(円/時。空なら 0 円): <input id="jt-target" type="text" inputmode="decimal" autocomplete="off" placeholder="3000"></label>
<h3>1 件だけ計算する</h3>
<label for="jt-amt">受注額(円): <input id="jt-amt" type="text" inputmode="decimal" autocomplete="off" placeholder="30000"></label>
<label for="jt-est">見積時間(時間・省略可): <input id="jt-est" type="text" inputmode="decimal" autocomplete="off" placeholder="10"></label>
<label for="jt-hrs">実績時間(時間): <input id="jt-hrs" type="text" inputmode="decimal" autocomplete="off" placeholder="12.5"></label>
<label for="jt-rev">うち修正の時間(時間・省略可): <input id="jt-rev" type="text" inputmode="decimal" autocomplete="off" placeholder="2"></label>
<div id="jt-out1" aria-live="polite"></div>
<h3>複数の案件をまとめて計算する</h3>
<label for="jt-text"><b>案件の一覧</b>(1 行に 1 案件。カンマ区切りか、Excel からコピーしたタブ区切り。100 件まで。1 行目が「案件」で始まる見出しなら読み飛ばします)</label>
<textarea id="jt-text" rows="6" autocomplete="off" spellcheck="false" placeholder="案件ID,見積時間,受注額,実績時間,うち修正時間&#10;A-001,10,30000,12.5,2&#10;A-002,6,18000,5,0"></textarea>
<div id="jt-out2" aria-live="polite"></div>
<noscript><p class="in-ng">この欄の計算には JavaScript が必要です。下の Excel・ods の表も使えます。</p></noscript>
</div>
<h3>この計算でわかること・わからないこと</h3>
<ul>
<li>出すのは、<b>入力額÷実績時間</b>(受注額 ÷ 実績時間)、<b>見積との差</b>(実績時間 − 見積時間。プラスは見積超過)、<b>目標との差</b>(入力額÷実績時間 − 目標時間単価)、判定(受注額入力待ち / 記録待ち / 目標以上 / 目標未満)と、案件の集計(件数・入力額の合計・実績時間の合計・修正時間の合計・目標未満の件数)だけです。</li>
<li>見積時間は、見積時間と実績時間が入ったときだけ差を出します。実績時間が空か 0 のときは「記録待ち」で、時間単価は出しません。受注額が空のときは「受注額入力待ち」です。</li>
<li><b>税・源泉徴収・消費税・プラットフォームなどの手数料・必要経費・請求や入金・記録していない時間は反映しません。</b>どの金額(税込か税抜か、手数料を引いた後か)を入れるかは利用者の判断で、この欄は入れた数字を割るだけです。手取りや税務上の所得、適正な価格を示すものではありません。</li>
<li>数字は 0 以上の数で、「,」「円」「時間」・全角も読みます(負の数・「1:30」のような時刻の書き方は読みません。1.5 のように小数にしてください)。読めない項目がある行は「読めない項目があります」と出し、集計に含めません。案件 ID が空の行は「(n 行目)」とします。</li>
</ul>
<p class="m">この欄は表と同じ定めを当てはめるだけの道具で、税務・会計・価格設定の助言ではありません。個別の判断は税理士などの専門家に確認してください。結果を保証するものではありません。</p>"""


def script():
    return f"<script>{JS}</script>"


def _cfg():
    p = ROOT / "booth.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def booth_block():
    """booth.json の booth_url(環境変数 BOOTH_URL が優先)が空なら空文字(出力は区画なしと同一)。https:// 以外は BUILD FAIL。"""
    cfg = _cfg()
    url = (os.environ.get("BOOTH_URL") or cfg.get("booth_url") or "").strip()
    name = cfg.get("booth_name") or "案件別 見積・作業時間・時間単価シート(有料版)"
    if not url:
        return ""
    if not url.startswith("https://"):
        raise SystemExit("BUILD FAIL: booth_url は https:// で始まる URL にする")
    e = html.escape
    return (f'<section id="booth" class="pr"><h2>運営者の有料版のご案内(自社商品の広告)</h2>'
            f'<p>この無料の簡易版は、このサイトの運営者が作った有料版 <a href="{e(url)}" rel="noopener">{e(name)}</a> の一部です。'
            f'有料版は作業ログのシートに日付・作業区分・時間を記録して案件ごとに集計できます。内容・価格は販売ページで確認してください。無料の簡易版と上の入力欄は今までどおり使えます。</p></section>')


def copy_downloads(site):
    (site / "downloads").mkdir(exist_ok=True)
    for f in sorted((ROOT / "downloads").glob(f"{FILES}*")):
        shutil.copy(f, site / "downloads" / f.name)


def page_parts(base, updated):
    """(title, desc, body, ld) を返す。"""
    e = html.escape
    url = base + PATH
    files = {k: f"{base}downloads/{FILES}{k}" for k in (".xlsx", ".ods", "-sample.xlsx", "-sample.ods")}
    title = "時間単価の計算(受注額÷作業時間・見積との差、無料の入力欄とExcel・ods)"
    desc = "受注額(見積額)と実績の作業時間から、入力額÷実績時間(円/時)と見積時間との差・目標との差をその場で計算。案件ごとの無料の簡易シート(Excel・ods、マクロなし)つき。税・手数料は含まない参考値。"
    steps = [("目標時間単価を決める", "上の欄に、目指す時間単価(円/時)を入れます。空なら 0 円として判定します。"),
             ("案件の数字を入れる", "受注額・見積時間・実績時間(・うち修正の時間)を入れます。複数ならカンマ区切りで貼り付けます。"),
             ("結果を見る", "入力額÷実績時間・見積との差・目標との差・判定が出ます。判定は算術の表示です。"),
             ("続けて記録するなら表を使う", "下の簡易シートを開き、案件ごとに実績時間などを入れると同じ計算が自動で出ます。")]
    body = f"""<h1>時間単価の計算(受注額÷作業時間・見積との差)</h1><p>{e(desc)}</p>
{tool_html()}{script()}{booth_block()}
<h2>ダウンロード(無料・登録不要)</h2>
<ul><li>空の簡易シート: <a href="{files['.xlsx']}">{FILES}.xlsx</a>(Excel) / <a href="{files['.ods']}">{FILES}.ods</a>(LibreOffice)</li>
<li>架空のサンプル入り: <a href="{files['-sample.xlsx']}">xlsx</a> / <a href="{files['-sample.ods']}">ods</a>(案件名・金額・時間はすべて架空です)</li></ul>
<p>簡易シートは、案件 50 件まで。案件ごとに見積時間・受注額・実績時間・うち修正時間を入れると、見積との差・入力額÷実績時間・目標との差・判定と、シート「集計」に件数・入力額の合計・実績時間の合計・修正時間の合計・目標未満の件数が出ます。数式だけで作り、マクロは使っていません。Google スプレッドシートには「ファイル → インポート」で取り込めるはずですが、こちらでは試していません(未確認)。</p>
<h2>使い方</h2><ol>{''.join(f'<li><b>{e(a)}</b>: {e(b)}</li>' for a, b in steps)}</ol>
<h2>限界(先に読んでください)</h2><ul>
<li>入れた受注額を入れた時間で割るだけの参考値です。税・源泉徴収・消費税・手数料・必要経費・請求や入金・記録していない時間は反映しません。手取りや所得、利益、適正な価格を示すものではありません。</li>
<li>簡易シートは、作業ログ(日付・作業区分ごとの時間)を持たず、実績時間と修正時間を案件の行に直接入力します。数値以外(文字)を入れたセルは 0 とみなされます。案件 ID は重複させないでください。</li>
<li>顧客名・連絡先・契約の内容などの個人情報や機密情報は、案件メモにも入力しないでください(このページの欄は入力内容を送信・保存しませんが、表のファイルは手元に保存されます)。</li></ul>
<h2>検算について</h2><p>このページの計算は、別に書いた基準の計算(案件ごとの判定・集計の定め)と、固定の事例と乱数の事例で一致することを確かめました。無料の簡易シートの数式は LibreOffice で再計算して同じ基準と照合しました(xlsx と ods の両方)。Excel と Google スプレッドシート自体での動作確認はしていません。配布物の使用は自己責任でお願いします。誤りは <a href="https://github.com/K-okamoto213/invoice-soft-hikaku/issues">GitHub の issue</a> へ。</p>
<p>請求書ソフトそのものの比較は <a href="{base}">3 社の料金の比較(トップ)</a>・<a href="{base}freelance.html">フリーランス向け</a>・<a href="{base}free-plan.html">無料プランの比較</a>を参照してください。</p>"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "SoftwareApplication", "name": "時間単価の計算と案件別の簡易シート", "applicationCategory": "BusinessApplication",
         "operatingSystem": "Excel, LibreOffice Calc", "inLanguage": "ja", "description": desc, "url": url,
         "downloadUrl": files[".xlsx"], "fileFormat": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.oasis.opendocument.spreadsheet"],
         "datePublished": "2026-12-21", "dateModified": updated, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
         "author": {"@type": "Organization", "name": "invoice-soft-hikaku"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "請求書ソフトの料金比較", "item": base},
            {"@type": "ListItem", "position": 2, "name": "時間単価の計算", "item": url}]}]}
    return title, desc, body, ld
