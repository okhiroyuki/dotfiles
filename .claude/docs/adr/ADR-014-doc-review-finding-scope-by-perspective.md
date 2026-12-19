---
date: 2026-11-23
status: accepted
tags: []
models_considered: []
---

# 文書レビューの指摘範囲を観点ごとに絞る

## 決定

文書レビューは 5 観点（Reader / Structure / Fact checker / Language editor / Skeptic）を維持する。観点ごとに「出す指摘」だけを `claude/review/doc/roles/*.md` で定め、観点の追加・削除ではなく指摘範囲の絞り込みで問題を解決する。

- 表記・文の長さ・空白・読点・ですます調の揺れ・textlint 重複の指摘は出さない
- Language editor は `japanese-tech-writing` の必須 4 規則と、意味が取れない抽象語に限る
- 同じ詳しさの重複と、文書内で両立しない主張は、箇所が小さくても棄却しない
- 統合では、一致数で重大度を上げない。一致は確信度の補強に使う
- PRD の Why/What 制約は、文書自身が PRD と示す場合に限り Structure が追加確認する。6 人目のレビュアーは設けない

## 背景

5 人レビューの指摘が細かく、重要な指摘が埋もれていた。原因は 3 つある。

1. Language editor のロール定義が「skill と references を読み」であり、`expression.md` の細則や textlint 相当の指摘まで出していた
2. 統合ルールが「複数のレビュアーが指摘した問題を優先」で、細かい重複指摘が上位に上がりやすかった
3. OpenCode 側エージェントの本文が、ロールより広い範囲（「前提知識の不足」「弱い根拠」など）を見る記述だった

## 根拠

- `japanese-tech-writing` は必須 4 規則を最優先し、状況依存の規則は不自然なら適用しないと定めている。`human-signs.md` は硬い語彙や評価語の単発出現を、単独では指摘しないとする
- textlint は `.textlintrc.json` で弱い表現・漢字連続・感嘆符等を無効化・緩和済みで、表層の検出はレビューと二重になる
- 矛盾と同じ粒度の重複は、よい文章に直す上で判断材料になるため、箇所の小ささでは棄却しない
- 表記の検出は textlint の役割であり、レビューは `spec.md` に出さない指摘として明記した
- OpenCode 前エージェント本文は `roles/*.md` を参照する形に正規化した。過去の本文差異を許容していた方針に対し、今回の絞り込みは指摘範囲の正本を roles に一本化するための統一であり、方針自体は変更しない。description はオーケストレーターの委譲判断に使われるため、Language editor の説明を必須 4 規則に限る表現へ直した

## トレードオフと未解決点

- `human-signs.md` が「単独では根拠にならない」とする類の指摘は見えなくなる
- textlint は編集 hook 対象の md にしか動かないため、外部由来の md では表層の問題をレビューでも拾わない
- ロール変更後の指摘量の変化は未確認。次回以降のレビュー結果で、細かい指摘が減っているかを確認する

## 適用コミット

_9ae1fd5_（docs: 文書レビューの指摘範囲を観点ごとに絞る）。`claude/review/doc/` と `claude/agents/`・`cursor/agents/`・`host-private/config/opencode/agent/` の review-doc-* が対象。

## 参照

- [ADR-005: レビュー・evalの手順書中心オーケストレーション](ADR-005-review-eval-procedure-orchestration.md)（進行と正本の配置）
- [ADR-012: レビューエージェントの本文はホスト間で揃えない](ADR-012-agent-body-divergence-accepted.md)
- 正本: `claude/review/doc/spec.md`、`claude/review/doc/roles/*.md`
