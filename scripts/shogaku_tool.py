"""tokurei.html の少額特例(税込 1 万円未満の課税仕入れの帳簿のみ保存)の入力式判定(t_3c365a4f)。依存なし。
ページ内の JS だけ(外部読み込み・追跡なし)。基準実装は ai-revenue の ops/tests/test_shogaku_tool.py の Python。

国税庁 タックスアンサー No.6496 で確認した要件だけを使う(確認日 2026-12-21):
  基準期間の課税売上高が 1 億円以下 または 特定期間の課税売上高が 5,000 万円以下の事業者が、
  令和5年10月1日から令和11年9月30日までの間に行った課税仕入れで、その金額が税込 1 万円未満のもの。
  「税込 1 万円未満」は 1 回の取引の課税仕入れの全額(税込み)で判定(国税庁の概要パンフレット)。
確認できていない要件(帳簿の記載事項の細部、事業者の区分ごとの扱いなど)は判定に入れない。
計算は整数だけ。
"""
import html

START = "2023-10-01"  # 令和5年10月1日(この日を含む)
END = "2029-09-30"    # 令和11年9月30日(この日を含む)

JS = r"""
(function(root){
  'use strict';
  var START = '2023-10-01', END = '2029-09-30';
  var BASE_LIMIT = 100000000, SPEC_LIMIT = 50000000, AMOUNT_LIMIT = 10000;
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
  function parseDate(text){
    var t = String(text || '').replace(/[\uff10-\uff19]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xfee0); }).replace(/\s/g, '');
    var m, y, mo, d, dt;
    if (t === '') return {value: null, bad: false};
    m = /^([0-9]{4})[-\/.]([0-9]{1,2})[-\/.]([0-9]{1,2})$/.exec(t);
    if (!m) return {value: null, bad: true};
    y = parseInt(m[1], 10); mo = parseInt(m[2], 10); d = parseInt(m[3], 10);
    dt = new Date(Date.UTC(2000, mo - 1, d));
    dt.setUTCFullYear(y);
    if (mo < 1 || mo > 12 || d < 1 || dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d) return {value: null, bad: true};
    return {value: (m[1] + '-' + ('0' + mo).slice(-2) + '-' + ('0' + d).slice(-2)), bad: false};
  }
  // 各条件: 'ok'(満たす) / 'ng'(満たさない) / 'need'(入力が足りない) / 'bad'(入力が読めない)
  function judge(base, spec, date, amount){
    var sales, dstate, astate, status;
    if (base.bad || spec.bad) sales = 'bad';
    else if ((base.value !== null && base.value <= BASE_LIMIT) || (spec.value !== null && spec.value <= SPEC_LIMIT)) sales = 'ok';
    else if (base.value === null) sales = 'need';
    else sales = 'ng';
    if (date.bad) dstate = 'bad';
    else if (date.value === null) dstate = 'need';
    else dstate = (date.value >= START && date.value <= END) ? 'ok' : 'ng';
    if (amount.bad) astate = 'bad';
    else if (amount.value === null) astate = 'need';
    else astate = amount.value < AMOUNT_LIMIT ? 'ok' : 'ng';
    var st = [sales, dstate, astate];
    if (st.indexOf('bad') >= 0) status = 'bad';
    else if (st.indexOf('ng') >= 0) status = 'ng';
    else if (st.indexOf('need') >= 0) status = 'need';
    else status = 'ok';
    return {status: status, sales: sales, date: dstate, amount: astate,
            dateSide: (dstate === 'ng') ? (date.value < START ? 'before' : 'after') : ''};
  }
  function judgeText(b, s, d, a){ return judge(parseYen(b), parseYen(s), parseDate(d), parseYen(a)); }
  var API = {judge: judge, judgeText: judgeText, parseYen: parseYen, parseDate: parseDate};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function yen(n){ return n.toLocaleString('ja-JP') + ' 円'; }
  function run(){
    var out = $('sg-out'), b = parseYen($('sg-base').value), s = parseYen($('sg-spec').value), d = parseDate($('sg-date').value), a = parseYen($('sg-amt').value);
    var r = judge(b, s, d, a), ul = document.createElement('ul'), head;
    out.textContent = '';
    if (r.status === 'bad'){
      out.appendChild(el('p', '読めない入力があります。金額は円の整数(カンマ可)、取引日は 2026-04-01 の形で入れてください。', 'sg-ng'));
      return;
    }
    if (r.status === 'ok') head = el('p', '入力の範囲では、少額特例の要件(下の 3 つ)をすべて満たします。', 'sg-ok');
    else if (r.status === 'ng') head = el('p', '入力の範囲では、少額特例の対象外です。', 'sg-ng');
    else head = el('p', '入力が足りないため、まだ判定できません(足りない項目を下に示します)。', 'm');
    out.appendChild(head);
    // 1. 課税売上高
    if (r.sales === 'ok'){
      if (b.value !== null && b.value <= BASE_LIMIT) ul.appendChild(el('li', '① 基準期間の課税売上高 ' + yen(b.value) + ' は 1 億円以下です(ちょうど 1 億円も含みます)。', 'sg-ok'));
      else ul.appendChild(el('li', '① 特定期間の課税売上高 ' + yen(s.value) + ' は 5,000 万円以下です(ちょうど 5,000 万円も含みます)。', 'sg-ok'));
    } else if (r.sales === 'ng'){
      ul.appendChild(el('li', '① 基準期間の課税売上高 ' + yen(b.value) + ' は 1 億円を超えています' + (s.value === null ? '(特定期間の課税売上高が 5,000 万円以下なら、その欄に入れると判定が変わります)' : '。特定期間の課税売上高 ' + yen(s.value) + ' も 5,000 万円を超えています') + '。', 'sg-ng'));
    } else ul.appendChild(el('li', '① 基準期間の課税売上高を入れてください(特定期間の課税売上高が 5,000 万円以下なら、それだけでも要件を満たします)。', 'm'));
    // 2. 取引日
    if (r.date === 'ok') ul.appendChild(el('li', '② 取引日 ' + d.value + ' は、令和5年10月1日から令和11年9月30日までの間です(両端の日を含みます)。', 'sg-ok'));
    else if (r.date === 'ng') ul.appendChild(el('li', '② 取引日 ' + d.value + ' は、令和5年10月1日から令和11年9月30日までの間に入っていません(' + (r.dateSide === 'before' ? '令和5年10月1日より前' : '令和11年10月1日以後') + ')。', 'sg-ng'));
    else ul.appendChild(el('li', '② 取引日を入れてください。', 'm'));
    // 3. 金額
    if (r.amount === 'ok') ul.appendChild(el('li', '③ 税込の支払額 ' + yen(a.value) + ' は 1 万円未満です。', 'sg-ok'));
    else if (r.amount === 'ng') ul.appendChild(el('li', '③ 税込の支払額 ' + yen(a.value) + ' は 1 万円未満ではありません(ちょうど 10,000 円は対象外です)。', 'sg-ng'));
    else ul.appendChild(el('li', '③ 1 回の取引の税込の支払額を入れてください。', 'm'));
    out.appendChild(ul);
  }
  function bind(){
    ['sg-base', 'sg-spec', 'sg-date', 'sg-amt'].forEach(function(id){ $(id).addEventListener('input', run); $(id).addEventListener('change', run); });
    run();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html(NTA_6496, NTA_PAMPH, CHECKED):
    e = html.escape
    return f"""<h2 id="shogaku">少額特例(税込 1 万円未満の仕入れ)の対象かを入力して確かめる</h2>
