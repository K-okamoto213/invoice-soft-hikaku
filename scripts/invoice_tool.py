"""invoice-contents.html の入力式チェック(t_68ee79ea)。依存なし。ページ内の JS だけ(外部読み込み・追跡なし)。

- 6 項目の有無 → 欠けの一覧。
- 税率(10%・8%)ごとの対価の合計から消費税額を計算し、記載の消費税額が「税率ごとに 1 回の端数処理」と合うかを見る。
  端数処理の方法(切り捨て・切り上げ・四捨五入)は事業者が選べる(国税庁 Q&A 問57)ので、3 通りを出し、どれに合うかを示す。
- 計算は整数だけ(浮動小数点を使わない)。基準実装は ai-revenue の ops/tests/test_invoice_check.py の Python。
"""
import html, json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

ITEMS = [
    ("i1", "① 発行者の氏名又は名称と登録番号(T + 13 桁)"),
    ("i2", "② 取引年月日"),
    ("i3", "③ 取引内容(軽減税率の対象なら、その旨)"),
    ("i4", "④ 税率ごとに区分した合計額と適用税率"),
    ("i5", "⑤ 税率ごとに区分した消費税額等"),
    ("i6", "⑥ 書類の交付を受ける事業者の氏名又は名称"),
]

JS = r"""
(function(root){
  'use strict';
  function fdiv(n, d){ var q = Math.floor(n / d); while (q * d > n) q--; while ((q + 1) * d <= n) q++; return q; }
  function rnd(num, den, mode){
    if (mode === 'floor') return fdiv(num, den);
    if (mode === 'ceil') return fdiv(num + den - 1, den);
    return fdiv(2 * num + den, 2 * den);
  }
  function taxOf(amount, rate, basis, mode){
    return basis === 'incl' ? rnd(amount * rate, 100 + rate, mode) : rnd(amount * rate, 100, mode);
  }
  var MODES = ['floor', 'round', 'ceil'];
  function calc(rate, basis, amounts, stated){
    var total = 0, i, m, k, s, out = {total: 0, once: {}, perLine: {}, onceMatch: [], perLineMatch: []};
    for (i = 0; i < amounts.length; i++) total += amounts[i];
    out.total = total;
    for (i = 0; i < MODES.length; i++){
      m = MODES[i];
      out.once[m] = taxOf(total, rate, basis, m);
      s = 0;
      for (k = 0; k < amounts.length; k++) s += taxOf(amounts[k], rate, basis, m);
      out.perLine[m] = s;
      if (stated !== null && stated !== undefined){
        if (stated === out.once[m]) out.onceMatch.push(m);
        if (stated === s) out.perLineMatch.push(m);
      }
    }
    return out;
  }
  function norm(t){
    return String(t || '').replace(/[\uff10-\uff19]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xfee0); })
                         .replace(/[,\uff0c\u00a5\uffe5\s\u5186]/g, '');
  }
  function parseAmounts(text){
    var vals = [], bad = [], lines = String(text || '').split(/\r?\n/), i, t;
    for (i = 0; i < lines.length; i++){
      t = norm(lines[i]);
      if (t === '') continue;
      if (/^[0-9]{1,12}$/.test(t)) vals.push(parseInt(t, 10)); else bad.push(i + 1);
    }
    return {values: vals, badLines: bad};
  }
  function parseStated(text){
    var t = norm(text);
    if (t === '') return {value: null, bad: false};
    if (/^[0-9]{1,12}$/.test(t)) return {value: parseInt(t, 10), bad: false};
    return {value: null, bad: true};
  }
  var API = {calc: calc, parseAmounts: parseAmounts, parseStated: parseStated, taxOf: taxOf};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  var NAMES = {floor: '切り捨て', round: '四捨五入', ceil: '切り上げ'};
  var LABELS = {i1: '① 発行者の氏名又は名称と登録番号', i2: '② 取引年月日', i3: '③ 取引内容(軽減税率の対象ならその旨)',
                i4: '④ 税率ごとの合計額と適用税率', i5: '⑤ 税率ごとの消費税額等', i6: '⑥ 書類の交付を受ける事業者の氏名又は名称'};
  var IDS = ['i1', 'i2', 'i3', 'i4', 'i5', 'i6'];
  function $(id){ return document.getElementById(id); }
  function yen(n){ return n.toLocaleString('ja-JP') + ' 円'; }
  function names(a){ return a.map(function(x){ return NAMES[x]; }).join('・'); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }

  function checkItems(){
    var out = $('ic-items-out'), miss = IDS.filter(function(k){ return !$(k).checked; });
    out.textContent = '';
    if (miss.length === 0){
      out.appendChild(el('p', '6 項目すべてに「入れた」の印を付けました。記載の中身(登録番号の桁、税率ごとの区分、金額)が合っているかは、下の計算欄と国税庁の記載で確かめてください。', 'ic-ok'));
      return;
    }
    out.appendChild(el('p', '欠けている項目: ' + miss.length + ' 件', 'ic-ng'));
    var ul = document.createElement('ul');
    miss.forEach(function(k){ ul.appendChild(el('li', LABELS[k])); });
    out.appendChild(ul);
    if (miss.length === 1 && miss[0] === 'i6'){
      out.appendChild(el('p', '⑥は、小売業・飲食店業・タクシー業などが出す適格簡易請求書では不要です(国税庁 問58)。'));
    }
    if (miss.indexOf('i1') >= 0){
      out.appendChild(el('p', '登録番号を記載しない請求書は、適格請求書ではなく区分記載請求書等として取り扱われると国税庁の Q&A(問54)は説明しています。'));
    }
  }

  function checkTax(){
    var out = $('ic-tax-out'), basis = $('ic-basis').value, any = false;
    out.textContent = '';
    [10, 8].forEach(function(rate){
      var a = parseAmounts($('ic-amt' + rate).value), s = parseStated($('ic-tax' + rate).value);
      var box = document.createElement('div');
      box.appendChild(el('h4', rate + '% 対象'));
      out.appendChild(box);
      if (a.badLines.length){ box.appendChild(el('p', '数字として読めない行があります(' + a.badLines.join('・') + ' 行目)。整数の金額だけを 1 行に 1 つ入れてください。', 'ic-ng')); return; }
      if (s.bad){ box.appendChild(el('p', '請求書に書いた消費税額は整数で入れてください。', 'ic-ng')); return; }
      if (a.values.length === 0){ box.appendChild(el('p', '(金額の入力なし)', 'm')); return; }
      any = true;
      var r = calc(rate, basis, a.values, s.value);
      box.appendChild(el('p', (basis === 'incl' ? '税込' : '税抜') + 'の対価の合計: ' + yen(r.total) + '(' + a.values.length + ' 行)'));
      var ul = document.createElement('ul');
      MODES.forEach(function(m){
        var t = '税率ごとに 1 回の端数処理(' + NAMES[m] + '): ' + yen(r.once[m]);
        if (a.values.length > 1) t += ' / 行ごとに端数処理して足した場合: ' + yen(r.perLine[m]);
        ul.appendChild(el('li', t));
      });
      box.appendChild(ul);
      if (s.value !== null){
        if (r.onceMatch.length) box.appendChild(el('p', '書かれた消費税額 ' + yen(s.value) + ' は、税率ごとに 1 回の端数処理(' + names(r.onceMatch) + ')の結果と一致します。', 'ic-ok'));
        else if (r.perLineMatch.length) box.appendChild(el('p', '書かれた消費税額 ' + yen(s.value) + ' は、1 回の端数処理とは一致せず、行ごとに端数処理して足した結果(' + names(r.perLineMatch) + ')と一致します。国税庁の Q&A(問57)は、商品ごとに端数処理して合計する方法は認められないと説明しています。', 'ic-ng'));
        else box.appendChild(el('p', '書かれた消費税額 ' + yen(s.value) + ' は、3 通りの端数処理のどれの 1 回の結果とも一致しません。対価の合計・税率・税抜か税込かを見直してください。', 'ic-ng'));
      }
    });
    if (!any) out.appendChild(el('p', '金額を入れると計算します。', 'm'));
  }
  function bind(){
    IDS.forEach(function(id){ $(id).addEventListener('change', checkItems); });
    ['ic-basis', 'ic-amt10', 'ic-amt8', 'ic-tax10', 'ic-tax8'].forEach(function(id){ $(id).addEventListener('input', checkTax); $(id).addEventListener('change', checkTax); });
    checkItems(); checkTax();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html(NTA_6625, NTA_QA54, CHECKED):
    boxes = "\n".join(f'<label style="display:block"><input type="checkbox" id="{i}"> {html.escape(t)}</label>' for i, t in ITEMS)

    def area(rate):
        return (f'<div><label for="ic-amt{rate}"><b>{rate}% 対象の対価</b>(1 行に 1 つ、円の整数)</label><br>'
                f'<textarea id="ic-amt{rate}" rows="4" style="width:100%;max-width:26em" inputmode="numeric"></textarea><br>'
                f'<label for="ic-tax{rate}">請求書に書いた {rate}% の消費税額(任意)</label> <input id="ic-tax{rate}" inputmode="numeric" size="10"></div>')
    return f"""<h2 id="check">入力して確かめる(ブラウザの中だけで動きます)</h2>
