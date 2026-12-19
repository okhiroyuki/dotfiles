---
date: 2026-12-16
status: draft
tags: []
models_considered: []
---

# qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する

# qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する

## 決定

dotfiles で管理する qmd の設定は、共有の yml ではなくテンプレート + 生成スクリプトにする(dotfiles コミット 6a22acd)。

- `config/qmd/index.yml.template` を置き、`collections.wiki.path` を `%%HOME%%` プレースホルダにする
- `scripts/gen-qmd-config.sh` が `%%HOME%%` を実 `$HOME` に置換して `~/.config/qmd/index.yml` に書き出す。何度実行しても同じ結果(冪等)
- `mise run setup` の depends に `gen:qmd-config` を追加。新マシン構築時に自動生成され、setup 全体が再実行可能であることを description に明記
- 単体の再実行は `mise run gen:qmd-config`(wiki の保存場所を変えたとき・qmd 設定を変えたとき)
- rcrc の EXCLUDES を `config/qmd/index.yml*` に変更し、テンプレート・生成物・lock sqlite をすべて rcm のリンク対象外にする

## 背景

- qmd は設定の `path` の `~` を展開しないため、マシンごとのホームの絶対パスが必要(README に記載あり)
- `wiki` コレクションのパターン(`wiki/**/*.md` + `_index.md`/`_log.md` 除外)は index.yml 経由でしか設定できない。`qmd collection add` に `--pattern`/`--ignore` を渡しても無視され、デフォルト `**/*.md` になった(実測。全ファイルが索引対象になり raw/ も混ざった)
- index.yml をリポジトリで共有すると、HOME 差分(私用マシン `/Users/okhiroyuki` と別マシン)が ping-pong コミットになり、相手マシンの pull で qmd が壊れる

## 判断の根拠

- llm-wiki の root 設定(`llm-wiki config set-root`、`~/.config/llm-wiki/config.toml` に保存しコミットしない)と同じ方向
- `scripts/install-semble.sh` + `mise run install:semble` + `mise run setup` の依存、という既存の流儀に合わせる

## 影響・運用

- マシン差分はコミットせず、HOME が違うマシンでは生成の再実行で済む
- 生成物はリポジトリ外の実ファイルなので、リポジトリ側に lock sqlite(`index.yml.lock.sqlite`)が現れない。.gitignore の除外エントリは移行期間の暫定として残す
- 旧方式からの移行: pull 後、`~/.config/qmd/index.yml` が symlink なら削除してから `rcup` → `mise run setup`

## 関連

- [ADR-026: wiki検索の第2ルートとしてqmd+Qwen3埋め込みを試験運用する](ADR-026-qmd-wiki-search-second-route.md) — index.yml にモデル指定を書く理由。QMD_EMBED_MODEL 環境変数より設定ファイルが優先される
- [ADR-016: sembleの埋め込みモデルを日本語対応bekko-static-embeddingに差し替える](ADR-016-semble-japanese-embedding-bekko.md) — install スクリプトを mise run setup の依存に入れる先例
