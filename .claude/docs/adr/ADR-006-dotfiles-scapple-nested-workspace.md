---
date: 2026-10-17
status: draft
tags: []
models_considered: []
---

# dotfilesのscappleネストpnpmワークスペースを削除してRenovateのlockfile更新を正常化

# dotfilesのscappleネストpnpmワークスペースを削除する

## 状況

okhiroyuki/dotfiles の Renovate PR（node.js / @types/node / fast-xml-parser 更新）が CI 失敗を繰り返していた。原因は pnpm ワークスペースの認識不整合である。

- リポジトリにはルート `pnpm-workspace.yaml` がある。packages は `tools/textlint` と `tools/cli/scapple` で、実使用されるロックファイルはルートの `pnpm-lock.yaml` である
  （追記 2026-12-20: その後 `tools/cli/bpmn-open` をワークスペースに追加したため、現在の packages は3つである）
- CI は `mise run check` で、pnpm 12 のルートワークスペースとして frozen-lockfile を検証する
- 一方 `tools/cli/scapple/` には pnpm 11 時代の `pnpm-workspace.yaml` が残っていた。中身は `allowBuilds: esbuild` のみで、`pnpm-lock.yaml` も置かれていた
- Renovate はこのネストした定義を見て、scapple を「独立ワークスペース」と誤認した。そのため、ロックファイルの更新対象がネスト側だけになった

その結果、次の連鎖で CI が落ちた。#239 / #246 共通の失敗である。

1. manifest とルート lockfile の不整合で `ERR_PNPM_OUTDATED_LOCKFILE` 発生
2. pnpm スクリプトの事前 install が失敗し、`@types/node` が node_modules に不在になる
3. `TS2688: Cannot find type definition file for 'node'` で tsc のチェックまで失敗

## 決定

- `tools/cli/scapple/pnpm-workspace.yaml` と `tools/cli/scapple/pnpm-lock.yaml` を削除する。単一のルートワークスペースへ統合する（実装は okhiroyuki/dotfiles#269）
- `allowBuilds: esbuild` はルートに同名設定があるため、ネスト側を削除しても機能を失わない
- 削除前に main 基線の CI が緑であることを確認した。ネストファイルが使われていない保証になる

解消フローは次の 3 ステップとした。

1. 根本修正の PR を main へマージする
2. Dependency Dashboard（issue #5）の本文編集でチェックボックスを API で ON にする。対象は approve-branch（jdx/mise-action v5 の承認）と rebase-all-open-prs
3. Renovate が全 PR を再作成し、正しいルート lockfile 更新が含まれるようにする

## 結果

- Renovate 再作成後の #239 と #246 は CI pass でマージ完了。両者は patch 更新のため自動マージ設定が有効だった
- jdx/mise-action v5.2.0 も承認・マージ済み。main の CI は緑を継続
- 以後の Renovate 更新はルート `pnpm-lock.yaml` を正しく更新するはず。次回巡回時に要確認

## 学び

- 子ディレクトリに `pnpm-workspace.yaml` を残すと、Renovate と pnpm でワークスペース認識が割れる。CI は lockfile 不整合を起点に連鎖的に失敗する
- pnpm 11 が出力した allowBuilds 雛形の残骸は、早めに統合または削除する
- Renovate が lockfile 更新を反映しない場合、ワークスペース定義の残骸の存在をまず確認する
- 近道は、main 基線が緑であることの確認 → 根本修正の main マージ → Dashboard の rebase チェックボックスで PR 再作成指示、の順
- Dependency Dashboard のチェックボックスは、issue 本文編集（`gh issue edit --body-file`）で API からも ON にできる。approval / rebase / unschedule いずれも同様に動作する
