---
date: 2026-12-06
status: draft
tags: []
models_considered: []
---

# OpenCode本体のstandalone更新とautomationsの宣言管理

---

# OpenCode本体のstandalone更新とautomationsの宣言管理

## 状況

2026-12-06、「automations が消えてないか」という相談から調査した結果、本体が旧バージョン(v2.3.0、2026-11-15のstandaloneインストール)のまま常駐サービスが動いており、自動更新されたDesktop側のAutomationsビューが新機能のAPI(/api/experimental/automation)を叩いて404になっていた。AGENTS.mdは「本体はbrewで更新」と記載していたが実態はstandalone(~/.opencode/bin)で、記録・手順・実態が三方にずれていた。

## 決定

- 本体配布経路はstandaloneに統一する(brewにCLIを入れない。Desktopはbrew cask `opencode-desktop` のまま、アプリ内自動更新に任せる)
- 本体更新は3手順セット: ① `opencode upgrade` ② `opencode service restart`(実行中セッションが中断されるためセッションを閉じた後に) ③ `~/.config/opencode` で `npm install`(@opencode/plugin を本体版に合わせる)
- 版ずれ監視は毎日9:00のshell action automation(`scripts/check-opencode-drift.sh`)が担う。本体・サービス・runtime pluginの3版を突合し、ずれ/取得失敗時にmacOS通知+非ゼロ終了。更新・restartの自動実行はしない
- automations定義は `host-private/config/opencode/automations.json` を単一ソースとし、`scripts/opencode-automations-sync.sh` で実体(DB)に反映する。dotfilesでの管理対象は「OpenCode 版ずれチェック」「Renovate PR 巡回」の2件(changedetection-stack 更新は当該リポジトリ管轄)

## 根拠・仕様の覚え書き(2026-12-06時点)

- automationsの実体はサーバーSQLiteのDB状態で、設定ファイルには存在しない。新マシン/DBリセットで消失する
- prompt宛先は `to: {session}` か `to: {subagent}` のみ。subagent宛にも親セッションが必要("A prompt to a subagent needs a session to be its parent")。そこで同期スクリプトがタイトル `opencode-automations-parent` のセッションを自動確保して親にし、宣言ファイルからses_ IDを排除した
- shell actionは作成時にセッションでの承認が必要で、HTTP経由の無人作成は不可(ForbiddenError)。新マシンではTUIを開いた状態で同期する
- 突合は名前単位。定義変更時は既存automationを削除してから同期を再実行する
- automationのendpoint(`GET/POST /api/experimental/automation`)はlocationスコープ。他プロジェクトのセッション宛作成は当該セッションのprojectからは失敗する(HTTP POST + sessionID指定なら可能)
- Renovate巡回の宛先を既存セッションからsubagentに変えた理由: マシン固有のses_ ID依存を絶つため。毎回クリーンな文脈で走るのは好都合

## 関係

- runtime pluginのpin管理は [ADR-013](ADR-013-mise-npm-pin-renovate-manager.md) 。本体がbrew前提だった記述は今回standalone前提に修正した
- 「常駐プロセスは更新後の再起動まで旧バージョンのまま」は普遍パターン。今回のように新クライアント×旧サービスの404として現れるので、/api/info のversionと本体 --version の突合が診断の起点になる
- 追記(2026-12-15): automationの実行結果をスマホへ通知する経路を追加した(2つのshell actionスクリプトにntfy送信を追加、Renovate巡回のpromptにntfyツールでの要約送信を追加)。詳細は ntfyスマホ通知の仕組み（llm-wiki: wiki/Concepts/ntfy-phone-notification.md）

## 追記（2026-12-20）: dotfiles整合性点検を4件目のautomationに加える

管理対象は4件になった。3件目の「上流スキルずれチェック（毎日9:15）」は 2026-12-13 の
ADR-025 で追加され、本文の「管理対象は2件」の記述をここで訂正する。

4件目は「dotfiles整合性点検（毎週月曜9:30）」で、prompt型・subagent宛て。リポジトリの
構成整合性（文書と実装の乖離、パスの重複、rcupリンク越しの書き換え、EXCLUDES・配布、
PATH配線、新マシン構築フロー、git管理、エージェント定義の多重化、スクリプト・フック、
CI・pre-commit）を explore サブエージェント（点検指示ファイルの観点の数だけ）で並列点検し、統合して報告する。
無人実行のため修正はしない（報告と ntfy 通知のみ）。修正は対話セッションで採否を決めてから
行う。点検指示は scripts/dotfiles-consistency-prompts.md に置き、既知・対応済みの項目も
そこに維持する。

## 追記（2026-12-20・その3）: 定義対象は7件になった

