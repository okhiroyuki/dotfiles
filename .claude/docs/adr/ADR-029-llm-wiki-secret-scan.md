---
date: 2026-12-19
status: accepted
tags: []
models_considered: []
---

# llm-wikiへのシークレット検査の導入

## 決定

llm-wiki CLI に gitleaks によるシークレット検査を導入した（dotfiles コミット 41a4cfd、2026-12-19）。

1. `llm-wiki add` は書き込み前に title・summary・本文を `gitleaks stdin --redact` で検査する。検知時はページを作らず終了コード 1 で停止する。gitleaks が無い・実行できないときは終了コード 2 で停止する（fail-closed）。
2. 誤検知をユーザーが確認した場合だけ、`--no-secret-scan` を付けて検査を省略して再実行できる。
3. 独立の `llm-wiki scan --stdin` / `--body-file <path>` サブコマンドを追加した。書き込みはしない。
4. record subagent（Claude/OpenCode 両方）の必須手順に scan ステップを追加した。OpenCode 側の bash permission に `llm-wiki scan *: allow` を追加した。

## 背景

record subagent が wiki への書き込み経路の単一窓口になっているため（関連ページ: [ADR-004](ADR-004-llm-wiki-subagent-separation.md)）、そこにチェックを 1 ステップ入れる導入コストが低い。要配慮個人情報の点検は LLM の判断に依存するが、シークレット（APIトークン・鍵・パスワード）は機械的に検知できる。

## 検討した代替案

- record agent から生の `gitleaks` を直接実行する案: OpenCode 側の bash permission は deny-by-default で `llm-wiki *` に限定されている。対象を一時ファイルに書き出す必要があり `mktemp` 等の追加許可が要り、権限モデルを崩すため不採用。
- 手順ステップのみで add に組み込まない案: scan した本文と add する本文がずれる可能性、record agent を経由しない手動 add の素通しが残るため不採用。手順ステップと add 組み込みを併用する。

## 安全性の設計

- 検知値は gitleaks の `--redact` でマスク済みのため、エラーメッセージをそのまま本体エージェントに転送してよい。
- 検知時はユーザー確認に戻す（要配慮個人情報の点検と同じ扱い）。

## 運用上の検証ポイント・未解決点

- Claude 側の settings.json には llm-wiki 関連の bash allow が無く、record agent の実行は都度承認になっている。
- OpenCode 側の record agent には要配慮個人情報の点検ステップがまだ無い（Claude 側のみにある）。機械的な検知（hook や CLI 組み込み）があれば、LLM 判断の補助として subagent 間の差を埋められる（関連ページ: [シークレット検査](ADR-029-llm-wiki-secret-scan.md)）。
- 誤検知が多い場合の allowlist 運用（.gitleaksignore）は未整備。

出典: セッション内の会話と、dotfiles リポジトリのコミット 41a4cfd。

### 追記（2026-12-20）: 未解決点は解消済み

- OpenCode 側の record agent にも要配慮個人情報の点検ステップと scan ステップが入った（[ADR-030](ADR-030-gitleaks-custom-pii-rules.md)、コミット 7bf6155〜）。cursor 版 record への反映はコミット aa2b933・c747f7d で済んでいる
- allowlist 運用（`gitleaksignore`）は整備済みで、README に fingerprint の扱い（行ずれで再表示・承認の再確認）も文書化されている
- 加えて、リポジトリ自体のコミットにも `lint:secrets` タスク（`gitleaks git`）で検査が入った（コミット e7ee587）。`.gitleaksignore` は履歴抑止のためコミット時点のパスで書く。作業ツリー全体の確認は `gitleaks dir`（fingerprint が絶対パス入りでマシン固有のためゲート外の手動確認）で行う
