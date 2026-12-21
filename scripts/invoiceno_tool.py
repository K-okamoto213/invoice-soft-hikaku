"""invoice-no-check.html の登録番号の入力式判定(t_2327ba8b)。依存なし。ページ内の JS だけ(外部読み込み・送信・保存・追跡なし)。
仕様と検算の正本は ai-revenue の prototypes/invoice-no-check(SPEC.md・REPORT.md)。表(Excel・ods)と同じ判定にする。
基準実装は ai-revenue の ops/tests/test_invoiceno_calc.py の Python(JS と別の書き方)。

使う定め(国税庁の公開資料で確認できるものだけ):
  登録番号の構成: 消費税法基本通達 1-7-2(法人番号を有する課税事業者は T+法人番号 13 桁、それ以外は T+13 桁の数字)。
  法人番号の検査用数字: 国税庁「法人番号の構成」・財務省令第 2 条。13 桁 = 先頭 1 桁の検査用数字 + 12 桁の基礎番号。
    検査用数字 = 9 − (Σ[n=1..12] Pn×Qn を 9 で割った余り)。Pn = 基礎番号の最下位を 1 桁目としたときの n 桁目、Qn = n が奇数なら 1・偶数なら 2。
  個人事業者などの番号の検査数字の式は確認できないため、不一致でも誤りと断定しない(形式だけの判定として読ませる)。
判定: 0 数字以外の文字がある(または空) / 0 桁数が 13 でない / 1 形式 OK・検査数字が一致 / 2 形式 OK・検査数字が不一致(表と同じ 4 区分)。
入力の直し: 全角の数字・Ｔ・ｔ・全角空白を半角に、各種ハイフン(- － ‐ ‑ – — ― − ー ｰ)と空白を除く。タブ・その他の記号は除かない。
"""
import html

JS = r"""
(function(root){
  'use strict';
  var MAXLINES = 500;
  var LABELS = ['数字以外の文字がある(または空)', '桁数が 13 でない', '形式 OK・検査数字が一致', '形式 OK・検査数字が不一致'];
  var HY = '-\uff0d\u2010\u2011\u2013\u2014\u2015\u2212\u30fc\uff70';
  function half(s){
    var o = '', i, c, cc, ch;
    for (i = 0; i < s.length; i++){
      ch = s.charAt(i); cc = ch.charCodeAt(0);
      if (cc >= 0xff10 && cc <= 0xff19) o += String.fromCharCode(cc - 0xfee0);
      else if (ch === '\uff34') o += 'T';
      else if (ch === '\uff54') o += 't';
      else if (ch === '\u3000') o += ' ';
      else if (HY.indexOf(ch) >= 0) o += '-';
      else o += ch;
    }
    return o;
  }
  function checkDigit(base12){
    var s = 0, n, i;
    for (i = 0; i < 12; i++){
      n = 12 - i; // 最下位が 1
      s += (base12.charCodeAt(i) - 48) * (n % 2 === 1 ? 1 : 2);
    }
    return 9 - (s % 9);
  }
  function checkLine(text){
    var a = String(text), b = half(a), c = b.replace(/[- ]/g, ''), notes = [], head = c.charAt(0), g, code, d;
    if (b !== a) notes.push('全角・記号を半角に直した');
    if (c !== b) notes.push('ハイフン・空白を除いた');
    if (head === 'T') g = c.slice(1);
    else if (head === 't'){ g = c.slice(1); notes.push('t が小文字(T は大文字)'); }
    else { g = c; notes.push('T がない'); }
    if (!/^[0-9]+$/.test(g)) code = 0;
    else if (g.length !== 13) code = 1;
    else { d = checkDigit(g.slice(1)); code = (d === g.charCodeAt(0) - 48) ? 2 : 3; }
    return {code: code, label: LABELS[code], norm: c, notes: notes, digits: g};
  }
  function checkText(text){
    var lines = String(text || '').split(/\r\n|\r|\n/), out = [], i;
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000]/g, '') === '') continue;
      out.push(checkLine(lines[i]));
    }
    return out;
  }
  var API = {checkLine: checkLine, checkText: checkText, checkDigit: checkDigit, LABELS: LABELS};
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (typeof document === 'undefined') return;

  function $(id){ return document.getElementById(id); }
  function el(tag, text, cls){ var n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n; }
  var REASON = [
    'T と数字以外の文字が残っています(英字の O と数字の 0 の取り違い、タブ、記号など)。または数字部分が空です。',
    'T を除いた数字が 13 桁ではありません(登録番号は T + 13 桁の数字)。',
    '13 桁の数字で、先頭の検査数字が法人番号の式の計算値と同じです。',
    '13 桁の数字ですが、先頭の検査数字が法人番号の式の計算値({D})と違います。法人番号なら入力の誤りの疑いがあります。個人事業者などの番号は検査数字の式を確認できないため、誤りとは限りません(形式だけが合っている結果として読んでください)。'
  ];
  function run(){
    var raw = $('in-text').value, lines = String(raw || '').split(/\r\n|\r|\n/), out = $('in-out'), i, n = 0, cnt = [0, 0, 0, 0], r, ul, li, over = false, orig;
    out.textContent = '';
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000]/g, '') === '') continue;
      if (n >= MAXLINES){ over = true; break; }
      n++;
    }
    if (n === 0){ out.appendChild(el('p', '登録番号を入れると、その場で判定が出ます(1 行に 1 件。複数件は改行して貼り付けます)。', 'm')); return; }
    ul = document.createElement('ul');
    n = 0;
    for (i = 0; i < lines.length; i++){
      if (lines[i].replace(/[ \u3000]/g, '') === '') continue;
      if (n >= MAXLINES) break;
      n++;
      orig = lines[i];
      r = checkLine(orig);
      cnt[r.code]++;
      li = document.createElement('li');
      li.appendChild(el('span', n + ' 行目: ' + (orig.length > 40 ? orig.slice(0, 40) + '…' : orig) + ' → ', ''));
      li.appendChild(el('b', (r.code === 2 ? 'OK(形式・検査数字が一致)' : r.code === 3 ? '検査数字が不一致(形式は OK)' : '形式誤り(' + r.label + ')'), r.code === 2 ? 'in-ok' : 'in-ng'));
      li.appendChild(el('div', REASON[r.code].replace('{D}', r.code === 3 ? String(checkDigit(r.digits.slice(1))) : ''), 'm'));
      if (r.notes.length) li.appendChild(el('div', '注意: ' + r.notes.join(' / '), 'm'));
      ul.appendChild(li);
    }
    out.appendChild(el('p', n + ' 件: 一致 ' + cnt[2] + '・検査数字の不一致 ' + cnt[3] + '・形式誤り ' + (cnt[0] + cnt[1]) + (over ? '(' + MAXLINES + ' 行までを判定しました)' : ''), 'in-sum'));
    out.appendChild(ul);
  }
  function bind(){ $('in-text').addEventListener('input', run); run(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})(this);
"""


