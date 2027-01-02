# dotfiles 整合性点検の観点と指示

OpenCode automation「dotfiles整合性点検」が explore サブエージェントに渡す点検指示。各節を1つずつ、点検指示として、それぞれのサブエージェントに渡す（観点を追加したら実行体数も増える）。
リポジトリは常に `~/dotfiles`。読み取り専用で、修正はしない。
指摘には箇所・問題・根拠・影響・提案・重要度・確信度を付け、該当なしは「指摘なし」と述べる。推測は事実と区別して記す。確認できていない点は、確認事項として分ける。

## 観点の追加の運用

点検や日常の作業で新しい不整合の「クラス」を見つけたら、番号を継続させて観点として追加する。追加時は、その観点で既に直した項目を共通の既知事項に移す。automation は実行のたびにこのファイルの観点をすべて読むため、ファイルの更新だけで次回の点検に反映される。観点の削除はしない（範囲が重なる場合は、統合工程で重複をまとめる）。

## 共通の既知事項（これを再指摘しない）

- llm-wiki の設定は `host-private/config/llm-wiki/config.toml` で管理し、rcup が `~/.config/llm-wiki/config.toml` にリンクする。`config set-root` は `--force` なしではリンクを書き換えない。qmd の `wiki` コレクションのパスは生成時に config.toml の root から置換（`%%WIKI_ROOT%%`）し、実行時の不一致警告も入っている
- `claude/review` は EXCLUDES で配布対象外（ランタイムは `~/dotfiles/claude/review` 直参照）
- OpenCode インストーラが `opencode.jsonc`（rcup リンク先）に追記する構造は既知・注意書きあり
- qmd・gwscli は `host-private/config/mise/config.toml` の npm バックエンド pin で導入され、PATH は mise shim が供給する（旧 `tools/cli/qmd` ラッパと zshenv・mise.zsh の PATH 維持処理は 2027-01-02 に撤去済み）
- scapple・bpmn-open は `pnpm add -g .` でのグローバルインストールを意図する
- ryuzee・bookmeter・tabelog の corpus ディレクトリリンクは `rcrc` の SYMLINK_DIRS（`*references/corpus`）で rcup 管理下に配布される（`7bc9737`。個別366件をディレクトリリンク1本に統一）
- 3周目・4周目の修正で以下は解消済み: tools/README の拡張節・CLI 表、ルート README の test 内訳、zshenv の未来形コメント、scapple/bpmn-open の cwd 記述、lint:text の不在 glob、AGENTS.md の準自動修復記述、bookmeter README の fetch 記述、semblem 関係の pin 抽出（eval:semble-model・semble-pin.zsh・テスト）、doc-review の root 読み取り、pnpm の source 順序、dangling リンク、record の命令不実行規定
- 6周目の修正で以下も解消済み: renovate.json の matchStrings を SEMBLE_PIN 行に追従（semble の pin 更新 PR が黙って止まっていた回帰）、CI を fetch-depth 0 に変更（gitleaks が全履歴を見られるように）、lint:secrets-staged を pre-commit に追加、commit-message.ts に -am 結合フラグ処理と規約相互参照コメント、workflow に permissions: contents: read、gitleaks を Homebrew から外して mise 管理に一本化、crit vendoring の更新（crit・crit-story を新規 vendoring、AGENTS.md に `crit install` の cwd・symlink 注意を追記）、README の crit 注記・pre-push 条件・OpenCode CLI 表記・qmd 復元前提の修正、home 側残骸（pycache リンク・空スキルディレクトリ）の掃除
- 2026-12-28 の点検指摘で解消済み: confluence-write-guard.py への future import 追加（mise 管理外 cwd の Python 3.9 で hook がクラッシュする問題）、changedetection-stack 更新 automation を automations.json に収録したことの文書反映（AGENTS.md・ADR-021 を訂正、brew・mise の自動化定義も ADR-021 に追記）、README と AGENTS checklist への gwscli 導入手順の記載、node pin 更新後の mise prune で npm -g ツール（qmd・gwscli）が消えることへの README の再導入手順、opencode.jsonc instructions への gwscli.md 追加（ADR-040 に経緯を追記）、opencode-automations-sync.sh の jq パース失敗時の exit 1 と定義件数検証、README の AGENTS checklist item 9 参照訂正、llm-wiki-search（opencode）の relpath 単一引用符規律、llm-wiki-record（claude・cursor）への個人識別子点検と scan の限界説明の反映、review-code-*（opencode）への output-schema.json 読み指示、check-opencode-drift.sh の upgrade 条件コメント訂正、rcm.md と ADR-035 の裸 EXCLUDES パターン深さの訂正（basename 一致は任意の深さ。lsrc 実測）。mise prune の実挙動は未実測のため、再導入手順の記載で対処している
- 受け入れて維持するもの（これ以上は直さない）: python3 の login+非対話シェル（zsh -l -c）でのみ /usr/bin/python3 に解決される割れ（実害のある経路は現時点で未特定。zprofile での re-prepend は必要時に行う）, bookmeter・tabelog のデータディレクトリ既定値重複（環境変数が共通フックとして機能）、notify_email 関数・メール宛先の重複（AGENTS.md に修正箇所の目安）、AGENTS.md 内の shorthand 表記（host-private 基準の文書）、grove-search スキル内の作業ディレクトリ重複、`gitleaks dir` は手動確認運用（fingerprint がマシン固有のためゲート外）、`.gitignore` の Node テンプレート由来の裸パターン（将来リスクのみ）、rcrc の `AGENTS.md` EXCLUDES エントリ（host-private/AGENTS.md の home 配布を防ぐ現役の防御）と `tests` フォルダ名による除外（テスト類の `~/.config/opencode` 混入防止。2026-12-20 にパス指定の `config/opencode/tests` からフォルダ名指定に置き換え、lsrc 出力の同一性で実測済み）、`local` EXCLUDES エントリ（default tag の再帰処理で `~/.local` がリポジトリへのリンクになるのを防ぐ必須防御。`local/` の中身は `DOTFILES_DIRS` 第1エントリで別タグとして配布されるため仕事側の反映に影響しない。2026-12-20 に両方向を実測）、cursor への crit integration 非導入（cursor の review エージェントは crit を使わないため意図的。`CRIT_NO_INTEGRATION_CHECK=1` を zshenv で設定済み）、hex スキルは host-private/claude/skills/hex で管理（2026-12-20 移設済み）、`zat` の供給経路は host-private/Brewfile（bglgwyng/tap。2026-12-20 追加済み）、`crit check` の残余 outdated（marketplace の SKILL.md は plugin 1.8.18 の最新で、CLI 0.25.1 が誤判定。`~/.agents/skills` 配下の github-copilot 判定 crit と opencode 判定 crit-cli は codex と同一パスで別テンプレートを割り当てる crit 側仕様。vendoring の dprint fmt 除外により codex・opencode 分は 2026-12-20 解消済み）
- 未決事項（判断が本人に残る保留）: corpus 更新 automation の qmd embed 失敗の非ゼロ終了化は automations.json で反映済み。稼働側（opencode DB）への反映は shell action のため TUI での手動更新が残存

