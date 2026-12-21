"""tokurei.html の「2割特例・3割特例・簡易課税・本則」の納付税額の入力式比較(t_c2e8e702)。依存なし。
ページ内の JS だけ(外部読み込み・送信・保存・追跡なし、innerHTML 不使用)。基準実装は ai-revenue の ops/tests/test_tokurei_hikaku.py の Python。

使う式は、このページに既にある国税庁の記載(確認日は guides.CHECKED)だけ:
  2 割特例 = 売上税額 × 20% / 3 割特例 = 売上税額 × 30%(令和9・10年分の個人事業者)
  簡易課税 = 売上税額 × (1 − みなし仕入率)(第1〜6種 90/80/70/60/50/40%)
  本則(一般課税)= 売上税額 − 利用者が入力した仕入の税額
計算は整数だけ。円未満は切り捨て(国税庁が示した金額ではない単純な計算)。使える方式の判定・届出の要否は計算に入れない。
"""
import html

RATES = {"1": 90, "2": 80, "3": 70, "4": 60, "5": 50, "6": 40}  # みなし仕入率(%)

JS = r"""
(function(root){
  'use strict';
  var DEEMED = {'1': 90, '2': 80, '3': 70, '4': 60, '5': 50, '6': 40};
  function norm(t){
    return String(t || '').replace(/[\uff10-\uff19]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xfee0); })
                         .replace(/[,\uff0c\u00a5\uffe5\s\u5186]/g, '');
  }
  function parseYen(text){
    var t = norm(text);
    if (t === '') return {value: null, bad: false};
    if (/^[0-9]{1,13}$/.test(t)) return {value: parseInt(t, 10), bad: false};
    return {value: null, bad: true};
  }
  function compare(sales, purchase, kind){
    var r, k, s, p, n2, n3, simple = null, hon = null, items, min = null, i;
    if (sales.bad || purchase.bad) return {status: 'bad'};
    if (sales.value === null) return {status: 'need'};
    s = sales.value; p = purchase.value;
    n2 = Math.floor(s * 2 / 10); n3 = Math.floor(s * 3 / 10);
    if (kind && DEEMED.hasOwnProperty(kind)) simple = s - Math.floor(s * DEEMED[kind] / 100);
    if (p !== null) hon = s - p;
    r = {status: 'ok', sales: s, purchase: p, kind: kind || '', n2: n2, n3: n3, simple: simple, honsoku: hon, diff: {}, lowest: []};
    items = [['n2', n2], ['n3', n3], ['simple', simple], ['honsoku', hon]];
    for (i = 0; i < items.length; i++){
      k = items[i][0];
      if (items[i][1] === null) continue;
      if (hon !== null) r.diff[k] = items[i][1] - hon;
      if (min === null || items[i][1] < min) min = items[i][1];
    }
    for (i = 0; i < items.length; i++) if (items[i][1] !== null && items[i][1] === min) r.lowest.push(items[i][0]);
    return r;
  }
  function compareText(s, p, kind){ return compare(parseYen(s), parseYen(p), kind); }
  var API = {compare: compare, compareText: compareText, parseYen: parseYen};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function cell(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function yen(n){ return (n < 0 ? '\u2212' + Math.abs(n).toLocaleString('ja-JP') : n.toLocaleString('ja-JP')) + ' 円'; }
  function sgn(n){ return n === 0 ? '±0 円' : (n > 0 ? '+' : '\u2212') + Math.abs(n).toLocaleString('ja-JP') + ' 円'; }
  var NAMES = {n2: '2 割特例', n3: '3 割特例', simple: '簡易課税', honsoku: '本則(一般課税)'};
  var ORDER = ['n2', 'n3', 'simple', 'honsoku'];
  function run(){
    var out = $('hk-out'), r = compare(parseYen($('hk-sales').value), parseYen($('hk-purchase').value), $('hk-kind').value);
    var tb, tr, i, k, note;
    out.textContent = '';
    if (r.status === 'bad'){ out.appendChild(cell('p', '読めない入力があります。金額は円の整数(カンマ可)で入れてください。', 'hk-ng')); return; }
    if (r.status === 'need'){ out.appendChild(cell('p', '売上の税額を入れると、4 つの方式の納付税額の計算結果を並べます。', 'm')); return; }
    tb = document.createElement('table');
    tr = document.createElement('tr');
    ['方式', '計算', '納付税額(計算)', '本則との差'].forEach(function(h){ tr.appendChild(cell('th', h)); });
    tb.appendChild(tr);
    for (i = 0; i < ORDER.length; i++){
      k = ORDER[i]; tr = document.createElement('tr');
      tr.appendChild(cell('td', NAMES[k]));
      if (k === 'n2') tr.appendChild(cell('td', yen(r.sales) + ' × 20%'));
      else if (k === 'n3') tr.appendChild(cell('td', yen(r.sales) + ' × 30%'));
      else if (k === 'simple') tr.appendChild(cell('td', r.simple === null ? '事業区分を選ぶと計算します' : yen(r.sales) + ' × (100% − ' + DEEMED[r.kind] + '%)'));
      else tr.appendChild(cell('td', r.honsoku === null ? '仕入の税額を入れると計算します' : yen(r.sales) + ' − ' + yen(r.purchase)));
      tr.appendChild(cell('td', r[k] === null ? '—' : yen(r[k]), r.lowest.indexOf(k) >= 0 ? 'hk-low' : ''));
      tr.appendChild(cell('td', (r[k] === null || r.honsoku === null || k === 'honsoku') ? '—' : sgn(r.diff[k])));
      tb.appendChild(tr);
    }
    out.appendChild(tb);
    note = r.lowest.map(function(x){ return NAMES[x]; }).join('・');
    out.appendChild(cell('p', '入力された方式のうち、計算結果が最も小さいのは ' + note + ' です(緑の太字)。計算上の比較で、その方式を使えるか・選ぶべきかを示すものではありません。', 'm'));
    if (r.honsoku !== null && r.honsoku < 0) out.appendChild(cell('p', '本則は仕入の税額が売上の税額を上回り、差引がマイナスの計算結果です(取扱いは国税庁・税理士に確認してください)。', 'm'));
  }
  function bind(){
    ['hk-sales', 'hk-purchase', 'hk-kind'].forEach(function(id){ $(id).addEventListener('input', run); $(id).addEventListener('change', run); });
    run();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html(CHECKED):
    e = html.escape
    opts = "".join(f'<option value="{k}">第{k}種事業({v}%)</option>' for k, v in RATES.items())
    return f"""<h2 id="hikaku">2 割特例・3 割特例・簡易課税・本則の納付税額を入力して並べる</h2>
