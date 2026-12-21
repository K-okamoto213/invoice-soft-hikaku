"""retention.html の保存期限の入力式計算(t_8ae095b7)。依存なし。ページ内の JS だけ(外部読み込み・送信・保存・追跡なし)。
基準実装は ai-revenue の ops/tests/test_retention_calc.py の Python。整数だけで計算する。

使う定め(2026-12-21 に国税庁のページで確認したものだけ):
  個人(青色・白色): 年数は国税庁「記帳や帳簿等保存・青色申告」の区分。数え始めは作成・受領(帳簿は閉鎖)の日の属する年の翌年 3 月 15 日の翌日
    (国税庁「帳簿の記帳のしかた」)。
  法人: 帳簿・書類を事業年度の確定申告書の提出期限の翌日から 7 年間、青色繰越欠損金が生じた事業年度は 10 年間(タックスアンサー No.5930)。
    確定申告書の提出期限は原則として事業年度終了の日の翌日から 2 か月以内(国税庁 手続案内 C1-1)。
  インボイス: 課税期間の末日の翌日から 2 か月を経過した日から 7 年間(タックスアンサー No.6625)。
計算に載せないもの: 申告期限が土日祝日等の場合の翌日繰り下げ(祝日の判定を持たない)、申告期限の延長、災害損失金額による 10 年、
  月末でない事業年度末・課税期間末(月の数え方を出典で確認できない)、帳簿と請求書等の 6・7 年目の片方保存。
月末の日だけを受け付けるため、法人・インボイスの起算日は必ず月の 1 日になり、うるう日の影響を受けない。
"""
import html

