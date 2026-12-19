---
date: 2026-08-23
status: draft
tags: []
models_considered: []
---

# opencodeのrtk統合はBashフックでの透過的書き換えを採用

## 決定

opencode で rtk(コマンド出力圧縮プロキシ)を利用する方式として、カスタムツール登録ではなく `tool.execute.before` フックによる Bash コマンドの透過的書き換えを採用した。

- 実装: dotfiles リポジトリ `host-private/config/opencode/plugins/rtk.ts`
- 書き換え対象: `ls` / `rg` / `git diff|log|status|show|blame`(パイプ・リダイレクト・`&&` 等を含まない単一コマンドのみ)
- シェルメタ文字(`;` `&` `|` `<` `>` バッククォート `$()` を含むコマンドは書き換えない(permission 迂回と出力破壊の防止)
- rtk は `Bun.which` で解決した絶対パスで呼び、非対話シェルでの PATH 不在に耐性を持たせた
- `RTK_PLUGIN_DISABLE=1` で無効化するキルスイッチ付き
- カスタムツール登録ではないため opencode.jsonc の permission キー追加は不要

## 却下した案: カスタムツール型(ax-fetch.ts 方式)

明示的な `rtk` ツールとして登録しても、モデルは内蔵 Read/Bash/Grep を優先して呼ぶため使用が不安定になり、トークン削減効果が散発的になる。rtk の本質は「出力の透過的な横取り」であり、Claude Code で `rtk hook claude` を使っているのと同じ設計に合わせるのが自然。

## 検証結果

- bun による 20 ケース(書き換え 9 / 非書き換え 11)のテスト: 全合格
- 終了コード伝播: `rtk rg` 不一致時 exit 1(rtk は exit code を壊さない)
- `tree` は未インストールのため対象外、test/lint 系は出力の意味が変わるリスクがあり対象外

## 運用上の注意

- rcup の COPY_ALWAYS は内容差分がある場合に上書き確認プロンプトを出し、非対話実行では skip される。プラグイン更新後の反映は手動 cp か対話 rcup が必要
- 設定反映には opencode の再起動が必要
