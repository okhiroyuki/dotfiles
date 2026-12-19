---
date: 2026-11-23
status: draft
tags: []
models_considered: []
---

# スキルのevals/をrcup配布から外し、evalはdotfiles配信元を読む

# スキルのevals/をrcup配布から外し、evalはdotfiles配信元を読む

## 背景

- `evals.json` は rcup が `~/.claude/skills/<name>/evals/evals.json` にシンボリックリンクで配布しており、エージェントがスキル編集フローで「初期ファイルを作る」ときに上書き確認(`[ynaq]`)が出る。実体は Git 管理下の dotfiles 側なので、配布先への上書きは不要
- `evals/` は開発時の評価資産であり、Claude 実行時に読み込む SKILL.md とは無関係

## 決定

- rcrc の `EXCLUDES` に `claude/skills/*/evals` を追加。`host-private/claude/skills/scapple` も同一パターンで除外される(rcm はホスト名タグを基準にパスを計算するため、`*/claude/...` 形式では一致しない)
- `eval` スキルの `evals.json` 探索順の先頭に `~/dotfiles/claude/skills/<name>`(正本)を追加
- `skill-management` の「`evals/evals.json` を作る」は配信元(dotfiles 側)直下に作るよう明示。`~/.claude/skills` 配下に作ると配布外への無通知新規作成になり、正本と逸れる

## 適用コミット

- `00073fc`(rcrc)、`7bcc663`(eval SKILL.md と自身の eval ケース文言)、`8478256`(skill-management)

## 学び

- `EXCLUDES` を足すだけでは既存リンクは消えない。既存リンクは lsrc にも rcdn の対象にも載らないため手動削除が必要(`find -type l -delete` + 空ディレクトリ削除)。これは rcrc EXCLUDESの学び（llm-wiki: wiki/sessions/2026-11-13-rcrc-excludes-node-modules.md） の追記と同じパターン
- eval スキルを subagent 内で実行すると subagent を起動できないため、`opencode run --archived` の並列セッションで代替した(2026-11-23 の skill eval 実績)。メインセッション前提の手順に、subagent から呼ばれた場合の CLI 代替を追記する候補
- baseline 側のスキル自力発見・自動読込による汚染が再確認された([ADR-002](ADR-002-prd-writer-dependency-skill-before-writing.md) の baseline 制約明記と同型)。eval 手順に「baseline にスキルファイルを読ませない」指示を足す候補
- (2026-12-06 追記) use-case-writer スキルの eval で汚染を再確認。baseline subagent が応答内に「このスキルの規律に従い」と明言し、スキルあり側と同一規律になった。プロンプトに「スキル機能を使わない・SKILL.md を読み込まない・スキルの作法を参照しない」を MUST で明記した baseline では汚染せず、差分（仮定で埋める vs 質問を先に返す）が検出できた。制約はスキル側 `evals.json` の `notes` に恒久化済み(`d4e122e`)。構造的な対処(skill 権限を deny した baseline 専用エージェント)は予備。効果の測定は n=1 の定性評価なので、合否には揺らぎが残る
- eval ケースの判定は n=1 で揺らぐ(llm-wiki スキル eval のケース3を2回独立実行したら正本区別の合否が逆転)

## 参照

- [レビュー/evalの手順書統一](ADR-005-review-eval-procedure-orchestration.md)
- rcrc EXCLUDESにnode_modulesが漏れてlsrc/rcupが異常に遅くなる（llm-wiki: wiki/sessions/2026-11-13-rcrc-excludes-node-modules.md）
