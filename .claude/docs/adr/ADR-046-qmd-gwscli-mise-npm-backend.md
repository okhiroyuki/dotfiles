---
date: 2027-01-02
status: accepted
---

# qmd・gwscli を mise の npm バックエンド（グローバル pin）で管理する

## 背景と問題

- qmd・gwscli は `npm install -g` で mise 管理の node 26.15.1 配下に入れていた。node pin 更新後に月次メンテの `mise prune` が未使用バージョンを削除するため、README に再導入手順を書いて対処していた
- バージョンは README のコマンド行にしか書かれておらず、Renovate が README を更新する運用のため、pin の情報源が散っていた
- mise shim は「アクティブ node が qmd を提供しない」環境で失敗するため、`tools/cli/qmd` ラッパが node のインストールを動的に選ぶ構造だった（[ADR-033](ADR-033-corpus-diff-fetch-qmd-wrapper.md)）
- mise の npm バックエンドは CLI をパッケージ専用ディレクトリに入れ、node とは独立して保持する（mise公式ドキュメント、2027-01-02 確認）

## 決定

1. qmd・gwscli をグローバル pin（`host-private/config/mise/config.toml`。`~/.config/mise/config.toml` への symlink）の npm バックエンドで宣言する。このファイルが mise のグローバル設定であるため、pin はリポジトリ内に置け、かつどのディレクトリからでも CLI が解決される
2. qmd pin に `trust_policy_excludes = ["stdout-update@4.1.2"]` を付ける。aube が trust downgrade 判定した推移依存（node-llama-cpp 経由）である。4.1.1 との tarball 差分を実取得して比較した結果、`dist/` は byte 等価で差分は exports パス修正（存在しない `lib/` を指していた壊れた exports）と開発用ファイル除去のみだった。provenance 無しはホットフィックスの CI 外手動出版によるものと判断した
3. gwscli pin に `allow_low_downloads = true` を付ける。パッケージの初出版 2026-12-15 が aube の minimumPackageAge（30日）以内であるため
4. `tools/cli/qmd` ラッパと、zshenv・`zsh/configs/post/mise.zsh` の PATH 維持処理を削除する。npm バックエンド移行により shim 解決は node pin 更新で壊れなくなる一方、ラッパは旧 node 配下の `bin/qmd` 消滅時に即座に失敗する（PATH 先頭・未発見時 exit 127）ため、切り替えと同時に撤去する必要があった
5. `renovate.json` に pin 行を match する customManager（datasource npm）と、qmd・gwscli を1つの PR にまとめる packageRule（npm-cli グループ）を追加する
6. （同日追記）qmd pin に `node = "26.15.1"` を付け、qmd の起動 node を固定する。別プロジェクトが古い node を pin した状態で qmd がその node で起動すると、node-llama-cpp のネイティブモジュールで ABI 不一致が起こりうるためである。実測では、PATH 上の node を偽物に差し替えても偽物が一度も呼ばれず、qmd は束縛した node の絶対パスで起動した
7. （同日追記）node・gitleaks の二重 pin（リポジトリ `mise.toml` とグローバル pin）を、Renovate の customManager で両方を同じ PR に更新する方式にした。片方だけ上げる手動同期の事故を構造的に防ぐためである。両ファイルの sync 注記は「手動で上げるときは両方を変える」に更新した

## 結果

- `~` と `/tmp` から `command -v qmd`・`command -v gwscli` が mise shim に解決され、`qmd search` が既存の wiki インデックスに対して機能することを実測した（2027-01-02）
- node 26.15.1 配下の `bin/qmd`・`bin/gwscli` は削除済み。node pin 更新後の `mise prune` で npm CLI が消えなくなる
- `mise run lint` 通過。`mise run test` の test:claude-hooks 3件の失敗は、変更を stash した状態でも同様に失敗する pre-existing であることを実測で確認した
- 実装コミットは a481311「feat: qmd・gwscliをmiseのnpmバックエンドに移行」。同日の追加コミットは 7758712（node 束縛）・9aba9ee（二重 pin の Renovate 同期）
- 既存で失敗していた test:claude-hooks の3件を修正した（628ca2b）。原因は、テストの偽 crit プロセスの argv[0] 偽装が macOS のフレームワーク Python では `ps -o command=` の表示に現れず、`crit_process_alive` が crit と認められないことだった。名前照合をコマンド全体のトークンから basename crit を探す方式に変え、テストは同じ crit パスを引数にも渡すようにした。`mise run check` は lint と全テストが通過する

## 運用上の注意

- gwscli の `allow_low_downloads = true` は初出版から30日経過（2027-01-14）以降、オプションを外せる
- qmd を更新して依存 `stdout-update` の版が変わると、aube が再び trust 判定を行うことがある。その際は同じ監査手順で差分を確認し、exclude を最新の package@version に付け替える
- node pin はリポジトリ `mise.toml` の `[tools]` とグローバル pin で同じ値を保ち、qmd pin の `node` オプションも同じ値に揃える（Renovate が node・gitleaks は両方を同じ PR に更新する。qmd の node オプションは pin 更新 PR に含まれないため手動で合わせる）

## 関連

- [ADR-033](ADR-033-corpus-diff-fetch-qmd-wrapper.md)：撤去した qmd ラッパの導入判断
- llm-wiki: wiki/Concepts/mise-npm-backend-aube-trust-policy.md（aube trust policy の一般手順）
