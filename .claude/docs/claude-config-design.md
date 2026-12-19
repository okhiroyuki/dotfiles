# claude/ 設定レイアウトの設計判断

`.claude/rules/claude-config-scope.md` に書いてある制約の「なぜ」をここに置く。
制約だけは rule として毎セッション読まれるが、この根拠は必要になったときに読めばよいため分けている。
判断を変えるとき・レイアウトを触るときはここを先に読む。

## グローバルルールの集約点を claude/CLAUDE.md 一つに固定する理由

`~/.claude/CLAUDE.md` の実体は `claude/CLAUDE.md` だけにしてある。
全マシンで同一のファイルが読まれる。

集約点を host 側に置くと、その host の CLAUDE.md を用意し忘れたマシンでルールが一切ロードされない事故が起きる。
**暗黙の欠落**を避けるため、集約点は共有の `claude/` に固定する。

## settings.json はあえて host-private に置く理由

`claude/CLAUDE.md` とは逆に、`settings.json` は共有の `claude/` へは置かず `host-private/claude/settings.json` に留めている。

CLAUDE.md を共有に集約したのは上記の暗黙の欠落を避けるためだったが、settings.json では防ぎたい事故の向きが逆になる。
新しいマシンで `host-<name>/claude/settings.json` を作らなければ `~/.claude/settings.json` は存在しない状態から始まり、
そのマシンにとって未検討の許可・プラグイン構成を**暗黙に継承しない**。

これは意図した振る舞いである。settings.json を新しいホストで用意するときは、既存ホストの内容をそのまま複製せず、
そのマシンに必要な許可だけを吟味して書く。

### settings.json はアプリ自身が書き戻し得ることの注意

`~/.claude/settings.json` は Claude Code 自身が書き換え得る（"Always allow" の承認追記、プラグイン操作など）。
rcup リンク越しに tracked な `host-private/claude/settings.json` が変わり、あるマシンでの承認が他マシンに
配布される。このため、承認は可能な限りプロジェクト側の `.claude/settings.local.json` に置き、
リンク先への追記は差分を確認してから取り込む。同様に、`karabiner.json`（Karabiner GUI の設定保存先）や
`zed/settings.json`（Zed UI・`browse install` 等のツールが追記し得る）もアプリ側から書き戻る対象である。

### リポジトリ直下の .claude/ はこの文書の対象外

リポジトリ直下の `.claude/`（`CLAUDE.md`・`rules/`・`settings.json`・`hooks/`）は dotfiles リポジトリで
作業するときだけ読まれるプロジェクトローカル設定で、rcup では配布されない（ドット始まりのため）。
この文書の「settings.json は host 側に置く」の規程は rcup 配布の `~/.claude` 層の話であり、
プロジェクトローカルの `.claude/settings.json` が public リポジトリにあっても規程違反ではない。

## 空スタブ（claude/rules/local.md）を最小限に保つ理由

`claude/CLAUDE.md` は末尾で `@rules/local.md` を import する。
共有側の `claude/rules/local.md` は空スタブで、import を常に解決させるためだけに置いてある。
会社ルールが必要なマシンでは `local/claude/rules/local.md` を置き、`local` 優先によりスタブを上書きさせる。

このスタブは全セッションの ambient に載る。
説明を書き込むと、全プロジェクト・全セッションでその分を払い続けることになるため、本文は 1 行に留める。
存在理由はこのファイルと `claude-config-scope.md` に書いてある。

`local/` 側の運用メモは `local/README.md`（gitignore 対象）にある。
