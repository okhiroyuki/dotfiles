---
date: 2026-09-23
status: draft
tags: []
models_considered: []
---

# LLM Wiki検索・記録subagentの分離

# 決定

LLM Wikiの検索・記録を専用subagentに分離する。primaryエージェント（Claude Code / OpenCodeのbuild・plan）は従来どおり維持し、subagentを束ねる専用マネジャー（オーケストレーター）は作らない。

## 背景

Claude CodeとOpenCodeの両方に、検索用（読み取り専用）と記録用（書き込み専用）のsubagentを追加した。

- `claude/agents/llm-wiki-search.md`
- `claude/agents/llm-wiki-record.md`
- `host-private/config/opencode/agent/llm-wiki-search.md`
- `host-private/config/opencode/agent/llm-wiki-record.md`

`llm-wiki-search` は `llm-wiki search` / `llm-wiki read` のみを許可し、ページパス付きの根拠で要約を返す。`llm-wiki-record` は `llm-wiki add` / `llm-wiki log` も許可し、新規ページ作成を担当する。既存ページの更新はprimaryエージェントへ返す。

記録subagentの `add` はパイプ形式ではなくheredoc（`llm-wiki add ... --stdin <<'EOF' ... EOF`）で実行する。失敗時は本文・index・logの不整合を確認して報告し、削除や直接修正はしない。slug重複、ADR番号、index/log競合を防ぐため、記録処理は並列実行しない。

## オーケストレーターを作らない根拠

1. OpenCodeのbuildはsubagentのdescriptionを見て自動委譲できる。実証として、メインエージェントが自然言語指示だけで review-code-correctness / review-code-design / review-code-reliability を並列起動し、review-code-editorで統合するfan-out/fan-inを、`/review`オーケストレーターなしで実行できた。オーケストレーションの知識はsubagent定義とspec側に置ける。
2. 作業前のWiki検索は `rules/llm-wiki.md`（全セッションのinstructionsに読み込み済み）が担保する。
3. 「全agentを束ねるマネジャーをdefault_agentにする」案は、単純作業にも委譲レイヤーが1段増え、レイテンシとコストが上がる。また、既存の review-orchestrator / eval-orchestrator が `edit: deny` で対象を変更しない前提の設計であることとも矛盾するため、不採用とする。

## 安全性の設計

`opencode.jsonc` のbash permissionは `llm-wiki search` / `llm-wiki show` のみallowとし、`llm-wiki add` は未記載（buildが自力で実行するとaskになる）。これによりWikiへの書き込み経路をrecord subagentに限定する。変更後のlint（`mise run lint`）は通過済み。

2026-12-19 追記: 現在のrecord subagentのpermissionは `llm-wiki search` / `llm-wiki read` / `llm-wiki scan` / `llm-wiki add` をallowにしている。`llm-wiki scan` はシークレット検査（読み取り専用）で、追加した経路の詳細は [llm-wikiへのシークレット検査の導入](ADR-029-llm-wiki-secret-scan.md) を参照。

## 運用上の検証ポイント・未解決点

- 委譲判断はdescription頼みのため、「Wikiに記録して」がrecordへ回らず、buildが自力で `llm-wiki add` を叩こうとする事故の可能性がある。発生した場合は、その工程をコマンド化する（例: `/wiki-record`）。
- Claude側はagentファイル編集後、数秒でホットリロードされる。OpenCode側は再起動が必要である。

## 追記

本文中の「review-orchestrator / eval-orchestrator が edit: deny で…」は、当時オーケストレーターが残置していた前提の記述である。同日、後続の決定でオーケストレーター自体が廃止された。詳細は [レビュー・evalの手順書統一](ADR-005-review-eval-procedure-orchestration.md) を参照。
