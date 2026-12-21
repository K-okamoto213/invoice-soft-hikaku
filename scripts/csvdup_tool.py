"""csv-dup-check.html の CSV 貼り付けによる重複行の入力式判定(t_11706afe)。依存なし。ページ内の JS だけ(外部読み込み・送信・保存・追跡なし)。
仕様と検算の正本は ai-revenue の prototypes/csv-dup-check(SPEC.md・REPORT.md・verify.py)。表(Excel・ods)の「請求書」シートと同じ定めを、
貼り付けた CSV/TSV の 4 列(取引先・請求番号・請求日・金額)に当てはめる。SPEC に無い判定は足さない。基準実装は verify.py の expected()。
判定(優先順): 1 請求番号が重複 / 0 日付が日付になっていない / 0 金額が数値になっていない / 2 同額・同日 / 3 同額・近い日 / 4 近い額・近い日 / 5 取引先名の表記ゆれ?
取引先は完全一致(大文字小文字は区別しない)。日数の許容(初期 3)・金額の許容(初期 100 円)は画面で変えられる(表の「設定」シートと同じ)。
"""

JS = r"""
(function(root){
  'use strict';
  var MAXROWS = 2000;
  var LABELS = ['1 請求番号が重複', '2 同額・同日', '3 同額・近い日', '4 近い額・近い日', '5 取引先名の表記ゆれ?'];
  var BAD_DATE = '0 日付が日付になっていない', BAD_AMT = '0 金額が数値になっていない';
  var DSEP = '-\uff0d\u2010\u2011\u2013\u2014\u2212\u30fc\uff70.\uff0e\uff0f\u5e74\u6708';
  var ADEL = ',\uff0c\u5186\u00a5\uffe5 \u3000';
  function half(s){
    var o = '', i, cc;
    for (i = 0; i < s.length; i++){
      cc = s.charCodeAt(i);
      o += (cc >= 0xff10 && cc <= 0xff19) ? String.fromCharCode(cc - 0xfee0) : s.charAt(i);
    }
    return o;
  }
  function trim(s){ return String(s).replace(/^[ \u3000\t]+|[ \u3000\t]+$/g, ''); }
  function parseDate(raw){
    var t = half(raw).replace(/\u65e5/g, '').replace(/[ \u3000]/g, ''), c = '', i, p, y, m, d, dim, g, h, k;
    if (t === '') return null;
    for (i = 0; i < t.length; i++) c += (DSEP.indexOf(t.charAt(i)) >= 0) ? '/' : t.charAt(i);
    p = c.split('/');
    if (p.length === 1 && /^[0-9]{8}$/.test(c)) p = [c.slice(0, 4), c.slice(4, 6), c.slice(6)];
    if (p.length !== 3) return null;
    g = p[0]; h = p[1]; k = p[2];
    if (!/^[0-9]{4}$/.test(g) || !/^[0-9]{1,2}$/.test(h) || !/^[0-9]{1,2}$/.test(k)) return null;
    y = +g; m = +h; d = +k;
    if (y < 1900 || y > 2100 || m < 1 || m > 12) return null;
    dim = [31, ((y % 4 === 0 && y % 100 !== 0) || y % 400 === 0) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1];
    if (d < 1 || d > dim) return null;
    return Math.round(Date.UTC(y, m - 1, d) / 86400000);
  }
  function parseAmount(raw){
    var t = half(raw), r = '', i;
    for (i = 0; i < t.length; i++) if (ADEL.indexOf(t.charAt(i)) < 0) r += t.charAt(i);
    if (!/^-?[0-9]{1,15}(\.[0-9]+)?$/.test(r)) return null;
    return parseFloat(r);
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
  function eq(a, b){ return a.toLowerCase() === b.toLowerCase(); }
  function parseRows(text){
    var lines = String(text || '').split(/\r\n|\r|\n/), rows = [], delim = ',', i, f, k, hit = false, header = false;
    for (i = 0; i < lines.length; i++) if (lines[i].replace(/[ \u3000]/g, '') !== ''){ delim = lines[i].indexOf('\t') >= 0 ? '\t' : ','; break; }
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000\t,]/g, '') === '') continue;
      f = splitLine(lines[i], delim);
      for (k = 0; k < 4; k++) f[k] = trim(f[k] === undefined ? '' : f[k]);
      if (!hit){ hit = true; if (f[0].indexOf('\u53d6\u5f15\u5148') === 0){ header = true; continue; } }
      if (rows.length >= MAXROWS) return {rows: rows, over: true, header: header};
      rows.push({line: i + 1, v: f[0], no: f[1], dRaw: f[2], aRaw: f[3], d: parseDate(f[2]), a: parseAmount(f[3])});
    }
    return {rows: rows, over: false, header: header};
  }
  function check(rows, days, yen){
    var i, j, r, o, ok, dc, dm, res = [];
    for (i = 0; i < rows.length; i++){
      r = rows[i];
      o = {line: r.line, v: r.v, no: r.no, dRaw: r.dRaw, aRaw: r.aRaw, E: [], F: [], G: [], H: [], I: [], J: ''};
      res.push(o);
      if (r.v === '') continue;
      ok = r.d !== null && r.a !== null;
      for (j = 0; j < rows.length; j++){
        if (j === i || rows[j].v === '') continue;
        if (eq(rows[j].v, r.v)){
          if (r.no !== '' && rows[j].no !== '' && eq(rows[j].no, r.no)) o.E.push(rows[j].line);
          if (ok && rows[j].d !== null && rows[j].a !== null){
            dc = Math.abs(rows[j].d - r.d); dm = Math.abs(rows[j].a - r.a);
            if (dm === 0 && dc === 0) o.F.push(rows[j].line);
            else if (dm === 0 && dc <= days) o.G.push(rows[j].line);
            else if (dc <= days && dm > 0 && dm <= yen) o.H.push(rows[j].line);
          }
        } else if (r.no !== '' && r.a !== null && rows[j].no !== '' && eq(rows[j].no, r.no) && rows[j].a !== null && rows[j].a === r.a) o.I.push(rows[j].line);
      }
      if (o.E.length) o.J = LABELS[0];
      else if (r.d === null) o.J = BAD_DATE;
      else if (r.a === null) o.J = BAD_AMT;
      else if (o.F.length) o.J = LABELS[1];
      else if (o.G.length) o.J = LABELS[2];
      else if (o.H.length) o.J = LABELS[3];
      else if (o.I.length) o.J = LABELS[4];
    }
    return res;
  }
  function num(x, dflt){ var n = parseFloat(half(String(x))); return (isFinite(n) && n >= 0) ? n : dflt; }
  function checkText(text, days, yen){
    var p = parseRows(text);
    return check(p.rows, num(days, 3), num(yen, 100));
  }
  var API = {checkText: checkText, parseRows: parseRows, LABELS: LABELS, BAD_DATE: BAD_DATE, BAD_AMT: BAD_AMT, MAXROWS: MAXROWS};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  function list(a){ return a.join('・'); }
  function run(){
    var p = parseRows($('in-text').value), days = num($('in-days').value, 3), yen = num($('in-yen').value, 100), out = $('in-out'), res, i, o, ul, li, n = 0, shown = 0, cnt = {}, k, sum, why;
    out.textContent = '';
    if (p.rows.length === 0){ out.appendChild(el('p', 'CSV を貼ると、その場で重複・重複の疑いの行が出ます(1 行に 1 件。列は 取引先・請求番号・請求日・金額 の順)。', 'm')); return; }
    res = check(p.rows, days, yen);
    ul = document.createElement('ul');
    for (i = 0; i < res.length; i++){
      o = res[i];
      if (o.v !== '') n++;
      if (o.J === '') continue;
      cnt[o.J] = (cnt[o.J] || 0) + 1;
      if (shown >= 300) continue;
      shown++;
      li = document.createElement('li');
      li.appendChild(el('span', o.line + ' 行目: ' + o.v + ' / ' + (o.no || '(番号なし)') + ' / ' + o.dRaw + ' / ' + o.aRaw + ' → ', ''));
      li.appendChild(el('b', o.J, o.J.charAt(0) === '0' ? 'in-ng' : 'in-wn'));
      why = [];
      if (o.E.length) why.push('同じ取引先・同じ請求番号の行: ' + list(o.E) + ' 行目');
      if (o.F.length) why.push('同じ取引先・同額・同日の行: ' + list(o.F) + ' 行目');
      if (o.G.length) why.push('同じ取引先・同額で ' + days + ' 日以内の行: ' + list(o.G) + ' 行目');
      if (o.H.length) why.push('同じ取引先・' + days + ' 日以内・金額差 ' + yen + ' 円以内の行: ' + list(o.H) + ' 行目');
      if (o.I.length) why.push('請求番号と金額が同じで取引先名が違う行: ' + list(o.I) + ' 行目');
      if (o.J === BAD_DATE) why.push('請求日が日付として読めない(例 2026/12/20、2026-12-20、20261220、2026年12月20日)');
      if (o.J === BAD_AMT) why.push('金額が数値として読めない(「,」「円」「¥」・全角は直して読みます)');
      li.appendChild(el('div', why.join(' / '), 'm'));
      ul.appendChild(li);
    }
    sum = 0; for (k in cnt) sum += cnt[k];
    out.appendChild(el('p', n + ' 行を判定: 印あり ' + sum + ' 行' + (sum ? '(' + Object.keys(cnt).sort().map(function(x){ return x + ' ' + cnt[x]; }).join('・') + ')' : '') +
      (p.over ? '(' + MAXROWS + ' 行までを判定しました)' : '') + (p.header ? '(1 行目は見出しとして読み飛ばしました)' : ''), 'in-sum'));
    if (sum === 0) out.appendChild(el('p', '重複の疑いの行は見つかりませんでした(この表の条件の範囲で)。', 'm'));
    out.appendChild(ul);
    if (sum > shown) out.appendChild(el('p', '印のある行が多いため、先頭の ' + shown + ' 行だけ表示しました。', 'm'));
  }
  function bind(){ ['in-text', 'in-days', 'in-yen'].forEach(function(id){ $(id).addEventListener('input', run); }); run(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html():
    return """<h2 id="nyuryoku">CSV を貼ってその場で重複を調べる</h2>
