# tabelog — 食べログ(tabelog.com)の自分の投稿（口コミ）取得CLI

食べログには一般開発者向けの公式APIがない。2014年に提供が終了した以降、再開の公表は確認できていない。そこでスマホ版サイトの公開ページを使い、自分のレビュアーIDの投稿を個人的なバックアップ・分析のために低頻度で取得する。動作確認: 2026-12-19。

## 取り扱うエンドポイント

- 投稿一覧: `GET https://s.tabelog.com/smartphone/reviewer/{id}/reviewed_restaurants/list`
  - 20件/ページ。カセットに店名・エリア/ジャンル・訪問月・点数（昼/夜別）・予算・更新日が入る
- 続きページ（「さらに読み込む」のAJAX）: `GET .../reviewed_restaurants/next?...&PG={n}`
  - JSONが返り、`html` キーにカセットのHTMLが入る
  - `X-Requested-With: XMLHttpRequest` とモバイルUAが必要で、無いと400/403になる
- 口コミ詳細: `GET https://tabelog.com/rvwr/{id}/rvwdtl/{bid}/`
  - PC版の1件ページ。全文・サブ点数・写真URLが入る
  - PC版は一覧ページングが403（食べログ独自の「現在アクセスが集中しています」ブロックページ）だが、詳細単体は匿名で取得できる

## 実装メモ

- 投稿詳細のタイトルは `さんが投稿した` の形であり、`さんの投稿した` ではない
- 一覧の訪問月は `2026/12訪問` の形なので、取り込むときに `訪問` を外して正規化する
- 点数はクラス名から復元する。`c-rating-v2--val45` が 4.5 に相当する
- 点数だけがあって本文も写真もない投稿があった（2022年の5件）。データ欠落ではなく元の投稿がその形
- 非公式な取得方法のため、マークアップの変更で壊れ得る。取得は自分のIDの投稿に限定し、間隔は既定1.0秒とする
- 書き込み（投稿・更新）はこのCLIでは扱わない

## 使い方

```console
# 全件取得して raw/ を更新する（既存の詳細HTMLは再取得しない。48件で約1分）
$ tabelog fetch

# raw から CSV と MD を再生成する
$ tabelog export

# 統計（件数・平均点・年別・ジャンルTop10・予算帯）
$ tabelog stats
$ tabelog stats --format json   # 機械可読
```

データの実体は `~/Documents/Default Project/tabelog-export/` に置く（`TABELOG_DATA_DIR` で変更できる）。個人の投稿データはリポジトリに含めない。
