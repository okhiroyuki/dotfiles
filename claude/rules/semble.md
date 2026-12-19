---
description: コード検索はgrepではなくsembleを使う
---

## Code Search

- コードベース内の該当箇所を探すときは、grep や Read での総当たりではなく semble を使う
- MCP クライアントのツールが使える環境ではそちらを優先する。Claude Code の
  `mcp__semble__*` は引数が `repo`、OpenCode の plugin ツール
  （`semble_search` / `semble_find_related`、`host-private/config/opencode/plugins/semble.ts`）
  は引数が CLI と同じ `path` である
- CLI を直接使う環境では `semble search` CLI を使う。コマンド構文・ワークフローは
  `semble` スキルに従う
- grep は「特定の文字列を全リポジトリで完全に洗い出す」ときだけ使う（例: リネームした関数の全呼び出し元）
