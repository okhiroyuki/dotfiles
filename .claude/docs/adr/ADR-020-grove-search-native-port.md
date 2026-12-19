---
date: 2026-12-05
status: draft
tags: []
models_considered: []
---

# grove-searchスキルのネイティブ移植とgrove-insightの再検討条件

# grove-searchスキルのネイティブ移植とgrove-insightの再検討条件

## 経緯

Zenn記事（https://zenn.dev/holy_fox/articles/016f9efb4eb4d6 ）と foxn2000/grove-deep-research（MIT）を評価した。grove-insight は AB-MCTS 由来の重い探索（検索役100本・同時8本・探索120分＋執筆60〜90分、検索役の既定は Codex CLI の Luna）で、grove-search は軽量（最大3周×並列6本≒18回、検索役は Haiku）である。手元の環境は codex CLI 未導入のため、insight を入れると全工程が Claude の利用枠に乗る。

## 決定

- grove-search を symlink 導入ではなくサブエージェントで動く形に移植し、~/dotfiles/claude/skills/grove-search/ に追加した（feat: grove-searchスキルを追加）。SKILL.md（97行）+ references/worker-prompt.md + evals/evals.json。
- 検索役のモデル方針: OpenCode では subagent ツールの model に安価なチャットモデルを明示する（実績: opencode-go/glm-5.3-flash）。Claude Code では Agent ツールで Haiku。
- grove-insight は Codex CLI を導入して検索役を ChatGPT サブスク枠で賄えるようにしてから再検討する。それまでの間、洞察を組み直す工程が要る問いは単一エージェント版の考え方（本体が1本ずつ、深さ3まで）を応用して軽く試せる。

## 試し走りの結果（2026-12-05）

- お題「OpenCodeの直近3か月の主な変更点」で、1周2本＋鮮度確認1本の最小構成を通した。brief → 並列起動 → findings/leads 回収 → 本体が一次資料照合（v2.4.0 を公式 changelog の原文と一致確認）→ 台帳 → 鮮度確認 → report.md まで導線が動いた。
- 検索役3本の実コストは約 $0.09（単価: 入力 $0.15・出力 $0.50・キャッシュ読み $0.03/百万トークン）。コストの7割前後はキャッシュ読みである。
- 本番運用の追試（同日、PM動向の調査、1周5本＋鮮度確認1本）: 検索役6本の合計は約 $0.32。1本あたり $0.016〜0.13 と分散は大きく、キャッシュ読みの多いルート（前周の知見を長く引継ぐルート）ほど高くつく。キャッシュ読みが65〜70%を占める構造は最小構成と同じ。
- 実績データは OpenCode の opencode.db の session_v2 テーブル（tokens_input / tokens_output / tokens_cache_read）から取得できる。cost 列は 0 のままのため、単価からの換算で近似する。

## 関係

- スキル導入判断の先例: [tantekiスキルの導入と文書系スキルの使い分け](ADR-003-tanteki-skill-introduction.md)
- 原典: https://github.com/foxn2000/grove-deep-research （MIT）
