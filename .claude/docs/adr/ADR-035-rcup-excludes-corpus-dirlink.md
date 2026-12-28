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
   （追記 2026-12-20: その後 `7bc9737` で `SYMLINK_DIRS="*references/corpus"` を導入し、corpus のディレクトリリンクは rcup 管理下になった。EXCLUDES の `*references/corpus*` も現行 rcrc には存在しない。初回の意図——リンク1本で済む構成——は変わっていない）
3. ホーム側の `.pyc` リンク 5 件と `~/.qmd-blog-draft.md` を削除した
4. `~/.crit.config.json` は crit が読む設定として残した
   （追記 2026-12-20: この項目は撤回した。crit が実行時状態（`auth`・`share_consented` 等）を
   このファイルに書くことが点検で判明し、public tracked + rcup リンク越しの書き戻し経路が
   常に開いたままになるため。crit 提供の `crit migrate-xdg` で `~/.config/crit/`（管理外）へ移し、
   リポジトリの `crit.config.json` は削除した。リンクを先に実ファイル化してから移行することで、
   symlink が移動する事故も回避した）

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
- dotfiles 側の `__pycache__/` 実体は Git 未管理にする（`__pycache__/` は .gitignore に追加済み。当初「追加候補」として残したが、実装済みになった）
- corpus の生成・更新はリポジトリ側の実ディレクトリに対して行う。ホーム側のリンク先に実ディレクトリやコピーが作られると、`rcup` が「overwrite ...? [ynaq]」を尋ねる。即座に `y` と答えると中身を失う恐れがあるため、まず `diff -rq` で差分を見る。新規スキル追加時は corpus をリポジトリ側に置いてから `rcup` する

## 追記（2026-12-19・rcrc設定の全見直し）

同日の再見直しで、EXCLUDES のマッチ挙動を /tmp にミニ dotfiles リポジトリを作って `lsrc`（rcm 1.3.6）で実測した。その結果、本文の「`EXCLUDES` の `.*` が効くのはドットファイルディレクトリ直下の隠しファイルだけ」という記述は不正確だった。正しくは、ドット始まりのエントリは EXCLUDES とは無関係にどの深さでも走査対象にならないため、`.*` 自体に効果がない。

実測で確定したその他の挙動は次のとおりである。詳細は llm-wiki: wiki/Concepts/rcm-excludes-semantics.md にまとめた。

- パターンの `*` は `/` を越えて再帰マッチする。一方、前後のない裸のパターン（`node_modules`）は各 dotfiles ディレクトリ直下にしかマッチしない
- ディレクトリ名にマッチしたディレクトリは配下ごと除外される

この見直しで決定した変更は次のとおりである。

1. `EXCLUDES` から `.*` と `qmd-blog-draft.md` を削除した。前者は効果がなく、後者のファイルはすでに存在しない
2. `node_modules` を `*node_modules*` に変更した。プラグイン開発時に生成され得る `host-private/config/opencode/node_modules`（.gitignore が想定）を、`tools/*` の外でも防ぐためである
3. テストファイルを配布対象外にした（`test_*`、`*/test_*`、`config/opencode/tests`）。理由は [ADR-017](ADR-017-skill-evals-not-deployed-via-rcup.md) の evals 非配布と同じ、開発用成果物をホームに配らない方針の統一である
4. `Library` は削除しなかった。HOME を誤って本リポジトリに向けたときの生成物に備える防御であり、.gitignore の `/Library/` と対になっているためである
5. 空だった `host-private/mise/config.toml` を廃止した。このファイルは `~/.mise/config.toml` に配布され、mise は読んでいたが内容が空のため効果がなかった。代わりに、rcm 管理外の実ファイルだった `~/.config/mise/config.toml`（node 24.22.2 の pin）を `host-private/config/mise/config.toml` に移して管理下に置いた
6. 検証で確定した EXCLUDES の挙動は `.claude/rules/rcm.md` に記載した

適用後の `lsrc -B private` の差分は意図どおり、テスト 7 件と `~/.mise/config.toml` が減り `~/.config/mise/config.toml` が増えた 9 件だけであった。既存のホーム側リンクは rcup が消さないため、テスト 7 件と `~/.mise` 以下、`~/.config/opencode/tests` は手動で撤去した。`mise config ls` で `~/.config/mise/config.toml` が読まれていることを確認した。

## 追記（2026-12-28）: 裸パターンのマッチ深さの訂正

上の追記で「前後のない裸のパターン（`node_modules`）は各 dotfiles ディレクトリ直下にしかマッチしない」と書いたが、これは誤りだった。rcm 1.3.6 の `is_excluded` は、dotfiles ディレクトリからの相対パス（毎レベルで累積）と basename の両方にパターンを case マッチする。そのため裸パターンは、深さに関係なく basename が一致したエントリ（ファイルを含む）を刈る。2026-12-28 に `/tmp` のミニリポジトリで `lsrc` を実測して確定した。`tools/*` のようなスラッシュ入りのパターンが効くのは相対パス一致のほうで、`tools/` が dotfiles ディレクトリ直下にあることが前提になる。

- 項目 2 の `node_modules` → `*node_modules*` への変更は、深さ対策としては不要だった。ただし `*node_modules*` は名前の一部に含まれる場合（`node_modules-old` など）も刈るため、現状のまま維持する
- 同じ誤りを `.claude/rules/rcm.md` に書いていたため、こちらも訂正した（llm-wiki の rcm-excludes-semantics ページは別途確認する）
