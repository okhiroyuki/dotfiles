---
date: 2026-12-31
status: accepted
---

# 終了時の記録の質問にリポジトリ内 ADR の確認を必ず含める

## 背景と問題

作業終了時の記録確認は、llm-wiki への記録を質問するだけで、リポジトリ内 ADR への記録は提案していなかった。記録先の規則は `claude/rules/llm-wiki.md` に「リポジトリ内の決定は llm-wiki ではなくリポジトリ内 ADR に記録する」とあるが、質問の段階にこの振り分けを反映する規律がなかった。そのため、dotfiles のように ADR 置き場（`.claude/docs/adr/`）があるリポジトリでの技術的な決定でも、提案されるかどうかが実行のたびに変わっていた。

## 決定

1. `claude/rules/workflow.md` の「書き終えたら」に、質問への含め方を追加した。作業対象のリポジトリに ADR 置き場（`.claude/docs/adr/`、`docs/adr/`、`adr/` など）があり、記録候補に技術的な判断・決定が含まれるときは、「リポジトリ内 ADR に記録しますか」を llm-wiki 記録の質問と同じ質問に必ず含める。
2. 技術的な決定の本文はリポジトリ内 ADR に書き、llm-wiki には書かない。記録先の判断は llm-wiki スキルが担当するという llm-wiki.md の既存の規則は変えない。

## 結果

規則を `claude/rules/workflow.md` に追加した。実際の作業での質問文への反映はこれからの運用で確認する事項であり、現時点では未確認である。

## 関連

- 作業ライフサイクルの集約は [ADR-010-workflow-lifecycle-rules.md](ADR-010-workflow-lifecycle-rules.md)
- dotfiles 内 ADR の管理は [ADR-036-dotfiles-adr-repository-management.md](ADR-036-dotfiles-adr-repository-management.md)
- 記録先の既存規則は `claude/rules/llm-wiki.md`