corpus 更新（tabelog・bookmeter 週次）と bookmeter週次新刊チェックを automations.json に定義として追加した（2026-12-20 の点検で「ADR-033 が主張する週次更新が宣言ファイルに無い」と判明。実体は opencode DB にのみ存在していた）。bookmeter週次新刊チェックは session 宛て（ses_ ID 依存）から subagent 宛てに作り直し、ntfy 通知を足した。automation の名前は DB の既存名に合わせ、定義側に接尾辞を付けない（sync は名前単位で突合するため）。changedetection-stack 更新（2件）は当該リポジトリ管轄として automations.json には含めない。

## 追記（2026-12-20・その2）: 整合性点検の観点は積み上げ式に運用する

点検指示（scripts/dotfiles-consistency-prompts.md）の観点は固定ではなく、点検や日常の作業で見つかった
不整合のクラスを観点として追加して伸ばす。観点を追加するときは、その観点で直した項目を共通の
既知事項へ移す。観点の削除はしない。範囲が重なる観点は、統合工程で同一原因の指摘をまとめて扱う。

automation は実行のたびに点検指示ファイルを全読みするため、観点の追加はファイルの更新だけで
次回の実行に反映される。automation 側の prompt に観点数を固定で書かない（報告の観点数も
実行時にファイルから決まる）。観点11（公開内容と機微性）と観点12（外部ツールの提供機能の追随）を
2026-12-20 の点検で見つかったクラスとして追加した。

## 追記(2026-12-19): 版ずれチェックを準自動修復へ方針変更

この日の版ずれ(binary=2.5.1 / service=2.6.4 / plugin=2.5.1)への対処を機に、上の「更新・restartの自動実行はしない」を次のとおり改める。

- 版ずれには2方向あり、対処の破壊性が違う
  - サービスが先行(今回のケース) → 本体 upgrade + plugin 更新の非破壊2手順で揃う。service restart 不要
  - 本体が先行(本体だけ手動更新した直後など) → service restart が要り、稼働中セッションを中断する。ここだけ自動化しない
- そこで `scripts/check-opencode-drift.sh` を改修し、ずれ検知時に非破壊2手順を自動実行して再突合する。揃えばok(repaired)で終了、揃わなければ「service restart が必要」と通知して非ゼロ終了
- 実装上の発見: ③の `npm install` は lockfile(pin)があるため plugin が上がらない。実際には `npm update @opencode/plugin`(caret範囲内の最新へ)が必要
- 自動修復を導入した理由: 修復対象の大半が非破壊で済むこと、通知だけの運用だと毎回手動3手順が残ること。restart 自動化の安全判定(稼働セッションの有無)は未検証で、本次のリスクに見合わないため見送った

## 追記（2026-12-24）: 結果連絡をntfyからメールに一本化し、ntfyを廃止

- 連絡経路: すべてのautomationの結果連絡を `gwscli gmail send_message` に一本化した。宛先は ok.okada.hiroyuki@gmail.com、件名の接頭辞は `[OpenCode]`、本文は「状況/対処」構成とする。問題なし・変化なし・新着なしのときは送らない。詳細は wiki の「automationの結果連絡はメールで送る」を参照
- 生存確認: 定義対象に「automation 週次サマリ（毎週月曜10:00）」（shell型、`scripts/opencode-automations-weekly-report.sh`）を追加し、定義対象は8件になった。全automationの直近実行結果を1通にまとめてメールする
- ntfyの廃止: カスタムツール（`plugins/ntfy.ts`）と `"ntfy": "allow"` 許可、2つの監視スクリプトの notify_phone、3つの prompt のスマホ通知セクション、`~/.config/opencode/env/ntfy-topic` を削除した
- bash許可に `gwscli gmail send_message` と `gwscli gmail send_message *` を追加した（prompt型のsubagentが無人でメールを送れるようにするため）
- 反映手順の実測: prompt型は `opencode api patch` で action を差し替えた（PUTは拒否され、PATCHは通る）。shell型のPATCHは所有セッション以外からは承認待ちで失敗するため、automationを削除してから対話セッションのautomation作成ツールで再作成した（同期スクリプトは使わなかった）

## 追記（2026-12-28）: brew・mise・changedetection-stack を automations.json に収録

前の節まで「changedetection-stack 更新は当該リポジトリ管轄として automations.json には含めない」と書いていたが、2026-12-27 に方針を変えた。定義を宣言ファイルに揃えると、新マシン構築時に `scripts/opencode-automations-sync.sh` を実行するだけで自動化を復元できるようになるためである。

- 追加した定義: 「Homebrew 日次更新・掃除」「mise 月次メンテナンス（毎月1日9:30）」（4dd059a）、「changedetection-stack 更新」（879e0ca）
- changedetection-stack 更新は当該リポジトリの `scripts/update.sh` を呼ぶだけで、中身は dotfiles 側で管理しない
- 本文と 2026-12-20 追記の「含めない」は、この追記をもって訂正する。定義対象は 8 件から 11 件になった
