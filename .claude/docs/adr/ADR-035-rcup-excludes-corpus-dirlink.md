---
date: 2026-12-19
status: accepted
tags: []
models_considered: []
---

# rcupのEXCLUDES掃除とcorpusディレクトリリンク化、chezmoi移行の保留

## 背景と問題

rcup の実行に約 9 秒かかっていた。`lsrc` でリンク対象を数えると約 500 件あり、内訳は次の 3 点に問題が集約されていた。

1. `claude/skills/ryuzee-agile-advisor/references/corpus/*.md` が 366 件あり、リンク数の大半を占めていた
2. `__pycache__` 配下の `.pyc` が 5 件リンクされており、旧 Python バージョンの残骸を含んでいた
3. `qmd-blog-draft.md` が `~/.qmd-blog-draft.md` としてホームに配布されていた。rcm はドットファイルディレクトリ直下の非ドットファイルをドット付きの名前で配布するためである

`EXCLUDES` の `.*` が効くのはドットファイルディレクトリ直下の隠しファイルだけで、サブディレクトリの `__pycache__` や corpus は除外されない。

速度の原因は、rcm がシェルスクリプトで 1 ファイルずつプロセスを起動してリンクを作る設計である。2026-12 時点で手元の rcm は 1.3.6 であり、Homebrew と macports のいずれでも 1.3.6 が最新のため、更新で改善する余地はない。リリース履歴からは、この設計を変える動きも見られない。

## 決定

rcm（rcup）を維持し、chezmoi への移行は保留する。実施した対応は次の 4 点である。

1. `EXCLUDES` に `*references/corpus*`、`*__pycache__*`、`qmd-blog-draft.md` を追加した
2. `~/.claude/skills/ryuzee-agile-advisor/references/corpus` を、dotfiles 側の実ディレクトリへのディレクトリシンボリックリンク 1 本に置き換えた。このリンクは rcup の管理外なので、再作成や削除の対象にならない
3. ホーム側の `.pyc` リンク 5 件と `~/.qmd-blog-draft.md` を削除した
4. `~/.crit.config.json` は crit が読む設定として残した

chezmoi / GNU stow / bare git repo との比較では、次の根拠で移行を見送った。

- 速度の問題は上記の掃除だけで解決するため、移行理由にならない
- EXCLUDES の肥大化、テンプレート不在（[ADR-027](ADR-027-qmd-index-yml-template-generation.md) の `%%HOME%%` プレースホルダ）、`COPY_ALWAYS`、host-private の手動分離は、rcm の「dotfiles 直下を全部配布する・リンクのみ・テンプレートなし」というモデルに起因する回避策である。chezmoi はテンプレート、マシン別条件分岐、1Password 連携を本体機能として持ち、これらを解消できる
- ただし現時点で切迫性は低いため、マシン差分の需要が増えた時点で再検討する

## 結果

- rcup の実測が 9 秒から 3 秒になった。リンク対象は約 500 件から約 150 件に減った
- `lsrc` の一覧から corpus、`__pycache__`、草稿が消えたことを確認した
- corpus のリンク経由でファイルが読めることを確認した

## 運用上の注意

- 開発用の生成物やデータを dotfiles リポジトリのルートに追加したら、EXCLUDES の見直しが必要である（rcrc EXCLUDES の既存の学び（llm-wiki: wiki/Sessions/2026-11-13-rcrc-excludes-node-modules.md） と同じパターン）
- corpus を持つスキルを新しく追加するときは、rcup で個別配布せず、dotfiles 側に実ディレクトリを置いてホームにディレクトリリンクを 1 本張る構成にする
- dotfiles 側の `__pycache__/` 実体は Git 未管理である。`.gitignore` への追加は今後の候補として残す
