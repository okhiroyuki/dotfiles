---
date: 2026-11-23
status: accepted
tags: []
models_considered: []
---

# sembleの埋め込みモデルを日本語対応bekko-static-embeddingに差し替える

## 決定

`zshenv` で `export SEMBLE_MODEL_NAME="hotchpotch/bekko-static-embedding-v1"` を常時指定する(dotfiles コミット f970b62)。既定モデル(minishlab/potion-code-16M-v2)は英語・コード特化の model2vec で日本語クエリが弱い。

**2026-11-23 のコードレビュー追記**: `scripts/install-semble.sh` の semble は `==0.7.3` でピン留めし、CLI と MCP 登録(`uvx --from "semble[mcp]==0.7.3"`)を同一版に揃える(dotfiles コミット c0599b3)。Renovate の customManager(dotfiles renovate.json、pypi datasource)がスクリプト内の pin を自動更新する。MCP 登録は「get で既存ならスキップ」から「user スコープを明示した remove+add の常時再登録」に変更した。理由: `claude mcp add` は既存登録があると失敗するため、スキップ設計では pin を上げても `~/.claude.json` の登録済みコマンド文字列が更新されない(実測で確認)。分岐はスタブテスト `scripts/test_install-semble.sh`(`mise run test:install-semble`)で検証する。

## 背景

- semble(MinishLab)の GitHub issues に multilingual・日本語関連の言及はゼロ。公式は「モデルを載せ替える拡張ポイント」だけ用意している(`SEMBLE_MODEL_NAME` 環境変数、model2vec 互換の静的埋め込みを指定)
- OpenCode 側は `plugins/semble.ts` が CLI を spawn し子プロセスがサーバーの環境を引き継ぐ、Claude Code 側は settings.json の `env` キーが使える、という2経路があったが、ターミナル・非対話シェル両方を1点でカバーする zshenv を採用(2026-11-23 の会話で選択)
- 動いている OpenCode バックグラウンドサービスは起動時の環境変数を保持するため、反映は次回起動から

## 2026-12-18 追記: bekko-embedding-v1-a8m/a25m のGGUFが qmd 直指定で動くが精度不足

- bekko-embedding-v1-a25m-GGUF（公式、137MB、ModernBERT）を qmd 2.9.0 の `index.yml` で直指定すると、node-llama-cpp 3.22.3 で正常に読み込まれて動作した（ADR-026 記載の「ファミリー外で動かない」は「動かない」ではなく「qmd のプロンプト形式から外れる」が正確な意味に更新）
- 実測（日本語合成コーパス400文書・40クエリの qmd bench、vector）: bekko-a25m R@1 0.375（本来の使い方に寄せた接頭辞なしパッチ適用時。既定の接頭辞付きでは 0.275）。同条件の embeddinggemma は 0.775 で、bekko は軽さに比べ精度不足
- 接頭辞パッチは dist/llm.js の `formatQueryForEmbedding`/`formatDocForEmbedding` に bekko URI 分岐を足す数行。恒久化には upstream への提案か llama-server 経由のリモート埋め込みが現実解
- node-llama-cpp 側の mean pooling・BOS バグ（#674/#683）は 2026-11月に修正済みで、ModernBERT 系GGUFの動作阻害は解消している
- 詳細は research: qmd日本語埋め込みベンチ比較（llm-wiki: wiki/research/qmd-japanese-embedding-benchmark.md）

## 検討した選択肢

1. **hotchpotch/bekko-static-embedding-v1(採用)**: 多言語静的埋め込み。公開静的モデル中で多言語検索最高精度を主張。model2vec 互換で semble にそのまま載る
2. **minishlab/potion-multilingual-128M**: 公式の多言語版。日本語は効くがランキングの集中度で bekko に劣った
3. **トークナイザー自作**: `model2vec distill(vocabulary=...)` で語彙を差し替えられる。日本語×コード識別子のハイブリッド語彙はまだ誰も公開しておらず未開拓の打ち手

## 実測(dotfiles で比較)

- 日本語クエリ「レビュー指摘を記録する処理」: potion-code-16M-v2 は README 等の無関係ヒット混入、potion-multilingual-128M は doc-review 関連に集中、bekko はさらに集中(無関係 hook を含まない)
- 混合クエリ「textlint のルールチェック」: 3モデルとも textlint.ts/textlint-ai-words.sh を上位に。bekko の絶対スコア・分離が最良
- 純英語クエリ: 明確な劣化なし

