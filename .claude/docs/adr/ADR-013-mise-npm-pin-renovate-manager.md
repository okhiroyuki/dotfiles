---
date: 2026-11-14
status: draft
tags: []
models_considered: []
---

# mise.toml内のnpm pinはrenovateのregex managerで更新する

## 状況

dotfiles の `mise.toml` には CI 用に `@opencode/plugin@<バージョン>` の pin がある（`test:opencode-plugin` タスクの run 文字列内）。runtime 側（`~/.config/opencode`）は手動 `npm install` で更新する。2026-11-14 時点で runtime 2.0.13 / pin 2.2.7 / npm latest 2.3.0 と3つのバージョンが独立に動いており、更新機会が定義されていなかった。

## 決定

okhiroyuki/renovate-config（[ADR-006](ADR-006-dotfiles-scapple-nested-workspace.md) と同じ renovate 運用）に customManager（regex）を追加し、`^mise\.toml$` 内の `@opencode/plugin@<バージョン>` を npm datasource で更新させる（renovate-config PR #124）。pin は自動更新、runtime は OpenCode 本体（brew）更新後に手動 `npm install` で合わせる。

### 根拠

- renovate の mise manager は `[tools]` セクションのみを対象とし、タスクの run 文字列内の pin は見ない
- 有効化済みの customManagers プリセット（dockerfile / githubActions / makefile / biome）はどれもマッチしない
- runtime はリポジトリ外のため自動化対象にならない。pin だけ自動更新となる非対称は、pin が CI 用の近似である以上受け入れる。本体と無関係にプラグインだけ進むより、更新機会の確実さを優先した

## 結果

- runtime は 2.3.0 に更新済み。プラグインのテスト 26 件は 2.3.0 で通る
- 更新経路は dotfiles の `host-private/AGENTS.md` と `mise.toml` のコメントに記載した（dotfiles b3b789f）
- OpenCode への反映には再起動が必要
- rcrc EXCLUDES の学び（llm-wiki: wiki/sessions/2026-11-13-rcrc-excludes-node-modules.md）と同様、リポジトリ直下に開発用ファイルを足したら更新経路の定義が必要な例

## 追記（2026-12-06）

- OpenCode 本体は brew でなく standalone（`~/.opencode/bin`）が実態だった。更新は「`opencode upgrade` → `opencode service restart` → runtime で `npm install`」の 3 手順セットに統一し、AGENTS.md も standalone 前提に修正済み（dotfiles 1e9bfe1）。詳細は [ADR-021](ADR-021-opencode-automations-management.md)
