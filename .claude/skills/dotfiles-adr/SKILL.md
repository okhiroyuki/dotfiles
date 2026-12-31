---
name: dotfiles-adr
description: dotfiles リポジトリ内の決定を ADR として同じリポジトリの .claude/docs/adr/ に記録する。rcrc・rcm 設定、claude/・cursor/・config/・tools/・scripts/・host-private/ の構成・配布・運用を変える決定が対象で、「ADRを書いて」「この決定を残して」等で起動するほか、dotfiles の作業で決定が確定したときに記録を提案する。リポジトリ外の決定（会社業務・業務手順・外部インフラ・リポジトリ外ツールの採否・llm-wiki 運用単体）には使わない。
model: opus
---

# dotfiles-adr: dotfiles 内の決定を ADR に記録する

ADR（アーキテクチャ決定記録）は、このリポジトリ内のファイル・構成・配布・運用を変える
決定とその理由を、後から復元できる形で残す文書である。
このスキルは dotfiles リポジトリで作業しているときだけ読み込まれるプロジェクトローカルスキルで、
ADR の実体は `.claude/docs/adr/` に置く。qmd の `dotfiles-adr` コレクションで検索できる。

## 対象と非対象

- 対象: このリポジトリ内のファイル・構成・配布・運用を変える決定。rcrc、rcm の設定、
  `claude/`、`cursor/`、`config/`、`tools/`、`scripts/`、`host-private/`、
  `.claude/` 配下（このスキルを含む）。
- 非対象: リポジトリ外の決定。会社業務・業務手順、外部インフラ（NAS・SMB 等）、
  リポジトリ外ツールの採否、llm-wiki 単体の運用は llm-wiki に記録するか記録しない。
- 会社・案件・顧客に紐づくドメイン知識は ADR に書かない
  （[claude-config-scope](../../rules/claude-config-scope.md) と同じ線）。
  判断に迷うときは書かず、ユーザーに確認する。

## 手順

1. 採番と重複確認: `ls .claude/docs/adr/` で既存 ADR を一覧し、このディレクトリの中の
   番号の最大に 1 を足す。番号はリポジトリ内だけで一意にすればよく、llm-wiki 側の
   ADR 番号とは独立に採番する（CLI や設定での連携はしない）。
   短い番号だけの参照は、どちらの保管場所か分からなくなるため書かない。
   同じ論点の ADR が既にあるときは新規に作らず、その ADR に追記する。
2. 執筆前: `japanese-tech-writing` スキルを起動し、その規則に従う。
3. 本文: [template](references/template.md) の項目構成で書く。
   ファイル名は `ADR-NNN-スラッグ.md`（NNN は 3 桁、スラッグは英小文字とハイフン）。
4. 検査（MUST、fail-closed）: 書き込む前に本文を gitleaks に通す。
   本文を標準入力で渡し、このリポジトリの個人情報カスタムルールを使う:

   ```
   gitleaks stdin --no-banner --redact --config ~/dotfiles/tools/cli/llm-wiki/gitleaks.toml
   ```

   終了コード 0 がクリーン、1 が検知ありで、検知があれば書き込まない。
   0 と 1 以外は gitleaks 側の異常なので書き込まない。
   検査を通っても、トークン・個人情報・業務データが本文に含まれていないか目視点検する。
   該当があれば書き込まずにユーザーに確認する。
5. 配置とコミット: `.claude/docs/adr/` に置き、`git status` / `git diff` で確認してから
   git.md のルールに従ってコミットする。push はユーザーの明示的な承認があるときだけである。
6. 検索索引の更新: コミットの後に `qmd update && qmd embed -c dotfiles-adr` を実行する。
   update は全コレクションの再走査だが埋め込みはしない。embed は `-c` で絞り、
   ベクトルの無い・変わった文書だけを数秒で処理する。`-c` なしの `qmd embed` は
   他コレクションの未処理文書まで埋め込むため使わない。`-f` はモデル切替などで
   ベクトル空間がずれたときの再構築用で、gold eval が異常を出したときに回す。
   qmd が使えない環境ではこの手順をスキップしてよい。

## リンクの規律

- リポジトリ内の他の ADR へは相対リンク（例: `ADR-027-qmd-index-yml-template-generation.md`）。
- llm-wiki のページへの参照はリンクにせず、「llm-wiki: wiki/Concepts/例.md」という
  パスを本文に書く。wiki 側の移動で壊れないようにするためである。

## 自律で提案するとき

dotfiles の構成・配布・設定を変える作業が確定して終わったとき、llm-wiki への記録確認の
かわりに、質問ツールで本スキルでの ADR 記録を提案してよい。書き込むのはユーザーが選んだ
ときだけである。提案は対象と非対象の節の線を満たすときに限る。

## 成功基準

- 対象と非対象の節の線を満たす決定に対してだけ ADR を書いた
- 新規 ADR を既存の最大番号 +1 で採番し、既存 ADR との重複を確認した
- gitleaks 検査を通し、目視点検も済ませてから書き込んだ
- ファイル名と項目構成が template.md と一致する
- コミットまで済ませ、push はしていない
- コミット後に qmd 索引の更新を試みた（qmd が使えない環境ではスキップした）
