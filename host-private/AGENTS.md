# AGENTS.md

このリポジトリ(dotfiles)で作業するときの配置ルール。新規ファイルを作る前に必ず確認すること。

## 配置の判定

| 置き場所       | 用途                                              |
| -------------- | ------------------------------------------------- |
| リポジトリ直下 | 全マシン共通の設定(zshrc, gitconfig, tigrc など)  |
| host-private/  | private マシン専用                                |
| local/         | マシン固有の個人設定。gitignored だが rcup は読む |

## シムリンクの仕組み

- ホームへのリンクは rcm が張る。手動で `ln -s` しない
- 直下のファイルは `~/.<名前>` に、`config/<アプリ>/` 配下は `~/.config/<アプリ>/` に対応する
  - 例: `host-private/config/opencode/opencode.jsonc` → `~/.config/opencode/opencode.jsonc`
- rcrc の EXCLUDES(README.md, LICENSE, mise.toml, tools/*, tests など)はリンク対象外のメタファイル
  - ルート直下にメタファイル(ドキュメント・CI 設定など)を追加したら EXCLUDES への追加を忘れない
  - `tests` フォルダはパスによらず名前で除外する(テスト類は配布しない方針)
- `~/.config/<アプリ>` 側に node_modules などの追跡対象外ファイルが必要な場合(opencode など)は、
  `~/.config` 側を実ディレクトリにして、rcm に配下を個別シムリンクさせる
  - package.json・lock ファイル・node_modules はリポジトリにコミットしない
    (Renovate が npm 依存の更新 PR を出すため。opencode 本体は standalone(`opencode upgrade`)で更新する)

## opencode

- カスタムツール(CLI ラッパー)は `host-private/config/opencode/plugins/<cli名>.ts` に置く
  - 例: ax-fetch.ts(ax CLI)、semble.ts(semble CLI)
- プラグインは V2 API(`Plugin.define({ id, setup })` + デフォルト export)で書く。
  V1 形式(名前付き export の関数)は V2 ではロードされない
- plugins/* は rcrc の COPY_ALWAYS 対象(実体コピー)。リポジトリ編集の反映は `rcup -B private`
  - シムリンクにしないのは、Bun のモジュール解決が実パス(dotfiles 側)の node_modules を
    見に行き `@opencode/plugin` が見つからなくなるため
- opencode.jsonc の permission キーは、プラグインが登録するツールID(`tool: { <キー>: ... }` のキー)と完全一致させる
- 設定変更は起動時にロードされるため、反映には opencode 自体の再起動が必要
- 本体は standalone インストール(`~/.opencode/bin`、brew には入れない)。初回は
  `curl -fsSL https://opencode.ai/v2/install | bash`(OpenCode 2 の公式スクリプト)。更新は次の 3 手順セット:
  1. `opencode upgrade`
  2. `opencode service restart`(常駐サービスは再起動まで旧バージョンのまま。実行中セッションが
     中断されるため、セッションを閉じたあとに実行する)
  3. `cd ~/.config/opencode && npm install`(`@opencode/plugin` を本体バージョンに合わせる)
- 版ずれチェックは毎日 9:00 の「OpenCode 版ずれチェック」automation(shell action、
  `scripts/check-opencode-drift.sh`)が担う。本体・サービス・runtime plugin の版がずれた、または
  取得できないとき macOS 通知+非ゼロ終了で履歴に残る。ずれ検知時は非破壊の 2 手順
  （`opencode upgrade` と `@opencode/plugin` の npm update）を自動実行して再突合する。
  service restart だけは自動化しない（セッション中断の影響が大きいため）
- Desktop は brew cask(`opencode-desktop`)。アプリ内で自動更新されるため brew upgrade での管理は不要
- automation の定義は `host-private/config/opencode/automations.json` で管理する。実体は opencode の
  DB にあるため、反映・新マシン構築時は `scripts/opencode-automations-sync.sh` を実行する
  - prompt の宛先は subagent 指定にする(ses_ ID はマシン固有。親セッション
    「opencode-automations-parent」は同期スクリプトが自動で確保する)
  - shell action は作成時にセッションでの承認が必要(HTTP からの無人作成は不可)
  - 定義を変えた場合は既存 automation を削除してから同期を再実行する
  - shell action のコマンドを変えるときは TUI での手動更新が必要（API からの無人作成・更新は不可）。
    たとえば 2026-12-20 に corpus 更新 automation（tabelog・bookmeter）の「qmd embed 失敗を
    echo で握りつぶす」を automations.json で非ゼロ終了に変えた。稼働側（opencode DB）への反映は
    既存 automation の削除と TUI での手動更新が残る
  - 「changedetection-stack 更新」automation は当該リポジトリの `scripts/update.sh` を呼ぶもので、
    定義は automations.json に含む（2026-12-27 に追加。実行対象リポジトリの管轄のため、
    dotfiles 側で中身を管理しない）
- 新マシン構築時は `~/.config/opencode` に package.json(依存: `@opencode/plugin`)を作成し
  `npm install` を実行する。バージョンは `opencode --version` に合わせる
- 新マシン構築チェックリスト（README の Install に含まれない部分）:
  1. 本体 standalone install（上の curl コマンド）
  2. `~/.config/opencode` に package.json + `npm install`
  3. changedetection MCP 用トークンをキーチェーンに登録: `security add-generic-password -a opencode -s opencode-changedetection -U -w "<1Password の ChangeDetection トークン>"`（2026-12-27 に 1Password Environment の FIFO マウントから移行。以後プロンプトなしで接続する）
  4. gwscli を導入して認可する。README Install の `npm install -g @googleworkspace/gwscli`（qmd と同じく mise node 配下の npm -g）のあと、`gwscli auth login "gmail send_message"` を手動実行（automationの結果連絡のメール送信認可。未実行だと異常時のメールが黙って失敗する）
  5. `~/.gitconfig.local` を手動作成（git identity の `[user]` セクションなど、マシン別・コミットしたくない上書き。無いと初回 commit が失敗する）
  6. `scripts/opencode-automations-sync.sh`（TUI を開いた状態で実行する。shell action はセッション承認が要る）
  7. Desktop は `brew install --cask opencode-desktop`（Brewfile に含まれる）
  8. Claude Code 導入後に `mise run setup` を再実行（semble MCP 登録）
  9. リポジトリ外データの復元: wiki 実データ（`~/Documents/llm-wiki`）、ryuzee・bookmeter・tabelog の corpus（`build_corpus.py` で再構築可。bookmeter・tabelog は `~/Documents/Default Project/` の export 元データの復元が先）、`host-private/config/qmd/index.yml.private.template`（バックアップから復元し、`mise run gen:qmd-config` を再実行。無いと bookmeter・tabelog の qmd 検索が効かなくなる。詳細は ADR-038）
- `mise.toml` の `@opencode/plugin` の pin は renovate が自動更新する(okhiroyuki/renovate-config)。
  runtime 側(`~/.config/opencode`)は本体更新の 3 手順セットの中で `npm install` により合わせる
- crit は private 専用。`crit install opencode` の出力を `config/opencode/commands/crit.md` に
  vendoring する（更新は一時dirで `crit install <agent>` を実行し、出力を**生のまま**上書きする。
  dprint fmt はしない。crit が生成した Markdown を fmt すると crit check の内容比較が常に
  不一致になり outdated を報告し続ける。これらのファイルは dprint.json の excludes で対象外）。
  注意: `crit install` は cwd 直下に `.opencode/`・`opencode.jsonc` を作る。rcup リンク先を
  実ファイルで置き換えることもあるため、実行後はリンクの状態と cwd の残骸を確認する。
  CLIリファレンススキルは `agents/skills/crit-cli/`（`~/.agents/skills` に展開。crit・crit-story も
  同様に vendoring）。
  プラグインは install物の V1 版を使わず V2 版（plugins/crit.ts）を使う
- 設定・状態は XDG 側（`~/.config/crit/config.json` と `~/.local/state/crit/`、2026-12-20 に
  `crit migrate-xdg` で移行済み。dotfiles 管理外）。vendoring 更新のあとは `crit check` で
  outdated を確認する。2026-12-20 時点で残る報告と理由（いずれも放置してよい）:
  - marketplace の SKILL.md: プラグイン(crit@crit 1.8.18)が独自に維持する最新版で、
    CLI テンプレートより新しい crit-web 手順を含む。CLI 0.25.1 がこれを outdated と誤判定する
  - `~/.agents/skills/crit`（github-copilot 判定）と `~/.agents/skills/crit-cli`（opencode 判定）:
    同一パスに codex とは別テンプレートが割り当てられる crit 側の仕様で、1 ファイルでは両立できない
- 本家 dig（dig@kuu-marketplace）は Claude Code ではプラグイン、OpenCode では上流 `dig/commands/dig.md` を
  `config/opencode/commands/dig.md` に vendoring する（AskUserQuestion は質問ツールに読み替え、TodoWrite は除去）。
  更新は一時dirで上流 dig.md を取得し差分を反映、その後 dprint fmt。基準ファイルは `scripts/upstream-drift/`
- vendoring の追随ずれは「上流スキルずれチェック（毎日9:15）」automation が検知する
  （`scripts/check-upstream-skill-drift.sh`。dig は上流ハッシュ基準、crit は CLI 版 vs GitHub latest）。
  通知が出たら上流の差分を確認して手動反映する。rules（thinking.md・review.md）は dig:dig の挙動に依存している

## 検証

- 変更後は `mise run lint` を実行する(dprint / yamllint / shellcheck / actionlint / gitleaks)
