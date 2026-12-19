---
date: 2026-09-22
status: draft
tags: []
models_considered: []
---

# tantekiスキルの導入と文書系スキルの使い分け

## 経緯

iwasa-kosui/tanteki（日本語文書を構成から整えて産出するエージェントスキル）を環境に入れるかを検討した。作者は信頼できるため供給元リスクは論点から外し、/dig で役割範囲→導入形態→境界明文化→textlint体制→検証の依存関係を1つずつ解決した。

## 決定

- **役割範囲**: PRD は prd-writer 専任。tanteki は prd-writer 未対応の設計書・ADR・手順書・調査報告の産出系に限定する。tanteki の固有価値は「文書種別ごとの役割知識・産出ワークフロー・textlint 合格条件」であり、既存の推敲・レビュー規範（japanese-tech-writing / cognitive-load-docs / doc-reviewer / writer エージェント）を置き換えるものではない
- **導入形態**: `gh skills install iwasa-kosui/tanteki tanteki --scope user --agent claude-code` で ~/.claude/skills 直入れ（dotfiles 管理外。管理外スキルの前例は scapple 等あり）。main 追従の方針のためバージョン固定はせず、更新は `gh skills update`。再現性のため setup-claude.sh に冪等ガード付きで追加した
- **境界の明文化**: rules/tanteki.md を新規作成し CLAUDE.md に import。description マッチは能動依存なので、常時読み込みのルールで「産出は tanteki / PRD は prd-writer / 文単位推敲は japanese-tech-writing / wiki内ADRは llm-wiki」を MUST 化し、忘却と PRD 二重発火を同時に防ぐ
- **textlint 二重体制**: opencode プラグイン（tools/textlint, ai-writing 系プリセット）= 編集時の自動検査、tanteki 同梱 lint.mjs（preset-japanese 系）= 産出時の合格条件。矛盾時はユーザーに確認し、確認できないときは産出時の合格条件を優先する
- **検証**: evals.json 形式への移植はしない（サードパーティの eval 保守コストが見合わない）。実戦テスト1本（実設計書を tanteki に書かせ doc-reviewer と併用で品質確認）を常用の関門にする

## 後日談（2026-12-19 追記）

tanteki は `3f72e4c` で廃止し、日本語産出の規範は japanese-tech-writing スキルに統合した。`rules/tanteki.md` の削除と、setup-claude.sh の tanteki 再導入処理の削除（`186265e`）も同時に済んでいる。この ADR の決定・導入形態の記述は当時の記録であり、再現手順としては使えない。

## 却下した案

- **dotfiles/claude/skills への取り込み（vendoring）**: バージョン固定・再現はできるが更新が手動取り込みになる。信頼できる作者の未改変利用なら管理コストが見合わない
- **rules 無しで description 任せ**: PRD 競合を既知事故として放置することになる
- **writer / doc-reviewer エージェントに tanteki を組み込み**: 文単位担当の writer に tanteki を持たせると責務が濁る
- **textlint をどちらかに統一**: タイミングも役割も異なるため統一コストが実益を上回る

## 学び

- CLAUDE.md の @import 連続行は句読点がないため、textlint の sentence-length で1文とみなされる。import を1行追加すると行分の文字数が合算され上限100を超える（5行84字→6行102字で発覚）。セクション見出しで分割して解消
- pipefail 下の `cmd | cut | grep -q` は grep の早期終了で SIGPIPE を起こし得る。冪等判定は一覧を一度変数に受け、awk で最後まで読む。一覧取得失敗と未導入も分離する

## 関連

- [prd-writerの依存スキル読み込みは執筆前に行い、evalで挙動を検証する](ADR-002-prd-writer-dependency-skill-before-writing.md) — 同型の読み込み競合を rules の MUST 化で防いだ前例
- [opencodeのrtk統合はBashフックでの透過的書き換えを採用](ADR-001-opencode-rtk-hook-plugin.md) — 同一環境の hook/plugin 判断例
