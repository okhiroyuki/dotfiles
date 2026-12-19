# dotfiles 整合性点検の観点と指示

OpenCode automation「dotfiles整合性点検」が explore サブエージェントに渡す点検指示。各節を1つずつ、計10個の点検指示として、それぞれのサブエージェントに渡す。
リポジトリは常に `/Users/okhiroyuki/dotfiles`。読み取り専用で、修正はしない。
指摘には箇所・問題・根拠・影響・提案・重要度・確信度を付け、該当なしは「指摘なし」と述べる。推測は事実と区別して記す。確認できていない点は、確認事項として分ける。

## 共通の既知事項（これを再指摘しない）

- llm-wiki の設定は `host-private/config/llm-wiki/config.toml` で管理し、rcup が `~/.config/llm-wiki/config.toml` にリンクする。`config set-root` は `--force` なしではリンクを書き換えない。qmd の `wiki` コレクションのパスは生成時に config.toml の root から置換（`%%WIKI_ROOT%%`）し、実行時の不一致警告も入っている
- `claude/review` は EXCLUDES で配布対象外（ランタイムは `~/dotfiles/claude/review` 直参照）
- OpenCode インストーラが `opencode.jsonc`（rcup リンク先）に追記する構造は既知・注意書きあり
- tools/cli/qmd は mise shim 対策のラッパで、PATH は zsh/configs/post/mise.zsh の precmd が維持する
- scapple・bpmn-open は `pnpm add -g .` でのグローバルインストールを意図する
- ryuzee・bookmeter・tabelog の corpus ディレクトリリンクは `rcrc` の SYMLINK_DIRS（`*references/corpus`）で rcup 管理下に配布される（`7bc9737`。個別366件をディレクトリリンク1本に統一）
- tools/README.md の extensions 節・CLI 表、ルート README の `mise run test` 内訳、zshenv の未来形コメント、scapple/bpmn-open README の cwd 記述、mise.toml の lint:text の `../../agents/**` は点検で把握済み（修正未着手）

## 1. 文書と実装の乖離

README・ADR・rules・SKILL.md・mise タスク説明の主張が、コード・設定の実態と乖離している箇所を探す。対象は tools/cli/*/README.md、scripts/ の説明、.claude/docs/adr/*.md、claude/rules/*.md、claude/skills/*/SKILL.md である。判定基準は「文書を読んだ人が手順や挙動を誤解する可能性」であり、文体・表記の好みは指摘しない。ADR は決定時点の記録として正当だが、現在もこう運用する旨の主張が実態と違うものは指摘する。推測は「未確認」と明記する。

## 2. 固定パスの重複

同じマシン固有パス（保存先・コーパス・データディレクトリ）が複数の設定・生成スクリプト・文書に重複して書かれ、片方だけ変えるとずれる構造を探す。host-private/config/ と config/ の設定値、scripts/*.sh の置換対象、zshenv と zsh/configs/*.zsh の絶対パス、skills・agents に書かれたパスと qmd collection の一致を突き合わせる。単一ソース化の候補が自然かどうかも併記する。リポジトリを `~/dotfiles` に clone する取り決め自体は指摘しない（ずれたときの副作用が大きい場合だけ報告する）。wiki パスの単一ソース化・ryuzee corpus・qmd 生成物・opencode.jsonc は既知のため再指摘しない。

## 3. rcup リンク越しの黙り書き換え

rcup が配布したリンク先ファイルを、CLI・スクリプト・アプリが黙って書き換える構造を探す。リンク一覧（lsrc -d . -B private の相当）と、各リンク先への書き込み経路（tools/cli、scripts、claude/hooks、plugins）を突き合わせる。初回セットアップ時に設定を書く系、set/get で書き込む系のコマンドを特に探す。アプリ自身が状態保存先として使うファイル（設定トグル・履歴・権限承認の追記）も列挙し、文書化の有無を確認する。llm-wiki の set-root（修正済み）と opencode.jsonc（既知）は再指摘しない。

## 4. EXCLUDES・配布の整合

rcrc の EXCLUDES・COPY_ALWAYS と、リポジトリ構成・lsrc 出力の整合を確認する。配布すべきなのに除外、除外すべきなのに配布、古くなった EXCLUDES エントリ、テストや生成物の混入を探す。過去の削除・移動コミットに対応するホーム側の dangling リンクも数える（rcup は既存リンクを消さない）。ADR-017・ADR-035 の方針と照らす。

## 5. PATH 配線と実行方法

CLI ツールの実行配線と README の使い方の記述が一致しているかを確認する。zshenv の PATH ブロック、mise.zsh の precmd（qmd ラッパ）、pnpm.zsh の PNPM_HOME、README・ADR が参照する mise タスク名と mise.toml の実在を突き合わせる。PATH 追加が無いツールは、README がグローバルインストールや node 直接実行など別の起動方法を説明しているか確認する。

## 6. 新マシン構築フロー

新マシンを手順どおりに構築したときに実現する状態と、リポジトリが想定する正しい状態のずれを探す。ルート README の Install 手順、mise setup の depends、scripts の install 系スクリプトを順に追い、各ステップが作るファイル・リンクと rcrc・lsrc の想定を突き合わせる。手動で作る旨の文書があるものが手順に漏れなく出ているか、rcup と mise setup の実行順の前提が文書間で矛盾していないか確認する。実行はせず、静的な突き合わせでよい。

## 7. git 管理と ignore

gitignore と tracked 状態（git ls-files）を突き合わせ、無視しているのに tracked、無視すべきなのに無視されていないを探す。生成物（dist・node_modules・**pycache**・lock・.doc-review など）の混入、host-private 配下の tracked ファイルが public リポジトリにコミットしてよいかの規程（.claude/rules/claude-config-scope.md、ADR-032・035・038）との一致を確認する。機微性の候補（トークン・実名・社内名の混入の可能性）は、値そのものを読まずにファイル名・構造レベルで列挙し、gitleaks での実測は確認事項として分ける。

## 8. エージェント定義の多重化のずれ

同じエージェント定義の複製（claude/agents/、host-private/config/opencode/agent/、cursor/agents/）の間で内容がずれていないかを点検する。ファイル対応表を作り、差分を frontmatter と本文に分けて報告し、コミット履歴でどちらが新しいかを判定する。片側だけに存在するエージェントも列挙する。ハーネス固有の構文差分という意図的なものと、更新漏れを区別する。

## 9. スクリプト・フックの整合

scripts/*.sh と claude/hooks/*.py・*.sh の冪等性・失敗時挙動・参照パス・終了コードを点検する。再実行で壊れる箇所、hook がブロックすべき失敗を握りつぶす箇所、スクリプト間の呼び出しで引数・前提がずれる箇所、mise タスクが存在しないスクリプトを参照していないかを確認する。指摘は動かなくなる・黙って壊れる系に絞り、実行検証が必要なものは確認事項として分ける。gen-qmd-config.sh と tools/cli/llm-wiki は直近でレビュー済みのため再指摘しない。

## 10. CI・pre-commit・フック設定

lefthook.yml、.github/workflows/*.yml、mise.toml の check/lint/test を並べて比較し、同じゲートの別定義で内容がずれている箇所・片側だけ更新されている箇所を探す。host-private/claude/settings.json の hooks 設定と claude/hooks/*.py の整合（参照スクリプトの実在・重複・ずれ）、settings.json の配置が claude-config-scope.md の規程と一致するか、linter 設定の対象と mise・lefthook の対象の一致を確認する。CI が実行していない check が意図かどうかを README・ADR と突き合わせる。