JS = r"""
(function(root){
  'use strict';
  var YMIN = 1900, YMAX = 2200;
  var KINDS = {
    ao7:   {group: 'ind', years: 7},
    ao5c:  {group: 'ind', years: 5},
    ao5d:  {group: 'ind', years: 5},
    sh7:   {group: 'ind', years: 7},
    sh5:   {group: 'ind', years: 5},
    corp:  {group: 'corp'},
    inv:   {group: 'inv', years: 7}
  };
  function normDigits(t){
    return String(t || '').replace(/[\uff10-\uff19]/g, function(c){ return String.fromCharCode(c.charCodeAt(0) - 0xfee0); }).replace(/\s/g, '');
  }
  function pad(n, w){ var s = String(n); while (s.length < w) s = '0' + s; return s; }
  function iso(y, m, d){ return pad(y, 4) + '-' + pad(m, 2) + '-' + pad(d, 2); }
  function isLeap(y){ return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0; }
  function lastDay(y, m){ return [31, isLeap(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]; }
  function parseDate(text){
    var t = normDigits(text), m, y, mo, d;
    if (t === '') return {value: null, bad: false};
    m = /^([0-9]{4})[-\/.]([0-9]{1,2})[-\/.]([0-9]{1,2})$/.exec(t);
    if (!m) return {value: null, bad: true};
    y = parseInt(m[1], 10); mo = parseInt(m[2], 10); d = parseInt(m[3], 10);
    if (y < YMIN || y > YMAX || mo < 1 || mo > 12 || d < 1 || d > lastDay(y, mo)) return {value: null, bad: true};
    return {value: {y: y, m: mo, d: d, iso: iso(y, mo, d)}, bad: false};
  }
  function ym(idx){ return {y: Math.floor(idx / 12), m: (idx % 12) + 1}; }
  // 起算日(月の 1 日)から n 年間の最後の日 = n 年後の前の月の末日
  function endOfYears(sy, sm, n){
    var p = ym((sy + n) * 12 + (sm - 1) - 1);
    return iso(p.y, p.m, lastDay(p.y, p.m));
  }
  function calc(kind, dt, loss){
    var k = KINDS[kind], n, s, dl, p;
    if (!k) return {status: 'need'};
    if (dt.bad) return {status: 'bad'};
    if (dt.value === null) return {status: 'need'};
    var y = dt.value.y, m = dt.value.m, d = dt.value.d;
    if (k.group === 'ind'){
      n = k.years;
      return {status: 'ok', group: 'ind', years: n, start: iso(y + 1, 3, 16), expiry: iso(y + 1 + n, 3, 15), year: y};
    }
    if (d !== lastDay(y, m)) return {status: 'unsupported', group: k.group};
    if (k.group === 'corp'){
      if (loss !== 'yes' && loss !== 'no') return {status: 'need'};
      n = (loss === 'yes') ? 10 : 7;
      p = ym(y * 12 + (m - 1) + 2);
      dl = iso(p.y, p.m, lastDay(p.y, p.m));
      s = ym(y * 12 + (m - 1) + 3);
      return {status: 'ok', group: 'corp', years: n, deadline: dl, start: iso(s.y, s.m, 1), expiry: endOfYears(s.y, s.m, n)};
    }
    s = ym(y * 12 + (m - 1) + 2);
    return {status: 'ok', group: 'inv', years: 7, start: iso(s.y, s.m, 1), expiry: endOfYears(s.y, s.m, 7)};
  }
  function calcText(kind, dateText, loss){ return calc(kind, parseDate(dateText), loss); }
  var API = {calc: calc, calcText: calcText, parseDate: parseDate};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function jp(s){ var a = s.split('-'); return a[0] + '年' + parseInt(a[1], 10) + '月' + parseInt(a[2], 10) + '日'; }
  var HELP = {
    ao7: '帳簿・決算関係書類・現金預金取引等関係書類は 7 年(国税庁)。数え始めは、帳簿は閉鎖の日、書類は作成又は受領の日の属する年の翌年 3 月 15 日の翌日です。',
    ao5c: '現金預金取引等関係書類のうち、前々年分の事業所得・不動産所得が 300 万円以下の方は 5 年(国税庁)。',
    ao5d: 'その他の書類(請求書・見積書・契約書・納品書など)は 5 年(国税庁)。',
    sh7: '収入金額や必要経費を記載した帳簿(法定帳簿)は 7 年(国税庁)。',
    sh5: '任意帳簿・棚卸表その他の書類・請求書や領収書などの書類は 5 年(国税庁)。',
    corp: '法人の帳簿・書類は、事業年度の確定申告書の提出期限の翌日から 7 年間。青色申告書を提出した事業年度で青色繰越欠損金が生じた事業年度は 10 年間(国税庁 No.5930)。',
    inv: '消費税のインボイス(仕入税額控除の請求書等・適格請求書の写し)は、課税期間の末日の翌日から 2 か月を経過した日から 7 年間(国税庁 No.6625)。'
  };
  function run(){
    var kind = $('rt-kind').value, loss = $('rt-loss').value, g = (KINDS[kind] || {}).group;
    var out = $('rt-out'), r, ul, dtext = $('rt-date').value;
    $('rt-lossrow').style.display = (g === 'corp') ? 'block' : 'none';
    $('rt-help').textContent = HELP[kind] || '';
    out.textContent = '';
    r = calcText(kind, dtext, loss);
    if (r.status === 'bad'){ out.appendChild(el('p', '日付を読めません。2026-03-31 の形で、実在する日を入れてください(1900〜2200 年)。', 'rt-ng')); return; }
    if (r.status === 'need'){ out.appendChild(el('p', (g === 'corp' && dtext.trim() !== '') ? '欠損金の有無を選んでください。' : '区分と日付を入れると、保存期限の日付が出ます。', 'm')); return; }
    if (r.status === 'unsupported'){
      out.appendChild(el('p', (g === 'corp' ? '事業年度の末日' : '課税期間の末日') + 'が月末ではないため、このツールでは計算しません(月の数え方を国税庁のページで確認できていないため)。国税庁の出典と税務署・税理士に確認してください。', 'rt-ng'));
      return;
    }
    out.appendChild(el('p', '入力の範囲では、保存期限は ' + jp(r.expiry) + ' までです(' + r.years + ' 年間)。', 'rt-ok'));
    ul = document.createElement('ul');
    if (r.group === 'ind'){
      ul.appendChild(el('li', '数え始め: ' + r.year + ' 年の日付なので、その翌年 3 月 15 日の翌日 = ' + jp(r.start) + ' から ' + r.years + ' 年間。'));
    } else if (r.group === 'corp'){
      ul.appendChild(el('li', '確定申告書の提出期限(原則 = 事業年度終了の日の翌日から 2 か月以内): ' + jp(r.deadline) + '。その翌日 = ' + jp(r.start) + ' から ' + r.years + ' 年間。'));
      ul.appendChild(el('li', r.years === 10 ? '欠損金「あり」: 青色繰越欠損金が生じた事業年度は 10 年間。' : '欠損金「なし」: 7 年間。'));
    } else {
      ul.appendChild(el('li', '課税期間の末日の翌日から 2 か月を経過した日 = ' + jp(r.start) + ' から 7 年間。'));
    }
    ul.appendChild(el('li', '保存期限日は、数え始めの日から ' + r.years + ' 年後の前日です。'));
    out.appendChild(ul);
  }
  function bind(){
    ['rt-kind', 'rt-date', 'rt-loss'].forEach(function(id){ $(id).addEventListener('input', run); $(id).addEventListener('change', run); });
    run();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def _a(url, label):
    return f'<a href="{url}" rel="nofollow noopener">{label}</a>'


def tool_html(NTA_KURASHI, NTA_KICHOU, NTA_5930, NTA_6625, NTA_C11, CHECKED):
    e = html.escape
    return f"""<h2 id="kigen">保存期限の日付を入力して計算する</h2>