<style>.in-ok{color:#0a6b2d}.in-wn{color:#8a5a00}.in-ng{color:#a40000}#in label{display:block;margin-top:.6em}#in textarea{font:inherit;width:100%;max-width:44em}#in input[type=number]{width:6em}#in-out li{margin-bottom:.6em}</style>
<p>請求書の CSV(または Excel からコピーしたタブ区切り)を貼ると、<b>同じ取引先の中で請求番号・請求日・金額が重なる行</b>に印をつけ、どの行と重なるかを出します。列は左から<b>取引先・請求番号・請求日・金額</b>の順で、2,000 行まで(1 行目が「取引先」で始まる見出しなら読み飛ばします)。この表(下の Excel・ods)と同じ定めです。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません)。</p>
<div id="in">
<label for="in-text"><b>CSV</b>(1 行に 1 件。カンマ区切りかタブ区切り)</label>
<textarea id="in-text" rows="8" autocomplete="off" spellcheck="false" placeholder="株式会社サンプル商事,A-001,2026/12/01,11000&#10;株式会社サンプル商事,A-001,2026/12/01,11000"></textarea>
<label for="in-days">日付が近いとみなす日数(前後): <input id="in-days" type="number" min="0" step="1" value="3"> 日</label>
<label for="in-yen">金額が近いとみなす差: <input id="in-yen" type="number" min="0" step="1" value="100"> 円</label>
<div id="in-out" aria-live="polite"></div>
<noscript><p class="in-ng">この欄の判定には JavaScript が必要です。下の Excel・ods の表も使えます。</p></noscript>
</div>
<h3>この判定でわかること・わからないこと</h3>
<ul>
<li>印は 1 請求番号が重複・2 同額・同日・3 同額・近い日・4 近い額・近い日・5 取引先名の表記ゆれ?・0 日付や金額が読めない行、のうち当てはまるものが(下の表の優先順で)1 つ出ます。取引先は完全に同じ文字列でだけ照合します(大文字・小文字は区別しません)。</li>
<li>請求日は 2026/12/20・2026-12-20・20261220・2026年12月20日・全角を読みます(1900〜2100 年の実在の日付)。金額は「,」「円」「¥」・全角を直して数値にします。和暦・Excel のシリアル値(46000 など)は日付として読みません。</li>
<li>疑いを示すだけです。二重請求かどうかは請求書の原本と取引の記録で確認してください。分割払い・毎月同額の定期請求も「同額・近い日」で印がつくことがあります。</li>
<li>CSV の引用符(")とカンマ入りの金額("1,000")は読みますが、セルの中の改行は読みません。文字コードの変換は含みません。</li>
</ul>
<p>受託の案件の見積と作業時間の振り返りは、<a href="jikan-tanka.html#nyuryoku">時間単価の計算</a>の入力欄で調べられます。</p>
<p class="m">この欄は表と同じ定めを当てはめるだけの道具で、税務の助言ではありません。個別の判断は税務署・税理士に確認してください。結果を保証するものではありません。</p>"""


def script():
    return f"<script>{JS}</script>"
