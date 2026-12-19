---
date: 2026-12-13
status: draft
tags: []
models_considered: []
---

# digを本家dig:digプラグインに統一し中継方式を廃止

# digを本家dig:digプラグインに統一し中継方式を廃止

## 経緯

dig は二重に存在していた。(1)ローカル適応版(1問ずつ中継方式: SKILL.md + Claude Code 用 agent + OpenCode 用 agent)と、(2)本家プラグイン dig@kuu-marketplace(v3.0.1、AskUserQuestion で1ラウンド複数問、決定をプランファイルに書き戻す)。プラグインは無効のまま残っていた。上流は 2026-11 前後に更新が続き、ユーザーが本家に寄せることを選んだ。

## 決定（2026-12-13）

1. **Claude Code**: プラグイン dig@kuu-marketplace を有効化し、本家 `/dig:dig` を使う。ローカル適応版（skills/dig、agents/dig.md）を廃止する。
2. **OpenCode**: 本家 v3.0.1 を `host-private/config/opencode/commands/dig.md` に vendoring する（AskUserQuestion は質問ツールに読み替え、TodoWrite は除去、context: fork は取らない。crit と同じ手法）。
3. **rules を本家の挙動に書き換える**: thinking.md（中継方式→dig が質問ツールで直接質問。決定は dig がプランファイルに書き戻す。書き戻し先がないときは Dig Summary をチャットで示す）、review.md（採否質問は dig コマンドの手順に渡し、番号・記号・書き換え案・推奨印の指示を渡す側に移す）、writing.md・workflow.md（/dig → /dig:dig）。
4. **追随ずれの検知**: 「上流スキルずれチェック（毎日9:15）」automation を追加（scripts/check-upstream-skill-drift.sh）。dig は上流ファイルのハッシュ基準との比較（vendoring 先は読み替えが入るため local 直接比較は使えない）、crit は CLI 版 vs GitHub latest。反映は手動。

## 根拠

- 中継方式（サブエージェントが質問案だけ返し呼び出し元が1問ずつ出す）は rules 依存の複雑さを生んでいた。本家は dig が直接質問するため、呼び出し元の中継が不要になる
- 本家の仮定のリスク順マッピング（Phase 2）と完全性チェックリスト（Phase 5）はローカル版に無い価値である
- 全体同期ではなく統一とした理由: ハーネス間の挙動差をなくすため。OpenCode は本家プラグインをロードできないため vendoring

## 影響

- `rules/.doc-review/` 配下（eval baseline）は旧記述のまま。baseline は対象としない
- OpenCode の dig サブエージェントは再起動後に消える
- ADR-011（agent 登録とプラグイン現状維持）は本 ADR が置き換える

## 関連

- [ADR-011 opencode dig agent の登録](ADR-011-opencode-dig-agent-registration.md) — 廃止された中継方式の設計
- [ADR-024 文書の箇条書き・リスト規範の採用](ADR-024-list-style-rules.md) — 同日に整えた文書規範