<style>.rt-ok{{color:#0a6b2d;font-weight:bold}}.rt-ng{{color:#a40000;font-weight:bold}}#rt label{{display:block;margin-top:.6em}}#rt input,#rt select{{font:inherit}}</style>
<p>区分と日付を入れると、国税庁の記載(確認日 {e(CHECKED)})に基づいて、数え始めの日と保存期限日を出します。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。</p>
<div id="rt">
<label for="rt-kind"><b>区分と書類の種類</b></label>
<select id="rt-kind">
<option value="ao7">個人 青色申告: 帳簿・決算関係書類・現金預金取引等関係書類(7 年)</option>
<option value="ao5c">個人 青色申告: 現金預金取引等関係書類(前々年分の所得 300 万円以下・5 年)</option>
<option value="ao5d">個人 青色申告: その他の書類(請求書・見積書など・5 年)</option>
<option value="sh7">個人 白色申告: 法定帳簿(7 年)</option>
<option value="sh5">個人 白色申告: 任意帳簿・棚卸表・請求書や領収書など(5 年)</option>
<option value="corp">法人: 帳簿・書類(7 年、欠損金があれば 10 年)</option>
<option value="inv">消費税のインボイス(仕入税額控除の請求書等・適格請求書の写し・7 年)</option>
</select>
<p id="rt-help" class="m"></p>
<label for="rt-date"><b>日付</b>(個人: 書類を作成又は受領した日・帳簿を閉鎖した日。法人: 事業年度の末日。インボイス: 課税期間の末日。法人とインボイスは月末の日だけ計算します)</label>
<input id="rt-date" type="date" min="1900-01-01" max="2200-12-31">
<div id="rt-lossrow" style="display:none"><label for="rt-loss"><b>欠損金の有無</b>(法人。その事業年度に、青色申告書を提出して青色繰越欠損金が生じたか)</label>
<select id="rt-loss"><option value="">選んでください</option><option value="no">なし(7 年)</option><option value="yes">あり(10 年)</option></select></div>
<div id="rt-out" aria-live="polite"></div>
<noscript><p class="rt-ng">この欄の計算には JavaScript が必要です。</p></noscript>
</div>
<h3>この計算に入れていないもの</h3>
<ul>
<li>申告期限が土曜日・日曜日・祝日等に当たる場合はその翌日が期限になります(国税庁)。祝日等の判定を持たないため、このツールは休日の繰り下げを計算に入れていません。実際の起算日が数日後ろにずれる場合があるので、期限日の間際は国税庁の出典で確認してください。</li>
<li>法人の申告期限の延長の特例、青色申告書を提出しなかった事業年度の災害損失金額による 10 年、通算制度など、上の区分に当てはまらない例外は計算に入れていません。「出典で確認」してください。</li>
<li>月末でない事業年度の末日・課税期間の末日は、月の数え方を出典で確認できないため計算しません。インボイスの「2 か月を経過した日」は、月末の課税期間末日の翌日(翌月 1 日)から 2 か月後の月の 1 日として数えています(国税庁のページに日付の数え方の例示はありません)。</li>
<li>インボイスの 6 年目・7 年目に帳簿か請求書等の一方だけを保存すればよい扱いは、日付の計算には入れていません(上の説明を参照)。</li>
</ul>
<p class="m">出典: {_a(NTA_KURASHI, "国税庁 記帳や帳簿等保存・青色申告")}、{_a(NTA_KICHOU, "国税庁 帳簿の記帳のしかた(事業所得者用)")}、{_a(NTA_5930, "タックスアンサー No.5930")}、{_a(NTA_6625, "No.6625")}、{_a(NTA_C11, "国税庁 法人税の申告(手続案内 C1-1)")}。この欄は出典の定めを日付に当てはめるだけの道具で、税務の助言ではありません。個別の判断は税務署・税理士に確認してください。結果を保証するものではありません。</p>"""


def script():
    return f"<script>{JS}</script>"