<style>.ic-ok{{color:#0a6b2d;font-weight:bold}}.ic-ng{{color:#a40000;font-weight:bold}}#ic fieldset{{margin:1em 0}}#ic textarea,#ic input,#ic select{{font:inherit}}</style>
<div id="ic">
<p>手元の請求書に当てはめて、欠けを確かめます。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。確認日は {CHECKED}。</p>
<fieldset><legend>1. 請求書に入っている項目に印を付ける</legend>
{boxes}
<div id="ic-items-out" aria-live="polite"></div></fieldset>
<fieldset><legend>2. 税率ごとの消費税額を計算する</legend>
<p><label for="ic-basis">対価の金額は</label> <select id="ic-basis"><option value="excl">税抜の金額</option><option value="incl">税込の金額</option></select>
(1 行が 1 つの品目・明細の金額。8% は軽減税率の対象)</p>
{area(10)}
{area(8)}
<div id="ic-tax-out" aria-live="polite"></div></fieldset>
<noscript><p class="ic-ng">この欄の計算には JavaScript が必要です。</p></noscript>
<h3>計算のしかた(整数だけで計算)</h3>
<ul>
<li>税率ごとに対価を合計し、その合計から消費税額を 1 回だけ計算して端数処理します。税抜なら 合計 × 税率、税込なら 合計 × 10/110(8% は 8/108)。</li>
<li>端数処理(切り捨て・切り上げ・四捨五入)は、国税庁の Q&amp;A(問57)で、どれにするかは任意とされています。そのため 3 通りを並べ、書かれた消費税額がどれに合うかを示します。</li>
<li>「行ごとに端数処理して足した場合」は、商品ごとに端数処理する方法の参考値です。国税庁は、この方法で合計して記載することは認められないと説明しています(問57)。</li>
</ul>
<p class="m">出典: <a href="{NTA_6625}" rel="nofollow noopener">国税庁 タックスアンサー No.6625</a>、<a href="{NTA_QA54}" rel="nofollow noopener">同 インボイス制度の Q&amp;A 問54〜58(PDF)</a>。この欄は入力の整合を見るだけの道具で、税務の助言ではありません。請求書が適格請求書の要件を満たすかどうか・特例の適用は、国税庁の窓口・税理士に確認してください。結果を保証するものではありません。</p>
</div>
<script>{JS}</script>"""


def pro_block():
    """pro.json の pro_url(環境変数 PRO_URL が優先)が空なら空文字(出力は区画なしと同一)。道具ページの区画(feat/acquisition-4)と同じ設定を読む。"""
    p = ROOT / "pro.json"
    cfg = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    url = (os.environ.get("PRO_URL") or cfg.get("pro_url") or "").strip()
    name = cfg.get("pro_name") or "Pro 版(有料)"
    if not url:
        return ""
    if not url.startswith("https://"):
        raise SystemExit("BUILD FAIL: pro_url は https:// で始まる URL にする")
    e = html.escape
    return (f'<section id="pro" class="pr"><h2>運営者の有料版のご案内(自社商品の広告)</h2>'
            f'<p>この無料のチェックは、このサイトの運営者が作った有料版 <a href="{e(url)}" rel="noopener">{e(name)}</a> の無料版です。'
            f'有料版の内容・価格は販売ページで確認してください。無料のチェックは今までどおり使えます。</p></section>')
