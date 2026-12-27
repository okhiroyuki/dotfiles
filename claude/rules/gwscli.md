---
description: メール・カレンダーなどGoogle Workspaceの操作は必ずgwscli経由で行う
---

## メール・カレンダー（Google Workspace）

- Gmail のメール操作（検索・読み取り・送信・下書き・ラベル）とカレンダー操作（予定の照会・作成・更新・削除）を扱うときは、必ず `gwscli` 経由で行う。生のAPI呼び出しやブラウザ自動化など別経路を使わない
- `gwscli` の使い方（認証、headless環境での安全手順、出力のパース）は `gwscli` スキルに従う
- 認証エラーで失敗したときは、スクリプト内で `gwscli auth login` を実行せず、ユーザーに手動ログインを依頼して待つ
- 書き込み・破壊的操作の確認（HITL）は `gwscli` スキルの手順に従う
