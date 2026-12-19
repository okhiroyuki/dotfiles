---
description: rcmのルール
---

## rcm (rcup/lsrc) との整合性

- ファイル・ディレクトリを追加/削除したら、`rcrc` の `EXCLUDES` に該当のエントリが必要か（あるいは不要になった記載が残っていないか）を確認する
- 変更後は `lsrc -d .` を実行し、シンボリックリンク対象が意図通りになっているか確認する。`host-private/` を確認するときは `-B private` を付ける
- リポジトリから削除したファイルのホーム側リンクは rcup が消さないため、削除のたびに dangling リンクを確認して撤去する（EXCLUDES 済みにした既存リンクも残る）
- `COPY_ALWAYS` 配下（`config/opencode/plugins/*`）を編集したら rcup を実行して home 側のコピーに反映する。実行まで OpenCode は旧版で動く

## EXCLUDES のマッチ挙動（2026-12-19 実測）

- ドット始まりのエントリ（`.doc-review/`、`.DS_Store` など）は EXCLUDES に関係なく、どの深さでも走査対象にならない。`.*` パターンは不要（過去に書いたが無意味だった）
- パターンの `*` は `/` を越えて再帰マッチする（`tools/*` は配下全体を刈る）
- 前後のない裸のパターン（`node_modules`）は各 dotfiles ディレクトリ直下にしかマッチしない。全深さで防ぐなら `*node_modules*` のように書く
- パターンはディレクトリ名にもマッチし、マッチしたディレクトリは配下ごと刈られる（`claude/skills/*/evals` や `config/opencode/tests` がそう動く）
- 開発用成果物（テスト・生成物）は配布しない方針。テストは `test_*`、`*/test_*`、`config/opencode/tests` で除外する（skill の evals と同じ理屈）

## rcm コマンド一覧

ユーザーがコマンドを忘れた場合、以下を参照して説明する（詳細: [rcm(7) tutorial](http://thoughtbot.github.io/rcm/rcm.7.html)）。

| コマンド | 用途                                                                                                                                 |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `rcup`   | dotfilesを実際のホームディレクトリにシンボリックリンクとしてインストール/更新する（基本は `rcup`。私用マシンだけ `rcup -B private`） |
| `rcdn`   | `rcup` の逆。シンボリックリンクを解除する                                                                                            |
| `mkrc`   | 既存のdotfileをdotfilesディレクトリに取り込む（tag指定可）                                                                           |
| `lsrc`   | 管理対象のdotfileと、それぞれのリンク先を一覧表示する（ドライラン確認用）                                                            |
| `rcrc`   | 上記コマンドの設定ファイル（本リポジトリでは [rcrc](../../rcrc)）                                                                    |

- `host-<name>/` は rcm の `host-<HOSTNAME>` 規約を利用している。私用マシンでは `rcup -B private` を実行し、`private` をホスト名として扱わせる。業務マシンでは `-B` を付けずに `rcup` を実行するので、`host-private/` は使われない。現時点で存在するのは `host-private/` のみ
- rcup の手順を案内するときは、先に `hostname` で私用マシンか業務マシンかを確かめる。迷ったら `-B private` を付けない