## 運用上の注意

- モデルを変えるとリポジトリ×モデルごとにインデックス再構築が走る
- 「トークナイザーを直すと日本語が効く」話は実在する: hotchpotch さんが日本語静的埋め込み(static-embedding-japanese、JMTEB で mE5-small に肉薄)と bekko を語彙から作っている。model2vec 側の distill も vocabulary 差し替えに対応

## 純粋な検索レイテンシの比較(CLI vs MCP)

Claude Code への導入を検討したときの実測(dotfiles、bekko モデル、ウォーム状態):

| 経路                    | 1コール       | 備考                                                                   |
| ----------------------- | ------------- | ---------------------------------------------------------------------- |
| CLI(都度 spawn)         | 約 0.5 秒     | モデルロード+インデックス走査が毎回発生                                |
| MCP(`semble[mcp]` 常駐) | 0.01〜0.03 秒 | 初回のみ +1.7 秒(モデル・インデックスロード)、以降メモリ常駐。RSS 45MB |

- Claude Code には user スコープで登録済み: `claude mcp add semble -s user -- uvx --from "semble[mcp]" semble`。設定は `~/.claude.json`(Claude Code が自分で書き換えるファイルで dotfiles 管理外)に書かれるが、登録手順は `scripts/install-semble.sh`(`mise run install:semble`)にコード化済み(dotfiles コミット 51fb4fa)。さらに `mise run setup` の依存に入れた(dotfiles コミット 52bf518)ため、新マシンでは README の Install 手順をなぞるだけで登録される
- OpenCode は `plugins/semble.ts`(サーバー側 spawn・permission 配線済み)のまま。頻度を考え MCP 化の利得が小さい
- MCP ツールの引数は CLI と非互換: 検索対象は `repo`(CLI は `path`)。`claude/rules/semble.md` を MCP 優先・CLI フォールバックに更新(dotfiles コミット 1bfa163)
- 測定上の注意: MCP の tools/call は引数違いでも JSON として正常返答するため、実測の前に `isError` と返答内容の実データ性を確認する(初回計測ではバリデーションエラーを「高速」と誤測定した)

## 再検討トリガー

- bekko の日本語クエリ失敗(正解が top-k から漏れる)が増えたら
- トークナイザー自作(日本語×コード語彙の distill)を試す価値が出たら
- **次回の seemle リリース時に Renovate の pin 更新 PR が上がるかを確認する**: customManager の抽出・pypi lookup は 2026-11-23 にローカル dry-run(`npx renovate --platform=local --dry-run=full`)で実証済み。`semble==` と `semble[mcp]==` の両箇所が depName semble として抽出され、PyPI の 0.7.3(現行 pin と同版)で updates 空となったため PR なし=正しい挙動。未実証は「新版リリース時に PR が作られる」の最後の1段階のみ。**マシンへの反映は自動化済み**: Renovate がマージした pin は、対話シェル起動時の不一致チェック(`zsh/configs/semble-pin.zsh`)が検知して install-semble.sh を再実行する(dotfiles コミット 608d063)。`mise run setup` はフォールバック

## 関連

- [llm-wiki検索の意味検索はembeddingでなく語彙翻訳で補う](ADR-015-wiki-search-vocabulary-translation-over-embeddings.md) — fastembed に日本語モデルがなく語彙翻訳を採用した件。semble 側は model2vec 互換の多言語モデルが存在するため結論が異なる

## 2026-11-27 追記: semble pin 更新の Renovate グループ化

**根本原因**: semble pin は `scripts/install-semble.sh`(3箇所: `uv tool install semble==X` / `uv run --with semble==X` / `uvx --from semble[mcp]==X`)に加え `scripts/test_install-semble.sh`(期待値4箇所)にも書かれる。Renovate customManager は `managerFilePatterns: /^scripts/install-semble\.sh$/` のみを追跡し、テスト側 pin は手動同期だったため、dotfiles PR #339(semble 0.7.3→0.7.4)で `scripts/install-semble.sh` だけが上がりテスト期待値が残って `test:install-semble` が失敗した(`FAIL: claude不在: ログに「uv tool install semble==0.7.3」がない`、別タスクの cancelled は連鎖)。応急処置として PR ブランチに `test: sembleのバージョンpinを0.7.4に合わせる`(702450a)を push した。なお `zsh/configs/semble-pin.zsh`・`mise.toml` `eval-semble-model`・`scripts/eval-semble-model.py` は `scripts/install-semble.sh` から `sed -n 's/.*semble==\([0-9.]*\).*/\1/p'` で pin を動的に読み、バージョンをハードコードしていない。テスト pin の同期が唯一のドリフト源だった。

