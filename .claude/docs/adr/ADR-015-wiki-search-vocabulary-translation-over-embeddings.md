---
date: 2026-11-23
status: accepted
tags: []
models_considered: []
---

# llm-wiki検索の意味検索はembeddingでなく語彙翻訳で補う

## 決定

`llm-wiki search` の品質改善は、embedding による意味検索の導入を見送り、**検索語の語彙翻訳と top-k を読む運用**で補う。実装は llm-wiki スキルの Query 規律とした（コミット 3ec95d3）。再検討のトリガーは「正解ページが top-k から漏れる失敗が増えたとき」。

## 背景

search_eval で既知失敗3ケース（コマンド出力を節約 / PRDを書くとき / prd-writerのbaseline）が残った。semble の類似度は語の一致に寄り、抽象クエリはスコアが飽和して関係ないページと同点になる。

embedding 導入を検討し fastembed 0.9.1 を実機で確認した結果:

- 本体は軽量（ONNX・torch 無し・依存20パッケージ）だが、**対応41モデルに日本語専用モデルがゼロ**
- 日本語は多言語モデル経由で 0.5〜2.4GB。paraphrase-multilingual-MiniLM は 128 トークン打ち切りで長文書に使えない
- 日本語小型モデル（ruri 級）を使うには torch 経由になり、逆に重い
- どのモデルが調剤・電子処方箋まわりの語彙で当たるかは実測まで不明

## 根拠（実測）

- 失敗2ケースの正解ページは top-k 内にあった（ADR-001 rank2、ADR-002 rank3/5/8）
- タイトル語彙に翻訳したクエリは top-1・top-2 に当たった（「rtkはBashコマンドをフックで書き換える」→ ADR-001 top1）

## 運用

- 検索語はページタイトル・サマリーの語彙（具体名・動作・対象）に翻訳して投げる
- top1 が無関係でも top-k を読んで判断する
- top-k 全体が無関係なら語彙を変えて1回だけ問い直す
- 品質は `tools/cli/llm-wiki/search_eval.py` のゴールドセット（既知失敗3ケース含む）で追跡する

## 適用コミット

_89443e6_（search既定範囲をwikiに絞る）と _3ec95d3_（スキルに検索語の翻訳規律）。

## 参照

- [ADR-014: 文書レビューの指摘範囲を観点ごとに絞る](ADR-014-doc-review-finding-scope-by-perspective.md)
- 正本: `tools/cli/llm-wiki/search_evals.json`、`claude/skills/llm-wiki/SKILL.md`

## 2026-12-16 追記: 再検討トリガーに到達し第2ルートを試験運用

- gold評価セットでの実測により、正解が top-k から漏れる失敗の代替手段として、qmd＋Qwen3-Embedding-0.6B（ローカルGGUF）を第2ルートに試験導入した（top1 5/6・top5 6/6。semble は top1 2/6・top5 5/6）
- 本 ADR の方針（語彙翻訳＋top-k を読む運用）は第一正本のまま継続する。詳細とコスト実測は [ADR-026](ADR-026-qmd-wiki-search-second-route.md)
