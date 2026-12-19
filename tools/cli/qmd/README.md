# qmd

LLM 向けローカル検索 CLI（qmd）を起動するラッパ。実体は npm の `@tobilu/qmd` で、
このラッパは mise shim の対策を目的としている。

## なぜラッパが必要か

mise shim は「アクティブな node が qmd を提供しない」環境で失敗する（例: グローバルの
node=24 に qmd が無く 26 系にしか無い場合）。このラッパは `~/.local/share/mise/installs/node`
配下から qmd を提供する最新 node を動的に選んで起動する。

## セットアップ

```bash
npm install -g @tobilu/qmd@2.9.0   # 本体。版は Renovate が更新する（README と llm-wiki README の pin が同じ PR で上がる）。
                                   # pin 更新後はこのコマンドの再実行（グローバルへの再インストール）が必要
```

PATH への追加は不要。zshenv と `zsh/configs/post/mise.zsh`（precmd）がラッパを PATH の
前方に維持する（shims よりもラッパが優先される）。

## 関係する設定

- collection 定義: `config/qmd/index.yml.template`（生成は `mise run gen:qmd-config`、
  wiki コレクションのパスは llm-wiki の config.toml の root から取られる）
- 動作は `tools/cli/qmd/qmd` 冒頭コメントに詳細がある
