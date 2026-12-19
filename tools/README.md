# tools

dotfiles 管理下に置く、自作の CLI ツール・エディタ/ブラウザ拡張機能のソース置き場です。

`rcup` の symlink 対象外(`rcrc` の `EXCLUDES` に `tools/*` を指定)のため、ここに置いたものは
シンボリックリンクではなく、それぞれの作法で個別にビルド・インストールして使います。

インストール作法の違いにより、`cli/` と `extensions/` は2階層に分けています。
自作ではない依存を持つ環境（`textlint/`）は直下に置いています。

## CLIツール（`cli/`）

各ディレクトリの README にセットアップ・使い方を書いてある。scapple・bpmn-open はビルドとグローバルインストールが要る。llm-wiki・bookmeter はビルド不要で、PATH への追加は zshenv が担う。qmd だけはビルド不要のラッパで、本体の `npm install -g @tobilu/qmd` が別途必要。

| ツール                                 | 役割                                                                                                                           |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| [`scapple`](cli/scapple/README.md)     | Scapple の `.scap` ファイルを構造化 JSON に変換する CLI                                                                        |
| [`llm-wiki`](cli/llm-wiki/README.md)   | LLM-wiki（llm-wiki の設定で決まる保存先）の配管 CLI。蓄積・検索・再インデックス                                                |
| [`bookmeter`](cli/bookmeter/README.md) | 読書メーターの読了・感想を取得し、CSV・Markdown・統計を生成する CLI。PATH は zshenv が設定                                     |
| [`bpmn-open`](cli/bpmn-open/README.md) | BPMN ファイルをブラウザの編集画面で開き、同じファイルへ保存する CLI。Zed のタスクから使う                                      |
| [`qmd`](cli/qmd/qmd)                   | mise 管理の node 配下にインストールされた qmd を起動するラッパ（mise shim 対策）。PATH は zsh/configs/post/mise.zsh が維持する |

ほかに `host-private/tools/cli/tabelog`（食べログ投稿取得 CLI。private 側のため本 README では扱わない。PATH は zshenv が設定）もある。

### 新しいCLIツールを追加する場合

1. `tools/cli/<name>/` にソースを配置する
2. `tools/cli/<name>/README.md` にセットアップ・使い方を書く
3. 上のツール一覧に追記する

## リンター環境（`textlint/`）

| 環境                             | 役割                                                                                       |
| -------------------------------- | ------------------------------------------------------------------------------------------ |
| [`textlint`](textlint/README.md) | AIっぽい日本語と技術文書の表記ゆれを検出する。Claude Codeの `PostToolUse` hookから実行する |

## エディタ/ブラウザ拡張（`extensions/`）

拡張は現時点で存在しない（`claude-status` は sheldon 管理の CLI で、本ディレクトリの対象外）。
拡張を追加する場合は、ホストアプリ（VSCode・Chrome）独自の拡張機構でインストールし、
`tools/extensions/<host>/<name>/` の2階層で管理する。

### 新しい拡張を追加する場合

1. `tools/extensions/<host>/<name>/` にソースを配置する（`<host>` は `vscode` / `chrome` など）
2. `tools/extensions/<host>/<name>/README.md` にセットアップ・インストール手順を書く
3. 上の該当ホストの拡張一覧に追記する
