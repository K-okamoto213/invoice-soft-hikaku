# 個人事業主の請求書ソフト比較

公開サイト: https://k-okamoto213.github.io/invoice-soft-hikaku/

- 比較: [無料プラン](https://k-okamoto213.github.io/invoice-soft-hikaku/free-plan.html) / [フリーランス向け](https://k-okamoto213.github.io/invoice-soft-hikaku/freelance.html) / [件数別の年額](https://k-okamoto213.github.io/invoice-soft-hikaku/by-volume.html) / [インボイス・電帳法](https://k-okamoto213.github.io/invoice-soft-hikaku/invoice-system.html)
- 無料の道具(Excel・LibreOffice): [請求書 CSV の重複請求チェック表](https://k-okamoto213.github.io/invoice-soft-hikaku/csv-dup-check.html) / [インボイス登録番号の検査数字チェック表](https://k-okamoto213.github.io/invoice-soft-hikaku/invoice-no-check.html) / [電帳法のファイル名・一括リネーム表](https://k-okamoto213.github.io/invoice-soft-hikaku/denchoho-filename.html)

公式の料金ページだけを出典にした小さな比較ページ。`data.json` → `scripts/build.py` で生成し、GitHub Pages で公開する。

- 全行に出典・確認日が必須(無ければビルド失敗)。確認から 30 日を超えると毎日の点検(`check.yml`)が失敗して issue が立つ。
- 広告のリンクを入れた行があると、冒頭に【PR】表記を自動で出す。
- 計測は GoatCounter(Cookie なし)を repository variable `GOATCOUNTER_CODE` で有効にする。

コードは MIT License。

長い尾の比較ページ(無料プラン・フリーランス・件数別・インボイス/電帳法)は `longtail.json` の公式の記載から `scripts/build.py` が生成する。全行に出典・確認日が必須、30 日超で点検が失敗する。
