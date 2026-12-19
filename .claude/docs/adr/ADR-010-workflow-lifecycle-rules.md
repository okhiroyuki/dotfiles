---
date: 2026-11-14
status: draft
tags: []
models_considered: []
---

# 作業ライフサイクルの規律をworkflow.mdに集約する

# 作業ライフサイクルの規律を workflow.md に集約する

## 背景

dotfiles のハーネスでは、LLM のワークフロー規律が複数のファイルに散在していた。着手前の規律(thinking.md の /dig 提案、llm-wiki.md の知見検索)、書く前の規律(writing.md のスキル起動)、書き終えたらの規律(review.md のレビュー確認、llm-wiki スキルの記録判断)が分かれ、ライフサイクルとして一覧できなかった。コード・ファイル変更の事前確認の規律もなかった。

## 決定(dotfiles fee78a8、242cd1d)

新規 rule ファイル `claude/rules/workflow.md` を作り、作業のライフサイクルを 4 段階で定める。手順の詳細は既存 rules への参照に徹し、重複を避ける。

1. 着手前: 曖昧なら /dig 提案(thinking.md)、知見検索(llm-wiki.md)、重要な判断は critical-thinking 起動
2. 書く前: まとまった文書は writing.md 通りスキル起動を必須とする。コード・ファイル変更は要点提示してから着手する(自明な小修正と確定済み方針は省略可)
3. 書き終えたら: 文書は review.md 通りのレビュー確認。決定事項・恒久的な学びを含む作業は終了時に llm-wiki 記録を質問する(些細な応答と結論なき調査は除く)
4. crit 指摘の扱い: 指摘内容は crit.md の手順で llm-wiki の crit 知見ページ(タイトル「crit の指摘と対策」、slug crit-findings、1 ページ継続更新)に蓄積する。一般化できる文章規律はスキル反映候補として記録し、スキルの改善時にユーザーの確認を取ってから japanese-tech-writing / cognitive-load-docs に反映する

ユーザー確認で決めた点: 書く前の確認は「文書は必須・コードは要点確認」。crit 知見は 1 ページ蓄積。crit 完了時にはスキル反映を質問せず、改善の実行時に確認する(質問の頻度を下げるため)。

## 副次的変更

- opencode.jsonc の instructions に workflow.md を追加し、writing.md と crit.md の読み込み漏れも解消した
- crit.md の先頭に「挙動・原因・対処手順は出典が未確認」との注記を追加した(5 人レビューの fact-check 指摘を採用)
- CLAUDE.md の import 行を空行で区切った(textlint の文長ルールが連続 import 行を 1 文として数える既存違反の解消)

## 関連

- レビュー手順の統一は [レビューとevalの手順書統一](ADR-005-review-eval-procedure-orchestration.md)
- doc-review の状態ファイル設計は [doc-reviewフックの状態ファイル方式](ADR-008-doc-review-hook-state-file.md)
