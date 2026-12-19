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
# 全件取得して raw/books_read.json, raw/reviews.json を更新（既存 raw があるときは差分取り込み、--full で全件。約70リクエスト、50秒程度）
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

## 新刊チェック（`new` サブコマンド）

最近読んだ著者それぞれの直近の刊行物・刊行予定を表示する。データ源は**ブクログ
(booklog.jp)の検索**（ログイン不要、刊行日降順、刊行予定を含む）。既読判定は
タイトル正規化（空白除去）の部分一致。

```console
$ bookmeter new                     # 直近12ヶ月に読んだ著者の直近12ヶ月の刊行物
$ bookmeter new --months 6 --lookback 24   # 期間を調整
$ bookmeter new --authors 50 --pages 2     # 著者数・ページ数を増やす
$ bookmeter new --unread            # 既読(同一著作)を除外して新しい著作だけ
$ bookmeter new --unread --type 文庫       # 文庫版のみ
$ bookmeter new --all               # これまで読んだ全著者を対象（509人で約5〜6分）
$ bookmeter new --format json       # 機械可読
```

出力は著者別グループで、各著者の読了履歴(最新5件・URLつき)と新刊がセットで出る:

```text
■ 垣根 涼介（読了: 「極楽征夷大将軍 下 (文春文庫 か 30-7)」2026-11-03、…）
    2027-01-25  [未読]「ぎんぎら弾正」
               https://booklog.jp/item/1/4041154928
```

注意:

- ブクログは非公式API（HTMLスクレイピング）。マークアップ変更で壊れる可能性がある
- 網羅性の限界: ブクログに登録されていない本・訳書の原書（例: 英語原著）は出ない
- Google Books APIは匿名quotaのIP制限(429)で実用にならなかった（2026-12-06確認）
- 読書メーター本体には新刊検索・新刊通知機能はない（検索はログイン必須）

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
