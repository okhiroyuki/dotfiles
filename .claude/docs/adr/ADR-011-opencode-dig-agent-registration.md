---
date: 2026-11-14
status: draft
tags: []
models_considered: []
---

# OpenCode 側への dig エージェント登録と dig 定義の現状整理

# OpenCode 側への dig エージェント登録と dig 定義の現状整理

## 背景

review.md の文書レビュー手順は、統合したレビュー指摘を採用するか確認する質問（採否質問）を `dig:dig` に渡す設計になっている。しかし OpenCode では dig がサブエージェントとして登録されておらず、`Unknown agent: dig:dig` で失敗した。採否質問をその場しのぎで自作したが、dig 本来の「突っ込む」質問づくりには劣るため、恒久的な対処が必要だった。

dig の定義は既に複数箇所に存在していた。今回の対処にあわせて、定義の全体状態も確かめた。

## dig 定義の現状（2026-11-14 時点）

1. **外部プラグイン** kuu-marketplace dig 3.0.1（Claude Code・user scope で有効）。AskUserQuestion で 2〜3 問/ラウンド、plan ファイルへの書き込みを必須とする。名前空間付きコマンド `/kuu-marketplace:dig` としてのみ到達可能で、実質休眠している
2. **自作スキル** `~/dotfiles/claude/skills/dig/SKILL.md`。日本語・1 問ずつ・ファイルを編集しない・`disable-model-invocation: true`・model: opus。rules（thinking.md / review.md）の前提に合うのはこちら
3. **OpenCode エージェント**（今回新規作成）`~/dotfiles/host-private/config/opencode/agent/dig.md`。SKILL.md を参照して手順を実行する subagent
4. プラグイン同梱の Cursor 版 SKILL.md（未使用）

`/dig` の名前衝突は実害がない。Claude Code では同名の衝突時に skill が command ファイルに優先する。プラグインコマンドは名前空間付きで登録されるため、素の `/dig` は自作スキルを指す。この確認はドキュメント由来であり、`claude -p` による実機テストは OAuth セッション切れで未実施である。

## 決定

`~/dotfiles/host-private/config/opencode/agent/dig.md` を新規作成した。`~/.config/opencode/agent/dig.md` に symlink を張った。管理方式は既存エージェントと同じである。

- 本文は `~/dotfiles/claude/skills/dig/SKILL.md` を参照して手順・フォーマット・成功基準に従う
- サブエージェントとしての制約（ユーザーに直接質問できない・ファイルを編集しない・質問は 1 問ずつ返す）を埋め込んだ
- 採否質問用の 4 制約（質問に番号を付けて選択肢に記号を付ける、変更前→変更後の書き換え案を添える、推奨選択肢に「（推奨）」の印を付けて選択肢のあとに推奨理由を書く）も埋め込んだ
- model は `opencode-go/glm-5.3`。skill は opus を指定しているが、OpenCode 側のプロバイダに opus が存在しないための代替である
- 変更（2026-11-14）: model を `opencode-go/glm-5.3-flash` へ下げた。dig は低頻度で出力も質問文だけであるためである。重い掘り下げでは、subagent 呼び出しの model 引数で上書きできる

プラグインは現状維持とする。ドキュメントの仕様上は外しても `/dig` の挙動は変わらないが、自作スキルの派生元として参照価値がある。

## 理由

- エージェントを登録すれば review.md の手順変更が不要で、Claude Code と OpenCode の両方で dig フローが閉じる
- skill 側に `disable-model-invocation` を残せば「ユーザー明示起動のみ」という設計が保たれる。実際、OpenCode でも一覧から消えるだけで、明示指定なら Skill ツールから読み込めることを確認した
- 採否質問の制約を呼び出し元から毎回渡すのではなく、エージェント定義側に持たせて規定動作にした

## 恒久的な学び

- OpenCode では `disable-model-invocation: true` のスキルも、明示指定なら Skill ツールで起動できる。一覧から隠れるだけで、起動が拒否されることはなかった
- Claude Code では `/コマンド` の名前衝突時に skill が同名 command ファイルに優先する。プラグインコマンドは `/プラグイン名:コマンド名` で名前空間化される。今回の判断はドキュメント由来で、実機確認は未実施
- OpenCode のエージェント実体は `~/dotfiles/host-private/config/opencode/agent/` に置く。`~/.config/opencode/agent/` に symlink を張るのが、この環境の管理方式である

## 結果

- subagent `dig` を起動して SKILL.md の参照解決を確認した（配線確認済み）
- OpenCode での review.md の採否質問フローは次回から `dig` エージェントで回る
- 未解決: review.md の `dig:dig` 表記と OpenCode の実際の ID `dig` のずれはそのまま残してある。Claude Code 側で `dig:dig` が有効であることの確認も未実施である

## 関連

- dig を vendoring 再評価のトリガーに書いた調査は AIハーネス設定のパッケージ化評価と現時点での見送り判断（llm-wiki: wiki/research/harness-packaging-assessment.md）
- レビュー実施の手順は [レビューとevalの手順書統一](ADR-005-review-eval-procedure-orchestration.md)

## 変更（2026-12-13）

ローカル適応版（agent 登録と中継方式）は廃止し、本家 dig:dig プラグインへ統一した。決定の詳細は [ADR-025](ADR-025-dig-upstream-unification.md) を参照。この ADR の「プラグインは現状維持とする」「OpenCode agent の登録」は ADR-025 が置き換える。OpenCode の dig agent は削除済み。