<style>.hk-ng{{color:#a40000;font-weight:bold}}.hk-low{{font-weight:bold;background:#e8f5ea}}#hk label{{display:block;margin-top:.6em}}#hk input,#hk select{{font:inherit}}</style>
<p>このページに載せた国税庁の記載(確認日 {e(CHECKED)})の式を、入力した金額に当てはめて 4 つの方式の納付税額を並べます。</p>
<ul>
<li>2 割特例 = 売上の税額 × 20%</li>
<li>3 割特例 = 売上の税額 × 30%(令和9年分・令和10年分の個人事業者)</li>
<li>簡易課税 = 売上の税額 × (1 − みなし仕入率)(第1〜6種で 90%・80%・70%・60%・50%・40%)</li>
<li>本則(一般課税)= 売上の税額 − 仕入の税額(仕入の税額は入力した値をそのまま引きます)</li>
</ul>
<div id="hk">
<p>入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。円未満は切り捨てで、国税庁が示す金額ではない単純な計算です。</p>
<label for="hk-sales"><b>売上の税額</b>(円の整数。売上に係る消費税額)</label>
<input id="hk-sales" inputmode="numeric" size="16">
<label for="hk-kind">簡易課税の事業区分(簡易課税を比べるときに選びます)</label>
<select id="hk-kind"><option value="">選ばない</option>{opts}</select>
<label for="hk-purchase">仕入の税額(本則を比べるときに入れます。円の整数。仕入・経費に係る消費税額)</label>
<input id="hk-purchase" inputmode="numeric" size="16">
<div id="hk-out" aria-live="polite"></div>
<noscript><p class="hk-ng">この欄の計算には JavaScript が必要です。</p></noscript>
</div>
<p class="m">この欄は式に当てはめるだけの道具で、どの方式を選べるか(2 割特例・3 割特例・簡易課税の適用の可否、簡易課税の届出の要否、事業区分の判定、本則の仕入税額控除の要件)は判定しません。売上の税額・仕入の税額の出し方、地方消費税を含む納付額の内訳、売上げに係る対価の返還等がある場合などは計算に入れていません。税務の助言ではなく、結果を保証するものではありません。どの方式を使えるかは税務署・税理士に確認してください。</p>"""


def script():
    return f"<script>{JS}</script>"
