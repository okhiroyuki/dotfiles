# bookmeter — 読書メーター(bookmeter.com)の読み取りCLI

読書メーターには一般ユーザー向けの公式APIがないが、**未ログインで使える公開JSONエンドポイント**があり、これをCLI化したもの。動作確認: 2026-10-17、2026-12-06。

- 本棚（読んだ本）: `GET https://bookmeter.com/users/{id}/books/read.json`
- 感想一覧: `GET https://bookmeter.com/users/{id}/reviews.json`

実装メモ（llm-wiki `research/bookmeter-reading-record-export.md` より）:

- URLには必ず `.json` を付ける（付けないとHTMLページが返る）
- `limit` はサーバー側で24に強制ダウンされる。`metadata.count` を見てoffsetを回す
- 非公式APIのため、形式変更やアクセス制限のリスクがある。間隔はデフォルト0.7秒
- 書き込み（記録の新規登録・更新）にはログインが必要で、このCLIでは扱わない

## 使い方

```console
# 全件取得して raw/books_read.json, raw/reviews.json を更新（約70リクエスト、50秒程度）
$ bookmeter fetch

# raw JSON から CSV と MD を再生成（既存の出力形式を再現）
$ bookmeter export

# 統計
$ bookmeter stats                    # サマリー
$ bookmeter stats --by year          # 年別
$ bookmeter stats --by author        # 著者ランキング
$ bookmeter stats --year 2026        # 2026年を掘り下げ（月別 + 著者）
$ bookmeter stats --year 2026 --format json   # 機械可読（LLMでの分析に便利）
```

## 設定

| 変数・フラグ                        | 既定                                           |
| ----------------------------------- | ---------------------------------------------- |
| `--user` / `BOOKMETER_USER_ID`      | 9828 (okhiroyuki)                              |
| `--data-dir` / `BOOKMETER_DATA_DIR` | `~/Documents/Default Project/bookmeter-export` |

読書データの実体は data-dir 直下に置く（`raw/`, `bookmeter_books_reviews.csv`, `.md`）。このCLIはコードのみで、個人データはdotfilesリポジトリに含めない。

## HTMLレポートの再生成について

`読書レポート.html`（カテゴリ分類つき）の再生成は、data-dir 内の既存スクリプト
（`analysis/prepare.py`, `build_report.py` と分類チャンク）が担当する。本CLIは
raw JSON の取り直しがその再生成の前提データ更新を担う。
