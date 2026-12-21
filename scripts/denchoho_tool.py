"""denchoho-filename.html のファイル名の入力式判定(t_45cbba44)。依存なし。ページ内の JS だけ(外部読み込み・送信・保存・追跡なし)。
仕様と検算の正本は ai-revenue の prototypes/denchoho-filename(SPEC.md・REPORT.md・verify.py)。表(Excel・ods)の「ファイル名」シートと同じ定めを、
貼り付けたファイル名を「日付_取引先_金額[_書類の種類][.拡張子]」の順(表が出力する順序)に分けて当てはめる。SPEC に無い判定は足さない。
基準実装は prototypes/denchoho-filename/verify.py の expected_row(ai-revenue の ops/tests/test_denchoho_calc.py が呼ぶ)。

使う定め(国税庁「電子帳簿保存法一問一答【電子取引関係】」Ⅱ 適用要件 で確認できる範囲だけ):
  問48 検索の要件 = 取引年月日その他の日付・取引金額・取引先で検索できること。問49 ファイル名に 3 項目を含め統一した順序で入力する方法(例 20210131_㈱霞商店_110000)。
  日付は和暦・西暦どちらでもよいが統一。問56 金額のない書類は空欄または 0 円。
  ファイル名の長さ・使えない文字(\\ / : * ? " < > | とタブ・改行)は Windows・Mac の一般的な制約にもとづく表の目安で、法令の要件ではない。
判定: 誤りの内容があれば「印あり」(0)、注意があれば「注意あり」(1)、なければ「問題なし」(2)。
"""
import html

