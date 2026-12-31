---
name: llm-wiki
description: LLM-wikiに知見・メモ・決定事項を追加する。「wikiに追加して」「wikiに残して」「wikiメモして」「知見をwikiへ」などの明示的な依頼で発火する。また、意思決定・調査結論・恒久的な学びを含む作業を終えた場合は、明示的な依頼がなくても記録を検討する。read-onlyな調査で結論が出ていない場合・既存ページと重複するだけの内容・些末な質問応答には使わない。
model: opus
---

wiki の実データは `~/Documents/llm-wiki/`（`wiki/`, `raw/`, `Templates/`）にある。保存先(root)は `host-private/config/llm-wiki/config.toml` で管理しており、root を変えたときはこのパスと qmd 設定（`mise run gen:qmd-config` で再生成）を合わせる。`llm-wiki search` は qmd の埋め込み検索を使い（索引は `~/.cache/qmd`）、qmd が使えないときは semble（索引は `~/Library/Caches/semble`）に戻す。どちらも検索のときに変更を取り込むため、明示的な再インデックスは不要。

ファイル配置・`_index.md`/`_log.md` 更新・検索といった**機械的な配管はすべて `llm-wiki` CLIに委譲する**（`~/dotfiles/tools/cli/llm-wiki`、PATH 済み・任意の cwd から動く）。このスキルの役割は、**何を・どのカテゴリに・どう相互リンクして書くかの判断**と、`llm-wiki` が扱わない `raw/`・画像の取り回しに集中する。`cd` や qmd・semble の直接実行、`_index.md`/`_log.md` の手編集はしない。

`~/Documents/llm-wiki/` は git リポジトリだが今後コミットは行わない（履歴は残すが更新しない。必要な場合はユーザー自身が行う）。

このスキルが扱うのは記録側（Push / Ingest）である。作業開始前に既存の知見を検索する義務は `rules/llm-wiki.md` が担当する。

## llm-wiki コマンド

コマンドの全文法・全オプションは `~/dotfiles/tools/cli/llm-wiki/README.md` を読む。頻用は `search`（意味検索。作業前・記録前の確認）、`read`（ページ表示）、`add`（ページ作成＋index/log更新まで一括）、`log`（`_log.md` への追記。lint 等の add 以外の操作の記録用）の 4 つである。

`--category`: `decision` / `prd` / `concept` / `research` / `session`。本文は `--stdin` か `--body-file` で渡す。**titleが非ASCII（日本語等）の場合は `--slug`（英小文字）を必ず指定する**。`decision` は ADR 番号を自動採番し frontmatter も付与する。**`--slug` に日付を含めない**（`session` 等は日付を自動で前置するため、slug 側にも日付を入れると `2026-07-24-2026-07-24-...` のように重複する）。

## 基本原則

1. `raw/` の資料は不変。MUST NOT: Markdown化済みの資料を変更・削除する。PDFを取り込んだ場合は、[references/raw-ingest.md](references/raw-ingest.md) のMarkdown化手順を完了した後に、変換元PDFを削除してよい
2. `wiki/` は更新可能。raw/ や会話から LLM が更新・補完する
3. 作成前に必ず `llm-wiki search` で既存資料を検索し、重複がないか確認する
4. 情報は失わない。更新時は既存内容を保持して追記する
5. 相互参照は標準 Markdown の相対リンク `[表示テキスト](相対パス.md)` を使う（例: `[OAuth 2.0](../Concepts/oauth2.md)`）。`[[]]` 形式は使わない
6. 既存資料を探すときは grep・Read の前にまず `llm-wiki search` で意味検索し、対象を特定してから読む

## リポジトリ内 ADR の優先

- 作業対象リポジトリに ADR 置き場（`.claude/docs/adr/`、`docs/adr/`、`adr/` など）があり ADR ファイルがあれば、llm-wiki よりリポジトリ内 ADR を優先する。読むときは `llm-wiki search` より先にリポジトリ内 ADR を読み、食い違うときはリポジトリ内 ADR を正とする
- 書くとき: リポジトリ内の決定（そのリポジトリのファイル・構成・実装・運用を変える判断）は llm-wiki の `decision` にせず、リポジトリ内 ADR に記録する（専用スキルがあればそれに従う）。llm-wiki にはリポジトリ外の判断・調査・概念だけを記録する

## 1. 記録の判断（Push）

明示的な依頼がある場合は常に実行する。ない場合は以下に従い、迷う場合はユーザーに確認する。

記録を検討する: 意思決定・技術選定を行った / 調査・比較の結論が出た / 恒久的に価値のある学び・気づきがあった
記録しない: read-only な調査で結論が出ていない / 既存ページと重複するだけ / 些末な質問応答・手順確認のみ

## 2. 記録手順（Ingest）