## 1. 文書と実装の乖離

README・ADR・rules・SKILL.md・mise タスク説明の主張が、コード・設定の実態と乖離している箇所を探す。対象は tools/cli/*/README.md、scripts/ の説明、.claude/docs/adr/*.md、claude/rules/*.md、claude/skills/*/SKILL.md である。判定基準は「文書を読んだ人が手順や挙動を誤解する可能性」であり、文体・表記の好みは指摘しない。ADR は決定時点の記録として正当だが、現在もこう運用する旨の主張が実態と違うものは指摘する。推測は「未確認」と明記する。

## 2. 固定パスの重複

同じマシン固有パス（保存先・コーパス・データディレクトリ）が複数の設定・生成スクリプト・文書に重複して書かれ、片方だけ変えるとずれる構造を探す。host-private/config/ と config/ の設定値、scripts/*.sh の置換対象、zshenv と zsh/configs/*.zsh の絶対パス、skills・agents に書かれたパスと qmd collection の一致を突き合わせる。単一ソース化の候補が自然かどうかも併記する。リポジトリを `~/dotfiles` に clone する取り決め自体は指摘しない（ずれたときの副作用が大きい場合だけ報告する）。wiki パスの単一ソース化・ryuzee corpus・qmd 生成物・opencode.jsonc は既知のため再指摘しない。

## 3. rcup リンク越しの黙り書き換え

rcup が配布したリンク先ファイルを、CLI・スクリプト・アプリが黙って書き換える構造を探す。リンク一覧（lsrc -d . -B private の相当）と、各リンク先への書き込み経路（tools/cli、scripts、claude/hooks、plugins）を突き合わせる。初回セットアップ時に設定を書く系、set/get で書き込む系のコマンドを特に探す。アプリ自身が状態保存先として使うファイル（設定トグル・履歴・権限承認の追記）も列挙し、文書化の有無を確認する。llm-wiki の set-root（修正済み）と opencode.jsonc（既知）は再指摘しない。

## 4. EXCLUDES・配布の整合

rcrc の EXCLUDES・COPY_ALWAYS と、リポジトリ構成・lsrc 出力の整合を確認する。配布すべきなのに除外、除外すべきなのに配布、古くなった EXCLUDES エントリ、テストや生成物の混入を探す。過去の削除・移動コミットに対応するホーム側の dangling リンクも数える（rcup は既存リンクを消さない）。ADR-017・ADR-035 の方針と照らす。

## 5. PATH 配線と実行方法

CLI ツールの実行配線と README の使い方の記述が一致しているかを確認する。zshenv の PATH ブロック、mise.zsh の precmd（qmd ラッパ）、pnpm.zsh の PNPM_HOME、README・ADR が参照する mise タスク名と mise.toml の実在を突き合わせる。PATH 追加が無いツールは、README がグローバルインストールや node 直接実行など別の起動方法を説明しているか確認する。PATH の prepend は後勝ちのため、**対話シェルと非対話シェル（`zsh -c`、hook・スクリプトの subprocess）で解決先が割れる**ことがある。両方で `command -v` を実測して同じコマンド・同じ版に解決するか確認する（pnpm で実際に起きたパターン）。

## 6. 新マシン構築フロー

新マシンを手順どおりに構築したときに実現する状態と、リポジトリが想定する正しい状態のずれを探す。ルート README の Install 手順、mise setup の depends、scripts の install 系スクリプトを順に追い、各ステップが作るファイル・リンクと rcrc・lsrc の想定を突き合わせる。手動で作る旨の文書があるものが手順に漏れなく出ているか、rcup と mise setup の実行順の前提が文書間で矛盾していないか確認する。実行はせず、静的な突き合わせでよい。

## 7. git 管理と ignore

gitignore と tracked 状態（git ls-files）を突き合わせ、無視しているのに tracked、無視すべきなのに無視されていないを探す。生成物（dist・node_modules・**pycache**・lock・.doc-review など）の混入、host-private 配下の tracked ファイルが public リポジトリにコミットしてよいかの規程（.claude/rules/claude-config-scope.md、ADR-032・035・038）との一致を確認する。機微性の候補（トークン・実名・社内名の混入の可能性）は、値そのものを読まずにファイル名・構造レベルで列挙し、gitleaks での実測は確認事項として分ける。

## 8. エージェント定義の多重化のずれ

同じエージェント定義の複製（claude/agents/、host-private/config/opencode/agent/、cursor/agents/）の間で内容がずれていないかを点検する。ファイル対応表を作り、差分を frontmatter と本文に分けて報告し、コミット履歴でどちらが新しいかを判定する。片側だけに存在するエージェントも列挙する。ハーネス固有の構文差分という意図的なものと、更新漏れを区別する。

## 9. スクリプト・フックの整合

scripts/*.sh と claude/hooks/*.py・*.sh の冪等性・失敗時挙動・参照パス・終了コードを点検する。再実行で壊れる箇所、hook がブロックすべき失敗を握りつぶす箇所、スクリプト間の呼び出しで引数・前提がずれる箇所、mise タスクが存在しないスクリプトを参照していないかを確認する。**スクリプト内の値を変数化したときは、その値を読み取るすべての側（テスト・mise タスクの sed や jq 抽出・他スクリプト）が同じパターンで読めるかも確認する**（semble pin の変数化で mise 側の抽出が壊れた実例がある）。指摘は動かなくなる・黙って壊れる系に絞り、実行検証が必要なものは確認事項として分ける。gen-qmd-config.sh と tools/cli/llm-wiki は直近でレビュー済みのため再指摘しない。

## 10. CI・pre-commit・フック設定

lefthook.yml、.github/workflows/*.yml、mise.toml の check/lint/test を並べて比較し、同じゲートの別定義で内容がずれている箇所・片側だけ更新されている箇所を探す。host-private/claude/settings.json の hooks 設定と claude/hooks/*.py の整合（参照スクリプトの実在・重複・ずれ）、settings.json の配置が claude-config-scope.md の規程と一致するか、linter 設定の対象と mise・lefthook の対象の一致を確認する。CI が実行していない check が意図かどうかを README・ADR と突き合わせる。

## 11. 公開内容と機微性

このリポジトリは public である。tracked なファイルが `.claude/rules/claude-config-scope.md` の規程（host-\<name>/ は機密情報の置き場ではない等）や ADR の合意と矛盾していないかを確認する。機微情報の値そのものは読まず、ファイル名・構造・キー名レベルで候補を列挙し、実測が必要なものは確認事項に分ける。gitleaks（`tools/cli/llm-wiki/gitleaks.toml`）による履歴・working tree の実測は、既に機械ゲートがある範囲（llm-wiki の書き込み経路）を除いて、確認事項として扱ってよい。実名・メール・アカウントID・私的コーパスの所在など「公開してよいかの判断が本人に残っているもの」は判断事項として示す。

## 12. 外部ツールの提供機能の追随

外部ツール（crit・opencode・rcm など）が設定の置き場所や移行コマンドを提供しているとき、リポジトリ側の運用がそれに追従しているかを確認する。手がかりは各ツールの `--help` やドキュメントの「legacy 設定位置」「migrate コマンド」「推奨配置」。ツールの推奨が変わったのに dotfiles 側が旧位置のままのときは、移行コマンドの効果（実測が必要なら確認事項）と移すメリット・デメリットを提案として示す。crit は `~/.crit.config.json`（legacy 位置）から XDG への移行を 2026-12-20 に実施済みで、移行後の追随漏れ（doc-review の状態参照・vendoring 文書の旧パスなど）もこの観点で点検する。