JS = r"""
(function(root){
  'use strict';
  var MAXLINES = 500;
  var LABELS = ['0 誤りあり', '1 注意あり', '2 問題なし'];
  var DSEP = '-\uff0d\u2010\u2011\u2013\u2014\u2212\u30fc\uff70.\uff0e\uff0f\u5e74\u6708';
  var ADEL = ',\uff0c\u5186\u00a5\uffe5 \u3000';
  var BAD = '\\/:*?"<>|\t\n\r';
  function half(s){
    var o = '', i, cc;
    for (i = 0; i < s.length; i++){
      cc = s.charCodeAt(i);
      o += (cc >= 0xff10 && cc <= 0xff19) ? String.fromCharCode(cc - 0xfee0) : s.charAt(i);
    }
    return o;
  }
  function allDigits(s){ return /^[0-9]+$/.test(s); }
  function dateInfo(a){
    var t, g = '', h = '', d = '', p, rest, q, i, c, y, m, dd, dim;
    if (a === '') return {st: '空', norm: ''};
    t = half(a).replace(/\u65e5/g, '').replace(/\u3000/g, '').replace(/ /g, '');
    for (i = 0, c = ''; i < t.length; i++) c += (DSEP.indexOf(t.charAt(i)) >= 0) ? '/' : t.charAt(i);
    t = c;
    if (t.indexOf('/') >= 0){
      p = t.indexOf('/'); g = t.slice(0, p); rest = t.slice(p + 1);
      if (rest.indexOf('/') >= 0){ q = rest.indexOf('/'); h = rest.slice(0, q); d = rest.slice(q + 1); }
    } else if (t.length === 8){ g = t.slice(0, 4); h = t.slice(4, 6); d = t.slice(6); }
    if (g && h && d && g.length === 4 && h.length <= 2 && d.length <= 2 && allDigits(g + h + d)){
      y = +g; m = +h; dd = +d;
      dim = [31, ((y % 4 === 0 && y % 100 !== 0) || y % 400 === 0) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
      if (y >= 1990 && y <= 2100 && m >= 1 && m <= 12 && dd >= 1 && dd <= dim)
        return {st: 'OK', norm: g + (m < 10 ? '0' : '') + m + (dd < 10 ? '0' : '') + dd};
      return {st: '存在しない日付', norm: ''};
    }
    return {st: '形式が違う', norm: ''};
  }
  function trim(s){
    s = s.replace(/\u3000/g, ' ').replace(/[\u0000-\u001f]/g, '').replace(/ +/g, ' ');
    return s.replace(/^ +| +$/g, '');
  }
  function badCount(s){
    var n = 0, i;
    for (i = 0; i < s.length; i++) if (BAD.indexOf(s.charAt(i)) >= 0) n++;
    return n;
  }
  function splitName(line){
    var s = String(line).replace(/^[ \u3000]+|[ \u3000]+$/g, ''), cut = Math.max(s.lastIndexOf('/'), s.lastIndexOf('\\')), slash = cut >= 0, dot, tail, ext = '';
    if (slash) s = s.slice(cut + 1);
    dot = s.lastIndexOf('.');
    if (dot > 0){
      tail = s.slice(dot + 1);
      if (/^[A-Za-z0-9]{1,5}$/.test(tail) && /[A-Za-z]/.test(tail)){ ext = tail; s = s.slice(0, dot); }
    }
    return {base: s, ext: ext, slash: slash};
  }
  function checkLine(line){
    var sp = splitName(line), parts = sp.base.split('_'), n = parts.length, errors = [], notes = [], fixes = [], r;
    var rawDate = parts[0], rawVendor = '', rawAmount = '', rawDoc = '', dt, vendor, doc, L, U = '', S = '', ext, cand, len, code, i;
    var res = {code: 0, label: LABELS[0], base: sp.base, ext: sp.ext, date: {st: '判定できない', norm: ''}, amount: {st: '判定できない', norm: ''},
               vendor: {st: '判定できない', norm: ''}, doc: '', errors: errors, notes: notes, fixes: fixes, cand: '', struct: false};
    if (sp.slash) notes.push('ファイル名にフォルダの区切りがある(最後の区切りより後ろだけを判定した)');
    if (n === 1 || n >= 5){
      res.struct = true;
      errors.push('この表の順序(日付_取引先_金額[_書類の種類])に分けられない(_ で区切った項目が ' + n + ' 個。取引先名などに _ があると区切りと紛れる)');
      return res;
    }
    rawVendor = parts[1]; rawAmount = n >= 3 ? parts[2] : ''; rawDoc = n >= 4 ? parts[3] : '';
    dt = dateInfo(rawDate);
    L = half(rawAmount); r = '';
    for (i = 0; i < L.length; i++) if (ADEL.indexOf(L.charAt(i)) < 0) r += L.charAt(i);
    L = r;
    if (L !== '' && L.length <= 12 && allDigits(L)) U = String(parseInt(L, 10));
    vendor = trim(rawVendor.replace(/\u3000/g, ' '));
    doc = trim(rawDoc.replace(/\u3000/g, ' '));
    S = dt.norm;
    ext = sp.ext || 'pdf';
    cand = S + '_' + vendor + '_' + U + (doc !== '' ? '_' + doc : '') + '.' + ext;
    len = cand.length;
    if (dt.st === '空') errors.push('取引日が空');
    if (dt.st === '形式が違う') errors.push('取引日が日付の形式でない(例 2026/12/20、20261220、2026年12月20日)');
    if (dt.st === '存在しない日付') errors.push('取引日が存在しない日付、または 1990〜2100 年の範囲外');
    if (vendor === '') errors.push('取引先が空');
    if (badCount(rawVendor) > 0) errors.push('取引先にファイル名に使えない文字がある(\\ / : * ? " < > |、タブ、改行)');
    if (U === '') errors.push(L === '' ? '金額が空(金額のない書類は 0 と入力)' : '金額が 0 以上の整数でない(小数・マイナス・文字・13 桁以上)');
    if (badCount(rawDoc) > 0) errors.push('書類の種類にファイル名に使えない文字がある');
    if (len > 255) errors.push('ファイル名が 255 文字を超える');
    if (len > 100 && len <= 255) notes.push('ファイル名が 100 文字を超える(保存先のフォルダ名を足した全体の長さに注意)');
    if (S !== '' && rawDate !== S) fixes.push('日付を 8 桁にそろえた');
    if (U !== '' && rawAmount !== U) fixes.push('金額の , や円・全角を直した');
    if (vendor !== '' && rawVendor !== vendor) fixes.push('取引先の空白を整えた');
    if (doc !== '' && rawDoc !== doc) fixes.push('書類の種類の空白を整えた');
    code = errors.length ? 0 : (notes.length ? 1 : 2);
    res.code = code; res.label = LABELS[code];
    res.date = {st: dt.st, norm: S};
    res.amount = {st: U !== '' ? 'OK' : (L === '' ? '空' : '整数でない'), norm: U};
    res.vendor = {st: vendor !== '' ? 'OK' : '空', norm: vendor};
    res.doc = doc;
    res.cand = errors.length ? '' : cand;
    res.candAll = cand;
    res.dupKey = (S !== '' && U !== '' && vendor !== '') ? cand.toLowerCase() : '';
    return res;
  }
  function checkText(text){
    var lines = String(text || '').split(/\r\n|\r|\n/), out = [], cnt = {}, i, r, k;
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000]/g, '') === '') continue;
      if (out.length >= MAXLINES) break;
      out.push(checkLine(lines[i]));
    }
    for (i = 0; i < out.length; i++){ k = out[i].dupKey; if (k) cnt[k] = (cnt[k] || 0) + 1; }
    for (i = 0; i < out.length; i++){
      r = out[i]; k = r.dupKey;
      if (k && cnt[k] > 1){
        r.notes.push('同じ名前の行が複数ある(連番などで区別する)');
        if (r.code === 2){ r.code = 1; r.label = LABELS[1]; }
      }
    }
    return out;
  }
  var API = {checkLine: checkLine, checkText: checkText, LABELS: LABELS};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function reading(r){
    if (r.struct) return '日付・取引先・金額: 読み取れません(この表の順序に分けられないため)';
    return '日付: ' + (r.date.st === 'OK' ? r.date.norm + '(読めた)' : r.date.st) +
      ' / 取引先: ' + (r.vendor.st === 'OK' ? r.vendor.norm + '(読めた)' : r.vendor.st) +
      ' / 金額: ' + (r.amount.st === 'OK' ? r.amount.norm + '(読めた)' : r.amount.st);
  }
  function run(){
    var raw = $('in-text').value, lines = String(raw || '').split(/\r\n|\r|\n/), out = $('in-out'), i, n = 0, over = false, rs, r, ul, li, cnt = [0, 0, 0], orig = [], j = 0, nm, mark;
    out.textContent = '';
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000]/g, '') === '') continue;
      if (orig.length >= MAXLINES){ over = true; break; }
      orig.push(lines[i]);
    }
    if (orig.length === 0){ out.appendChild(el('p', 'ファイル名を入れると、その場で判定が出ます(1 行に 1 つ。複数は改行して貼り付けます)。', 'm')); return; }
    rs = checkText(orig.join('\n'));
    ul = document.createElement('ul');
    for (j = 0; j < rs.length; j++){
      r = rs[j]; n++; cnt[r.code]++;
      nm = orig[j].replace(/^[ \u3000]+|[ \u3000]+$/g, '');
      mark = r.code === 2 ? 'OK(問題なし)' : r.code === 1 ? '注意あり' : '印あり(誤り)';
      li = document.createElement('li');
      li.appendChild(el('span', n + ' 行目: ' + (nm.length > 60 ? nm.slice(0, 60) + '…' : nm) + ' → ', ''));
      li.appendChild(el('b', mark, r.code === 2 ? 'in-ok' : r.code === 1 ? 'in-wn' : 'in-ng'));
      li.appendChild(el('div', reading(r), 'm'));
      if (r.errors.length) li.appendChild(el('div', '印の理由: ' + r.errors.join(' / '), 'm in-ng'));
      if (r.notes.length) li.appendChild(el('div', '注意: ' + r.notes.join(' / '), 'm'));
      if (r.fixes.length) li.appendChild(el('div', '表で直す点: ' + r.fixes.join(' / '), 'm'));
      if (r.cand) li.appendChild(el('div', '表が出す名前: ' + r.cand, 'm'));
      ul.appendChild(li);
    }
    out.appendChild(el('p', n + ' 件: 問題なし ' + cnt[2] + '・注意あり ' + cnt[1] + '・印あり ' + cnt[0] + (over ? '(' + MAXLINES + ' 行までを判定しました)' : ''), 'in-sum'));
    out.appendChild(ul);
  }
  function bind(){ $('in-text').addEventListener('input', run); run(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html(NTA_QA, CHECKED):
    e = html.escape
    return f"""<h2 id="nyuryoku">ファイル名を貼ってその場で検査する</h2>
