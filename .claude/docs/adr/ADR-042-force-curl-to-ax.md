---
date: 2026-12-31
status: accepted
---

# bash の curl をフックで ax に強制する

## 背景と問題

Web 取得は curl ではなく ax CLI を使う運用にしているが、ルール文（`rules/web-access.md`）だけではエージェントが curl を試す癖を止められなかった。OpenCode では `opencode.jsonc` の bash permission で `curl` / `curl *` を deny してあるため、curl は毎回 permission で拒否され、そのあとで ax に切り替わる。拒否メッセージは汎用の `Permission denied: shell` だけなので、1 手順の試行が毎回無駄になり、ax への切替も案内なしで起きていた。

Claude Code 側も `Bash(curl *)` を deny してあるが、同じく理由のない拒否になっていた。

## 決定

1. 単純な curl コマンドは ax に自動変換して実行し、変換できないものは理由付きで即拒否する。OpenCode では `ax-fetch.ts` プラグインに bash の `execute.before` フックを追加して実現した。フックは permission 判定より先に走るため、書き換えた `ax` コマンドがそのまま permission 対象になり、`opencode.jsonc` の bash allow に `ax` / `ax *` を追加して許可している。
2. Claude Code では deny に変換済みの ax コマンドを添える方式にする。Claude Code の PreToolUse フック `curl-guard.py` が deny と理由を返し、理由に「次のコマンドをそのまま実行してください」と ax コマンドを書く。`updatedInput` による Bash 書き換えは、複数フック併存時に無視される既知バグ（anthropics/claude-code issue 79321・15897 など）が多いため、書き換え実行は使わない。
3. 変換ロジック（`curlToAx` / `curl_to_ax`）は OpenCode の TS と Claude Code の Py で同値を保つ。commit-message.ts と validate-commit-message.py と同じ二重管理とし、両方のファイルと両方のテストに相互参照のコメントを入れる。どちらかの変換表を変えたときはもう一方と両方のテストを更新する。
4. 変換の対象は、シェルのメタ文字（パイプ・リダイレクト・連結）を含まない単一コマンドの curl に限る。メタ文字を含むもの、変換表にないフラグ、URL 以外の位置引数は黙って通さず deny する。ax では第 2 位置引数が CSS セレクタになるため、通すと意味が変わる。`rg curl` のように curl を引数に持つだけのコマンドはブロックしない。
5. フラグの対応付けは `ax --help` の実仕様に合わせる。`-X -H -d -u -I -o -k -m -f` はそのまま渡し、`-A -b -e` は `-H` ヘッダへ読み替え、`-L -s --compressed` など ax が no-op で受けるものは落とす。`--retry` や `-F` のように ax に対応のないフラグは変換しない。

## 結果

テストは `mise run test` で全パスした（OpenCode 側 `tests/curl-guard.test.ts` 32 件、Claude 側 `test_curl_guard.py` 5 件）。`mise run lint` も通った。実行時の挙動（curl が書き換わって通ること、拒否メッセージが ax を案内すること）は OpenCode の再起動後に確認する。

## 運用上の注意

- plugins/* は rcrc の COPY_ALWAYS 対象のため、リポジトリ編集の反映は `rcup -B private` が必要である。OpenCode のプラグインは起動時に読み込むため、設定変更後は OpenCode 自体の再起動も要る。
- ax に新フラグが増えたときは、OpenCode 側 `ax-fetch.ts` と Claude 側 `claude/hooks/curl-guard.py` の変換表と、両者のテストを同時に更新する。片側だけの更新は同値崩れを起こす。
- `opencode.jsonc` の permission キーは、プラグインが登録するツール ID と完全一致させる規則がある。今回追加した `ax` / `ax *` は bash コマンドの allow であり、プラグインツールの `"ax": "allow"` とは別物である。

## 関連

- [ADR-037-keep-ai-commit-signatures.md](ADR-037-keep-ai-commit-signatures.md)：TS/Py 二重管理の先例（コミットメッセージ規約）