1. **既存ページを確認**: `llm-wiki search "<キーワード>"` で検索。全体像が要るなら `llm-wiki read wiki/_index.md`。リポジトリ内 ADR があるなら先にそちらも確認する
2. **カテゴリを判断**: `decision`/`prd`/`concept`/`research`/`session` から選ぶ。新しい概念があれば `concept` を作る。リポジトリ内の決定なら `decision` にせずリポジトリ内 ADR に記録する
3. **要配慮個人情報を点検**: MUST: raw/ への保存と `llm-wiki add` の前に、記録する内容を [references/sensitive-info.md](references/sensitive-info.md) の基準で点検する。特定の個人に結びつく識別子（氏名・社員番号・患者ID 等）はそのまま書かないのが基本方針で、マイナンバー・患者ID・社員番号などの決定的パターンは `scan`/`add` が gitleaks のカスタムルールで検知して止める。該当すれば書き込まずにユーザーに確認し、マスク案を添える
4. **raw/ に資料を保存**（該当時のみ）: `raw/` は `llm-wiki` の対象外。手動で配置する。すでにあれば読むだけ。MUST: URL・PDF・画像を取り込むときは、先に [references/raw-ingest.md](references/raw-ingest.md) を読んで従う
5. **本文を用意して `llm-wiki add`**: MUST: 本文には、内容が重なる既存ページへの標準 Markdown 相対リンクを1〜2本含める。リンク先は手順1の `llm-wiki search` で特定し、該当ページがなければ無理に張らない。research・decision のページでは、根拠の出典（URL・参照先）と確認日を明記する。二次情報や出典未確認の記述には「要確認」と付ける。既存ページの更新は `llm-wiki` ではなくファイルを直接編集し、内容を保持して追記する（次回の検索時に自動で反映されるため再インデックス操作は不要）
6. 完了後、`llm-wiki add` が index/log を更新済みであることを確認する
7. PDF 等の外部ファイルを Markdown 化して raw/に保存した場合、変換元の外部ファイルは削除する（raw/内の Markdown だけを残す）

## 3. その他のワークフロー

**Query（質問に答える）**: リポジトリ内 ADR があるなら先に読み、そのうえで必要に応じて `llm-wiki search` を使う（食い違うときは ADR を正とする）。`llm-wiki search` は JSON（`file_path`/`score`/`content` スニペット）を返す。検索語は、ユーザーの問いをページタイトルやサマリーの語彙（具体名・動作・対象）に翻訳して投げる。qmd の埋め込み検索は言い換えにも強いが、具体的な語で問うほうが確実に当たる（`search_eval.py` の具体的な問いの結果が根拠）。top1 が無関係でも正解が top-k の中に入っていることがあるため、上位数件の `file_path` とスニペットを見てから判断する。top-k 全体が無関係なら、語彙を変えて 1 回だけ問い直してよい。日本語の検索語に加えて英語の検索語でも 1 回検索する（英語のファイル名には英語でしか当たらない）。有望な `file_path` は `llm-wiki read` で全文取得し、本文中の関連リンクもたどってから回答する → 回答に `[表示テキスト](相対パス.md)` で引用を入れる

**Spec（仕様・要件を作る）**: `wiki/_index.md` とリポジトリ内 ADR で関連把握 → リポジトリ内の決定ならリポジトリ内 ADR に作成、リポジトリ外なら `llm-wiki add --category decision` で ADR 作成、既存 ADR は直接編集 → 実装前に MUST ユーザー承認

**Lint（健全性チェック）**:「lint して」で実行。破損リンク・孤立ページ・矛盾を検出 → 修正前に MUST ユーザーに報告・承認 → `llm-wiki log "lint | <内容>"` に記録

## 禁止事項

- MUST NOT: Markdown化済みの `raw/` 内資料を変更・削除する（PDFからMarkdownへの初回変換と変換元PDFの削除は例外）
- MUST NOT: 承認なしに `decided` ステータスのページを大きく書き換える
- MUST NOT: `cd` や qmd・semble の直接実行、`_index.md`/`_log.md` の手編集（すべて `llm-wiki` 経由）

## 成功基準

記録・更新作業を終える前に自己チェックする:

- [ ] 新規ページは `llm-wiki add`（index/log 更新込み）で作成されている。既存ページの直接編集では index/log は更新されない（summary の陳腐化は許容し、必要になったときにページの再読で補う）
- [ ] `raw/` 配下の既存Markdown資料を変更・削除していない（PDF変換時は全ページ抽出・元PDF削除を確認した）
- [ ] 既存ページの内容を消さず、保持したまま追記・統合した
- [ ] 内部リンクが標準 Markdown リンク形式（`[[]]` を使っていない）
- [ ] 内容が重なる既存ページへのリンクを本文に含めた。該当が無いときはその確認をした
- [ ] 要配慮個人情報を点検し、該当した箇所はユーザーの確認どおりに記録した

## 実行開始

明示的な依頼、または自発的な記録判断で記録すべきと判断した場合、上記手順を実行する。
追加内容が示されていない場合は「どんな内容を wiki に追加しますか？」と確認する。