<style>.in-ok{{color:#0a6b2d}}.in-wn{{color:#8a5a00}}.in-ng{{color:#a40000}}#in label{{display:block;margin-top:.6em}}#in textarea{{font:inherit;width:100%;max-width:40em}}#in-out li{{margin-bottom:.6em}}</style>
<p>ファイル名を貼ると、<b>取引年月日・金額・取引先</b>が読み取れるか、形式に誤りがないかをその場で判定します。1 行に 1 つ、500 行まで。この表(下の Excel・ods)と同じ順序「日付_取引先_金額_書類の種類.拡張子」(書類の種類は省略可)に分けて読みます。例: <code>20210131_㈱霞商店_110000.pdf</code>(国税庁の例の形)。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。</p>
<div id="in">
<label for="in-text"><b>ファイル名</b>(1 行に 1 つ。フォルダ名は不要)</label>
<textarea id="in-text" rows="7" autocomplete="off" spellcheck="false" placeholder="20210131_㈱霞商店_110000.pdf"></textarea>
<div id="in-out" aria-live="polite"></div>
<noscript><p class="in-ng">この欄の判定には JavaScript が必要です。下の Excel・ods の表も使えます。</p></noscript>
</div>
<h3>この判定でわかること・わからないこと</h3>
<ul>
<li>読むのは、日付(2026/12/20・2026-12-20・20261220・2026年12月20日・全角を受け付け、実在の日付かを見ます。和暦は判定しません)、金額(「,」「円」「¥」・全角は直して 0 以上の整数か)、取引先(空でないか・使えない文字がないか)、ファイル名の長さ(255 文字超は印、100 文字超は注意)、同じ名前の重複です。</li>
<li><b>「この順序で読めない」は要件違反とは限りません。</b>国税庁の一問一答は、ファイル名に取引年月日その他の日付・取引金額・取引先を含め、<b>統一した順序</b>で入力することで検索の要件を満たすと考えられるとしています(問49。{_a(NTA_QA, "国税庁「電子帳簿保存法一問一答【電子取引関係】Ⅱ 適用要件」")}、確認日 {e(CHECKED)})。この欄は表の順序(日付・取引先・金額)だけを読むので、別の順序で統一している場合は「読み取れません」と出ます。</li>
<li>金額のない書類は、金額を空欄または 0 円とされています(問56)。この表と欄は空欄を印にするので、0 と入れてください。</li>
<li>長さ(255・100 文字)と使えない文字(\\ / : * ? " &lt; &gt; | とタブ・改行)は Windows・Mac の一般的な制約にもとづく目安で、国税庁の要件ではありません。ほかの要件(改ざん防止の措置など)、税込・税抜の扱い、基準期間の売上高 5,000 万円以下で検索要件が不要になる場合(問48・51・52)は判定しません。</li>
</ul>
<p>請求書の CSV の重複(二重請求の疑い)は、<a href="csv-dup-check.html#nyuryoku">重複請求チェック表の入力欄</a>で調べられます。</p>
<p class="m">この欄は出典の定めを当てはめるだけの道具で、税務の助言ではありません。個別の判断は税務署・税理士に確認してください。結果を保証するものではありません。</p>"""


def _a(url, label):
    return f'<a href="{html.escape(url)}" rel="nofollow noopener">{label}</a>'


def script():
    return f"<script>{JS}</script>"