**決定(2026-11-27, dotfiles PR #341)**: `dotfiles/renovate.json` で semble 更新をグループ化し、pin 置き場を1PRにまとめる。

- customManager `managerFilePatterns` に `/^scripts/test_install-semble\.sh$/` を追加(両ファイルを同一 `matchStrings` `semble(?:\[mcp\])?==(?<currentValue>[0-9][0-9.]*)` / `depName semble` / `datasource pypi` で抽出)
- `packageRules` に `matchPackageNames: ["semble"], groupName: "semble"`(branch `renovate/semble`、PR タイトル「Update dependency semble to vX」相当)
- customManager の `description` を実態(3箇所+テスト期待値)に修正。従来文は「CLI と MCP 登録の2箇所」とずれていた

**検証**: `renovate-config-validator` 通過、`dprint` 通過、pre-commit hook 通過、PR CI `check` 通過。ローカル `npx renovate --platform=local --dry-run=full`(renovate 45.1.0, LOG_LEVEL=debug)で **semble 7件(install 3 + test 4)が `branchName renovate/semble`、`currentValue 0.7.3 → newVersion 0.7.4`, `updateType patch`, `replaceString` `semble==0.7.3`/`semble[mcp]==0.7.3`, `sourceUrl github.com/MinishLab/semble`** を確認。共通 preset `okhiroyuki/renovate-config` の `:approveMajorUpdates` との衝突なし(0.7.3→0.7.4 は patch)。

**留保**: local dry-run のため実GitHubでの `renovate/semble` 作成・rebase・既存 `renovate/semble-0.x`(#339)との衝突、最終PRタイトル/bodyは未実測。PR #341 は main 未マージ。`matchStrings` は `==` 固定書式のみ。main 反映後の実 semble 更新PRで `renovate/semble` グループを確認する(既存「次回の semble リリース時に…PRが上がるかを確認する」の完了)。あわせて 2026-11-27 時点で semble は **0.7.4** が最新(本PR #339 で更新)。同ページ「再検討トリガー」の `seemle` は `semble` の誤記。

**2026-11-27 追記2: 実GitHubで確認(#341 マージ後)**: PR #341 を main にマージ(`d0081d8`)し、Dependency Dashboard #5 の手動実行チェックボックスで Renovate を再実行すると、**PR [okhiroyuki/dotfiles#342](https://github.com/okhiroyuki/dotfiles/pull/342) が branch `renovate/semble` で作成**。タイトル「chore(deps): update dependency semble to v0.7.4」、`semble 0.7.3 → 0.7.4`, `mergeable=MERGEABLE`, `mergeStateStatus=CLEAN`, **変更ファイルは `scripts/install-semble.sh` + `scripts/test_install-semble.sh`(テスト期待値pin同時更新)**、本文 `updateType patch`, `Automerge: Enabled`。CI `check` は **pass**。→ グループ化 + test追跡は**実運用で機能**(上記留保の実GitHub未実測を解消)。`renovate createdInVer 44.262.1`。**既存の `renovate/semble-0.x`(#339、手動pin同期コミット 702450a あり)は同時に残存**(dry-run 当時の留保どおり。#342 と重複。Renovate の次回処理で #339 の rebase/クローズ、または手動クローズが要る。グループ化は #339 が発生済みだったため今回は新ブランチを並べた形)。**Automerge 有効**(shared preset `:automergeMinor` 等)のため、CI pass 後 Renovate が #342 を自動マージする可能性がある(発動時点では OPEN のまま)。

**2026-11-27 追記3**: **#342 は Renovate の Automerge で実際に main に自動マージされた**(`state=MERGED`, `mergedAt=2026-11-26T23:27:57Z`)。重複していた旧 **#339(`renovate/semble-0.x`)は `gh pr close ... --comment` でクローズ**(superseded by #342、手動pin同期 `702450a` も不要化。ブランチ自体は削除していない)。この時点で open の semble PR は**無し**(`renovate/semble`・`renovate/semble-0.x` ともに非open)。**semble pin は 0.7.4 が main**。
