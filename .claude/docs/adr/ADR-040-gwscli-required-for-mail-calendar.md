---
date: 2026-12-27
status: accepted
---

# メール・カレンダーの操作は gwscli 経由を必須とする

## 背景と問題

エージェントが Gmail やカレンダーを操作するとき、経路が指定されていないと生の
API 呼び出しやブラウザ自動化など、別の手段に流れる余地があった。

gwscli の使い方を扱うスキルは `~/.config/opencode/skills/gwscli` に存在する。
ただしスキルはタスクに合うときだけ description マッチでロードされる仕組みで、
description も「login・version 確認・headless 実行の安全手順」向けに書かれて
いる。そのため、メール・カレンダーの操作が毎回 gwscli に向かう保証は
スキル側にない。

既存の `claude/rules/` 配下のルールファイル（zat.md、web-access.md など）は、
「いつ何を使うか」の経路指定を常時コンテキストに載せる仕組みとして運用されて
いる。

## 検討した選択肢

- gwscli スキルの description を書き換える。スキルのロードは
  description マッチが条件なので、トリガー自体は強化できる。ただしスキルは
  gwscli CLI が `skills install` で配布する形式であり（未確認）、手編集は
  再配布時に上書きされる恐れがある。
- 新しいスキルを作る。skill-management の判断基準の「カスタムインストラク
  ション（CLAUDE.md）では足りないか」に対して、rules ファイルで足りるため
  不採用とした。

## 決定

1. `claude/rules/gwscli.md` を作成し、メール・カレンダー操作は必ず
   `gwscli` 経由で行うことを定めた。別経路（生の API 呼び出し、ブラウザ
   自動化）は使わない。
2. ルールは経路指定だけに絞り、使い方（認証、headless 環境での安全手順、
   出力のパース）は既存の gwscli スキルに委譲した。同じ内容を 2 箇所で
   保守しないためである。
3. `claude/CLAUDE.md` の「ツール利用」に `@rules/gwscli.md` を追加した。

## 結果

コミット `9a2f12d` でルールファイルと CLAUDE.md への import を追加した。
ルールは OpenCode と Claude Code の両方で読まれるグローバル指示経由で配布
されるため、1 ファイルで両ハーネスに効く。運用上、メール・カレンダーの操作
が gwscli に向かうかの実効果は、運用後に確認する事項である。

## 運用上の注意

- 対象をメールとカレンダーに限定している。Drive・Chat・Docs などへ広げる
  ときは、この ADR と `claude/rules/gwscli.md` の両方を更新する。
- 手順の詳細を rules 側に書き始めると、スキルとの重複が発生する。rules は
  経路指定に留める。
