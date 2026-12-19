---
date: 2026-11-14
status: draft
tags: []
models_considered: []
---

# レビューエージェントの本文はホスト間で揃えない

## 状況

dotfiles では同じ役割のレビュー・llm-wiki エージェントの定義が `claude/agents/`・`cursor/agents/`・`host-private/config/opencode/agent/` の3箇所にある。frontmatter（tools / model / permission）と本文がホストごとに異なる。2026-11-14 のリポジトリ見直しで、本文の差がホストの実行機構の差ではなく、別々の時期に編集した結果であることが確認された（llm-wiki-search の cursor 版だけ検索語のクォート規則がある、review-doc-reader の opencode 版だけ指摘範囲の記述が狭い、など）。

3箇所は rcm が別々の宛先（`~/.claude` / `~/.cursor` / `~/.config/opencode`）にリンクするため、1ファイルの共有はできない。

## 決定

本文をホスト間で揃えない。frontmatter はホスト固有のまま、本文の差異を受け入れる。生成スクリプト、CI による本文一致チェックのどちらも導入しない。

### 根拠

- 各ホストの権限表現・ツール名が異なり、frontmatter とセットで意味を持つ。本体更新のたびに挙動が変わるので、近似を1箇所にまとめる保守の価値が薄い
- 揃える場合も、生成スクリプトの維持か、16個×2組の手動同期と CI チェックの負担が残る
- レビュー基準がホストごとにずれる恐れはあるが、実害は確認されていない

## 結果

- 既存の差分は修正しない
- 片側だけを編集して基準がずれても、ホストごとの差として許容する
- 追記（2026-12-20）: 本文差の許容範囲は「スタイル差」までとする。機能追加・基準変更（2026-12-19 のシークレット検査ワークフロー、spec の統合ルール 16、eval-judge の報告項目など）は3ホストへ反映する。片側だけに入った基準差は、style ではなく反映漏れである。2026-12-20 の点検で cursor・opencode 側に漏れた3件を反映した
- 追記（2026-12-20・点検の残）: 次の差分はホスト固有の意図的なものとして記録する。① cursor 版 llm-wiki-record は本文を一時ファイルに書いて `--body-file` で渡す（claude/opencode は heredoc `--stdin`。Cursor のシェル実行制限への対策）。② opencode 版 llm-wiki-record は「新規作成以外の書き込み禁止」を permission（edit: deny・bash 許可リスト）で代替している。③ explore は claude にだけ定義があり、OpenCode automation は OpenCode ビルトインの explore 相当に依存する（リポジトリ外への暗黙依存）。④ 検索語・引数の単一引用符規律は cursor 版由来のシェルインジェクション防止で、2026-12-20 に claude・opencode の search・record にも反映した（record の本文渡し方式は①のままで差分を残す）