<style>.sg-ok{{color:#0a6b2d;font-weight:bold}}.sg-ng{{color:#a40000;font-weight:bold}}#sg label{{display:block;margin-top:.6em}}#sg input{{font:inherit}}</style>
<p>少額特例は、一定規模以下の事業者が、税込 1 万円未満の課税仕入れについて、一定の事項を記載した帳簿のみの保存で仕入税額控除を受けられる経過措置です。国税庁の記載(確認日 {e(CHECKED)})で、次の 3 つがそろうことが要件です。</p>
<ul>
<li>① 基準期間の課税売上高が 1 億円以下、または、特定期間の課税売上高が 5,000 万円以下の事業者であること。</li>
<li>② 令和5年10月1日から令和11年9月30日までの間に行った課税仕入れであること(令和11年10月1日以後は、課税期間の途中でも適用なし)。</li>
<li>③ その金額が税込 1 万円未満であること。「税込 1 万円未満」は、1 回の取引の課税仕入れの全額(税込み)で判定します(国税庁)。</li>
</ul>
<div id="sg">
<p>当てはめて確かめます。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。</p>
<label for="sg-base"><b>基準期間の課税売上高</b>(円の整数。個人事業者は前々年、法人は原則として前々事業年度)</label>
<input id="sg-base" inputmode="numeric" size="16">
<label for="sg-spec">特定期間の課税売上高(任意。基準期間が 1 億円を超えるときの確認用)</label>
<input id="sg-spec" inputmode="numeric" size="16">
<label for="sg-date"><b>課税仕入れの取引日</b>(例: 2026-04-01)</label>
<input id="sg-date" type="date" min="2000-01-01" max="2099-12-31">
<label for="sg-amt"><b>1 回の取引の税込の支払額</b>(円の整数)</label>
<input id="sg-amt" inputmode="numeric" size="16">
<div id="sg-out" aria-live="polite"></div>
<noscript><p class="sg-ng">この欄の判定には JavaScript が必要です。</p></noscript>
</div>
<h3>境界の扱い</h3>
<ul>
<li>基準期間の課税売上高がちょうど 1 億円、特定期間の課税売上高がちょうど 5,000 万円の場合は「以下」なので要件を満たします。</li>
<li>税込の支払額は「未満」なので、9,999 円は対象、ちょうど 10,000 円は対象外です。円未満の端数は、このツールでは扱いません(円の整数で入れてください)。</li>
<li>取引日は、令和5年10月1日(2023-10-01)と令和11年9月30日(2029-09-30)のどちらの日も期間に含めて判定します。</li>
</ul>
<p class="m">出典: {_a(NTA_6496, "国税庁 タックスアンサー No.6496 仕入税額控除をするための帳簿及び請求書等の保存(令和8年4月1日現在法令等)")}、{_a(NTA_PAMPH, "国税庁 適格請求書等保存方式(インボイス制度)について(令和5年10月1日〜)(PDF)")}。帳簿に記載する事項、特定期間の定め方、2 回以上に分けた取引の扱いなどは、上の出典と国税庁のインボイス Q&amp;A(問111)で確認してください。この欄は要件との整合を見るだけの道具で、税務の助言ではありません。個別の取引の判断・特例の適用は、国税庁の窓口・税理士に確認してください。結果を保証するものではありません。</p>"""


def _a(url, label):
    return f'<a href="{url}" rel="nofollow noopener">{label}</a>'


def script():
    return f"<script>{JS}</script>"
