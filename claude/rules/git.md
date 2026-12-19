---
description: Git運用ルール
---

## コミット方針

- 意味のある区切りごとに小さくコミットする
- コミット前に `git status` / `git diff` で変更内容を必ず確認する
- `git commit` と `git push` は `&&` で連結せず、別々のコマンド実行に分ける
- Claude や OpenCode がコミットするときは、各ハーネスが既定で付ける署名（`Co-Authored-By` など）をそのまま残す。署名を消して人間の名前だけにしない。AIエージェントがやった変更は、署名で帰属が残る
- OpenCode は既定で署名を付けないため、OpenCode がコミットするときは本文に `Co-Authored-By: opencode-agent[bot] <opencode-agent[bot]@users.noreply.github.com>` を付ける（ADR-037）。OpenCode チームが公式に案内した共作成者用の bot アカウントで、GitHub 上でアイコンとリンクが付く
- pre-commit hook で変更が入った場合は 1 回だけリトライし、それでも失敗したらユーザーに報告する
- コミットメッセージは `<プレフィックス>: <日本語の説明>`（説明は 50 文字以内）。書式は PreToolUse hook が検証する

## 禁止事項

- `git config` は変更しない
- トピックブランチへの `git push` は実行してよい。main/master への push は必ずユーザーの明示的な承認を待つ
- push 前に crit レビューを毎回自動実行しない。crit レビューはユーザーが依頼したときだけ実行する
- `git` コマンドに `-i`（インタラクティブモード）フラグは使わない

## PR運用（必要に応じて）

- PR のタイトル・説明の言語は日本語
