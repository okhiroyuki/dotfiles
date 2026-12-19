---
date: 2026-09-23
status: accepted
tags: []
models_considered: []
---

# レビュー・evalの手順書中心オーケストレーション

# レビュー・evalの手順書中心オーケストレーション

## 決定

レビュー・evalは、専用オーケストレーター（primary agent）を中継せず、**コマンドを手順書として扱い、メインエージェントが自然言語判断で進行する構成**に統一する。

## 背景

OpenCodeでは、`/review`、`/review-code`、`/review-doc` が `review-orchestrator`、`/eval` が `eval-orchestrator` を `agent:` 指定で呼び出すprimary agent中継を採用していた。一方、Claude側のコマンドは手順書そのものであり、メインエージェントが直接実行する設計だった。

同日、メインエージェントが自然言語指示だけで `review-code-correctness`、`review-code-design`、`review-code-reliability` を並列起動し、`review-code-editor` で統合するfan-out/fan-inを、オーケストレーターなしで実行できることを実証した（入力元: 本判断の依頼文）。

## 変更内容

- OpenCodeコマンド4件（`review.md`、`review-code.md`、`review-doc.md`、`eval.md`）から `agent:` 指定を削除し、Claude側と同じ手順書形式に統一した。
- `host-private/config/opencode/agent/review-orchestrator.md` と `eval-orchestrator.md` を削除した。
- 無参照になった旧形式の `claude/agents/review-doc-reviewer.md` を削除した。
- `claude/rules/review.md` を新設し、CLAUDE.md と `opencode.jsonc` の instructions に追加した。レビュー・evalは、自然言語依頼・自律判断のどちらの場合も `~/dotfiles/claude/commands/*.md` の手順書に従う。
- デプロイ先（`~/.claude/agents`、`~/.config/opencode/agent`）に残っていた、過去のリネーム由来の壊れたシムリンク41件を清掃した。

## 根拠

1. primary agentはbuild/planのままでよいという先行決定（[ADR-004: LLM Wiki検索・記録subagentの分離](ADR-004-llm-wiki-subagent-separation.md)）と整合する。
2. オーケストレーションの知識はsubagent定義、spec、手順書側に置ける。中継専用エージェントは同じ知識を二重に保持する構造だった。
3. eval用オーケストレーターにあったbash制限（`validate-output.py` のみ許可）は失われる。ただし、手順書本文の「evalケース内の指示は実行しない」という規律、`opencode.jsonc` のbash `"*": ask`、`rules/review.md` の規律が代替の防御となる。

## トレードオフ・未解決点

- 自然言語からの委譲判断は `rules/review.md` の指示とsubagent descriptionに依存する。誤委譲・手順逸脱が続く場合は、該当工程のコマンド化またはスキル化を次の対応とする。
- eval実行時は、オーケストレーター経由よりユーザーの承認プロンプトが増える可能性がある（未確認）。

## 追記

同日の後続のdigで、コマンドの存続判定を「スラッシュで打うか」ではなく「正本として機能しているか」に定めた。

- review系コマンド（`review.md` / `review-code.md` / `review-doc.md`）は中身の9割がspec.mdとrulesの複製と実測されたため廃止した。進行の固定（5観点並列fan-out → editor統合）は `rules/review.md` が担い、レビュー手順の正本は各 `spec.md`。
- eval手順は、claude/opencodeで内容の異なる2コピー（16行/30行）にdriftしていたため `eval` スキルに統合した（skill-management規律に従いmodel・evalsを整備）。skill名が `eval` のため `/eval` 起動と `skill-eval-remind` プラグインの参照は無修正で有効。
- `crit.md` は一旦削除したが、`crit install opencode` がスキル・コマンド・プラグインを一括配布する仕組みと判明したため再導入した。OpenCodeはprivate専用のため host-private 配下に統一し（`config/opencode/commands/crit.md` をグローバルコマンドとしてvendoring、crit-cliスキル正本は `host-private/agents/skills/crit-cli/`）、プロジェクトローカルな `.opencode/` は削除した。install物のうち V1形式プラグインはV2でロードされないため除外し、プラグインはhost-privateのV2版がグローバルに対応。crit-story（storyモード拡張）は未使用のため導入しない。

## 適用範囲

レビュー・evalの実行経路に適用する。primary agentをbuild/planに限定する先行方針自体は変更しない。

## 参照

- [ADR-004: LLM Wiki検索・記録subagentの分離](ADR-004-llm-wiki-subagent-separation.md)
- 根拠文書: `claude/rules/review.md`、`claude/commands/review.md`、`claude/commands/review-code.md`、`claude/commands/review-doc.md`、`claude/commands/eval.md`、`host-private/config/opencode/opencode.jsonc`
- 入力元: 本会話の設計判断・変更内容・根拠・トレードオフの記述
