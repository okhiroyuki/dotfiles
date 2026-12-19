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
- OpenCode のコミットでも帰属を残すため、`claude/rules/git.md` に署名規則を追加した。共作成者のメールは OpenCode チームが issue #43358(anomalyco/opencode)で案内した公式 bot アカウント `opencode-agent[bot]` に紐づく `<opencode-agent[bot]@users.noreply.github.com>` とした。
- 実測では、GitHub の共作成者解決はユーザーアカウントの登録メールのみが対象で、org の noreply アドレスはアイコン・リンクなし(名前テキストと既定アイコン)に留まる。Claude は `noreply@anthropic.com` が `claude` アカウントに登録済みのためアイコンが出る。org 形式 `208539476+opencode-ai@...` も解決されなかった。

## 運用上の注意

- 署名の扱いを再び禁止方向に変えるときは、この ADR、`claude/rules/git.md`、`claude/hooks/validate-commit-message.py` の3か所を同じ方向に直す。
