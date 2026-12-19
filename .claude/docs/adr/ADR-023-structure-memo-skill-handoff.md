---
date: 2026-12-13
status: draft
tags: []
models_considered: []
---

# 構成メモによる文書スキル間の引き渡しと新規作成時の構成設計強制

# 構成メモによる文書スキル間の引き渡しと新規作成時の構成設計強制

## 経緯

`cognitive-load-docs`（文書全体の構造）と `japanese-tech-writing`（文・段落の推敲）は階層で分業しているが、連携は「起動の順序」だけで、明示的な受け渡しがなかった。構成判断はワーキングメモリ上にしかなく、長い文書の複数セッション執筆や後日の改訂で失われる。また執筆前フック（`require-tech-writing-skill.py`）は `japanese-tech-writing` の起動だけを強制しており、新規文書作成時に構成設計が起動されない穴があった。

## 決定（2026-12-13）

1. **新規作成時の構成設計強制**: `Write` での新規 `.md` 書き込み（日本語 400 字超）のとき、`japanese-tech-writing` に加えて `cognitive-load-docs` の起動も要求する。既存ファイルへの追記・修正では要求しない。
2. **免除の設計**: `TEMPLATE_SKILLS`（prd-writer / use-case-writer / consulting-slides / vision-novel）はテンプレートで構成が固定されるため構成設計を要求しない。`vision-novel` は `EXEMPT_SKILLS` で `japanese-tech-writing` の要求も免除する（小説本文に結論先出し・短文分割を適用しないため）。免除はターン単位の判定なので、小説と説明文書を同じターンで書くと文書側も免除される（既知のトレードオフ。必要ならターンを分ける）。
3. **構成メモによる引き渡し**: `cognitive-load-docs` は構成確定後に構成メモ（文書種別、節の一覧と各節の役割、並列する節のラベル）を短く出す。改訂や別セッションにまたがるときはメモを変更メモの一部として文書に残す。`japanese-tech-writing` はメモを構成の土台として扱い、メモと違う組み替えを本文の推敲で解決しない。
4. `rules/writing.md` に新規作成時の起動順序（cognitive-load-docs → japanese-tech-writing）と構成メモの出力を明記した。

## 検証

スキルあり / baseline を同一ターンで並行実行する eval で確認した（cognitive-load-docs ケース6、japanese-tech-writing ケース24 を evals.json に追加し、expectations を確定）。

- 構成メモの出力はスキルに強く依存する挙動。baseline は自然な README は書けるが構成メモを出さず、節の骨格も揃わない
- メモへの追従自体は、メモが明示なら baseline も可能。差として出るのは jtw 固有の変更メモ規律と「材料にない補足をしない」（baseline は材料にない再申請手順を補った）
- eval 実行方法は skill-management 節4 に従う（同一ターンで並行実行し、expectations で判定）

## 関連

- [ADR-002 prd-writer の依存スキル読み込みを執筆前に移動](ADR-002-prd-writer-dependency-skill-before-writing.md) — 「依存関係が SKILL.md 本文の文章だけだと読み飛ばされる」という同型の問題への別解
- [ADR-008 doc-reviewフックの判定を状態ファイル方式へ移行](ADR-008-doc-review-hook-state-file.md) — 今回の強制フックが利用する状態管理の基盤
- vision-novel スキルの設計とeval（llm-wiki: wiki/Concepts/vision-novel-skill-design-eval.md） — EXEMPT_SKILLS への追加の背景