def tool_html(NTA_C, NTA_CD, NTA_TUTATSU, NTA_KOHYO, CHECKED):
    e = html.escape
    return f"""<h2 id="nyuryoku">登録番号を入力してその場で判定する</h2>
<style>.in-ok{{color:#0a6b2d}}.in-ng{{color:#a40000}}#in label{{display:block;margin-top:.6em}}#in textarea{{font:inherit;width:100%;max-width:32em}}#in-out li{{margin-bottom:.6em}}</style>
<p>登録番号(T + 13 桁)を入れると、形式と、法人番号の検査数字(チェックデジット)の判定がその場で出ます。複数件は 1 行に 1 件ずつ貼り付けます(500 行まで)。全角の数字・Ｔ・全角空白は半角に、ハイフンと空白は除いて判定します。入力した内容はこのページの中だけで処理し、送信・保存しません(外部の読み込みもありません。国税庁の公表サイトへの照会もしません)。</p>
<div id="in">
<label for="in-text"><b>登録番号</b>(例: T8700110005901)</label>
<textarea id="in-text" rows="6" autocomplete="off" spellcheck="false" placeholder="T8700110005901"></textarea>
<div id="in-out" aria-live="polite"></div>
<noscript><p class="in-ng">この欄の判定には JavaScript が必要です。下の Excel・ods の表も使えます。</p></noscript>
</div>
<h3>この判定でわかること・わからないこと</h3>
<ul>
<li>見るのは、T の有無、数字の桁数(13 桁)、先頭 1 桁の検査数字が法人番号の式({_a(NTA_C, "国税庁「法人番号の構成」")}、{_a(NTA_CD, "チェックデジットの計算")}。確認日 {e(CHECKED)})の計算値と合うかだけです。下の「検査数字の式と出典」に式があります。</li>
<li><b>個人事業者などの番号</b>(法人番号がない T+13 桁。{_a(NTA_TUTATSU, "消費税法基本通達 1-7-2")})の検査数字の式は、国税庁の公開資料で確認できませんでした。そのため「検査数字が不一致」と出ても誤りとは限りません。その場合は形式(T+13 桁の数字)だけの判定として読んでください。</li>
<li>その番号が実際に登録されているか、誰の番号か、有効かは分かりません。{_a(NTA_KOHYO, "国税庁の適格請求書発行事業者公表サイト")}で確認してください。このページはそのサイトへ照会しません。</li>
</ul>
<p class="m">この欄は出典の式を当てはめるだけの道具で、税務の助言ではありません。個別の判断は税務署・税理士に確認してください。結果を保証するものではありません。</p>"""


def _a(url, label):
    return f'<a href="{html.escape(url)}" rel="nofollow noopener">{label}</a>'


def script():
    return f"<script>{JS}</script>"
