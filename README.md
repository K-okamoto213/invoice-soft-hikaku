# 個人事業主の請求書ソフト比較

https://k-okamoto213.github.io/invoice-soft-hikaku/

公式の料金ページだけを出典にした小さな比較ページ。`data.json` → `scripts/build.py` で生成し、GitHub Pages で公開する。

- 全行に出典・確認日が必須(無ければビルド失敗)。確認から 30 日を超えると毎日の点検(`check.yml`)が失敗して issue が立つ。
- 広告のリンクを入れた行があると、冒頭に【PR】表記を自動で出す。
- 計測は GoatCounter(Cookie なし)を repository variable `GOATCOUNTER_CODE` で有効にする。

コードは MIT License。

長い尾の比較ページ(無料プラン・フリーランス・件数別・インボイス/電帳法)は `longtail.json` の公式の記載から `scripts/build.py` が生成する。全行に出典・確認日が必須、30 日超で点検が失敗する。
