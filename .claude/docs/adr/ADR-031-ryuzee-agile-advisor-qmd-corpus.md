---
date: 2026-12-19
status: draft
tags: []
models_considered: []
---

# ryuzee-agile-advisorをローカルコーパス+qmd検索に再構成する

## 決定

ryuzee-agile-advisor スキルの記事検索を「index.tsv のタイトル・タグへのキーワード grep + 都度 fetch」から「ローカルコーパス + qmd 検索」に再構成する。

- corpus: `claude/skills/ryuzee-agile-advisor/references/corpus/<id>.md`（フロントマンダに title/date/url/tags）。366件・約3MB。私的利用のローカルコピーとして `.gitignore` 対象とし、コミット・再配布しない
- 検索: 既知キーワードは `qmd search -c ryuzee`（BM25）、自然文・言い換えは `qmd vsearch -c ryuzee`
- コレクション登録: `config/qmd/index.yml.template` に `ryuzee` を追加し、`scripts/gen-qmd-config.sh` で `~/.config/qmd/index.yml` を生成する（ADR-027 の方式を踏襲）
- 更新フロー: `build_index.py`（index.tsv 再生成）→ `build_corpus.py`（差分本文のみ取得）→ `qmd update && qmd embed -c ryuzee`

## 理由

- 従来の grep はタイトル・タグに語が出ないと見つけられず、SKILL.md が「類義語を並べて検索せよ」と手順で補っていた
- 実測で「メンバーのやる気が上がらない」（index.tsv では 0 件）や「レトロスペクティブがマンネリ化する」（類義語「ふりかえり」を自分で思いつく必要があった）が vsearch で直接ヒットした
- 本文が手元にあるため、都度 fetch と 3 件上限の制約が不要になり、オフラインでも動く

## 限界・注意

- BM25 単体は日本語の表記ゆれ（見積もり≠見積り）や複合クエリで 0 件になりやすい。フォールバックとして index.tsv grep と `fetch_article.py` を残す
- `qmd query`（リランクあり）は 1 回 30〜40 秒かかる。vsearch で十分な品質が出るため原則 vsearch を使う
- 埋め込み更新は 366 文書で約 5 分かかる（Qwen3-Embedding-0.6B のローカル GGUF）

## 関連

- [ADR-026: wiki検索の第2ルートとしてqmd+Qwen3埋め込みを試験運用する](ADR-026-qmd-wiki-search-second-route.md) — qmd 導入の前提
- [ADR-027: qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する](ADR-027-qmd-index-yml-template-generation.md) — ryuzee コレクションの登録方式
