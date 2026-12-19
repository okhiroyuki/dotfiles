---
date: 2026-12-19
status: accepted
---

# コミットのAI署名は消さず、帰属をエージェントに残す

## 背景と問題

- PreToolUse フック（`claude/hooks/validate-commit-message.py`）は、Claude Code が既定で付ける署名（`Co-Authored-By: Claude`、`Generated with Claude Code`、`🤖`）を検出するとコミットをブロックしていた。
- コミットの作者名はグローバルの git 設定（ユーザー本人）が使われ、リポジトリ側の上書きはなかった。
- この結果、AIエージェントが行った変更も、コミット上は人間の名前だけになり、「誰がやったか」が履歴から分からない。人間が不要な介在をして署名を消す現行設計を、逆方向（署名を残す設計）に切り替える。

## 決定

1. AIエージェントがコミットするときは、各ハーネスが既定で付ける署名（`Co-Authored-By` など）をそのまま残す。署名を検出してブロックする規則をフックから削除する。
2. 作者（author/committer）の名前はユーザーのまま変更しない。帰属の可視化は署名で行い、git config のユーザー切替は行わない。
3. `claude/rules/git.md` に「署名を消して人間の名前だけにしない」規則を追加する。

理由: 署名による帰属は Git と GitHub の慣習に沿い、GitHub 上で AI関与のコミットが識別できる。作者名の切替は各ハーネス側の設定変更と `rules/git.md` の「git config を変更しない」禁止に触れ、得られる見た目の変化が少ない割に運用が煩雑になる。

## 結果

- フックの署名検査（`AI_SIGNATURES` と `signature_violations`）を削除した。フックは引き続き書式（プレフィックス・日本語・50文字以内）だけを検査する。
- 作者名の変更は行っていない。同日のAIコミットで確認した結果、Claude Code の署名（`Co-Authored-By: Claude …`）は付く一方、OpenCode は既定で署名を付けないことが分かった。
- OpenCode のコミットでも帰属を残すため、`claude/rules/git.md` に署名規則を追加した。当初は `noreply@opencode.ai` としたが、GitHub アカウントに紐づかないためアイコンが出ない。OpenCode 製品の Organization（`opencode-ai`、ID 208539476）に紐づく `<208539476+opencode-ai@users.noreply.github.com>` 形式に変更し、共作成者にアイコンとリンクが付くようにした。

## 運用上の注意

- 署名の扱いを再び禁止方向に変えるときは、この ADR、`claude/rules/git.md`、`claude/hooks/validate-commit-message.py` の3か所を同じ方向に直す。
