---
date: 2026-12-18
status: draft
tags: []
models_considered: []
---

# qmdの埋め込みモデルをQwen3-Embedding-4Bに差し替える

> **2026-12-18 撤回**: 下の A/B ベンチ(`qmd bench`、10 クエリ)で 4B は 0.6B に対して有意な改善を示さなかった(vector top1 8/10 vs 9/10、MRR 0.88 vs 0.95)。むしろ 0.6B がやや上だったため、**0.6B に戻して運用する**。以下の本文は検証経過として保持する。実測コスト表の値(4B での再埋め込み時間など)は参考値。

## 決定

llm-wiki 検索ルート(qmd)の埋め込みモデルを `Qwen3-Embedding-0.6B-Q8_0` から `Qwen3-Embedding-4B-Q4_K_M` に差し替える。`~/.config/qmd/index.yml` の `models.embed` を 1 行変更するだけで、プロンプト整形は qmd が同ファミリとして自動対応する。

## 背景

ADR-026 で qmd+Qwen3-0.6B を試験運用した結果、日本語検索は既存の embeddinggemma や semble(bekko-static) より正確だった。より大きい同ファミリのモデルで品質を上げられるかを検証した。

- qmd がプロンプト整形を自動調整するのは embeddinggemma と Qwen3-Embedding の 2 ファミリのみ(`dist/llm.js` の `isQwen3EmbeddingModel`、URI に `qwen.*embed` が見えるかで分岐)
- MTEB Multilingual 平均は 0.6B 64.3 / 4B 72.3 / 8B 75.4。中間サイズは存在しない(0.6B / 4B / 8B の 3 段)

## 代替案を却下した理由

- **日本語特化の ruri-v3(cl-nagoya)**: JMTEB では最強クラスだが、GGUF はコミュニティ変換(`Targoyle/ruri-v3-310m-GGUF` 等)のみで ModernBERT ベースのため llama.cpp での読み込みが保証されない。仮に読めても URI に `qwen` が見えないため qmd が embeddinggemma 形式のタスク接頭辞を付け、ruri の期待するクエリ形式と合わず品質が落ちる。qmd 内蔵では実用にならない([ADR-016](ADR-016-semble-japanese-embedding-bekko.md) と同じファミリー外問題)
- **8B**: 品質はさらに高いが、後述の実測で 4B の速度/メモリが十分と判明したため却下
- **リモート埋め込み(OpenAI 互換)**: `models.embed` に `http://...#model-id` と `embedOptions` で対応するが、ローカル完結の現運用からは今回は見送り

## 実測(2026-12-18、Mac 16GB、wiki 62 ファイル / 157 チャンク)

| 項目                                | 0.6B Q8_0   | 4B Q4_K_M                       |
| ----------------------------------- | ----------- | ------------------------------- |
| 全再埋め込み                        | (未測定)    | **4分45秒**                     |
| embed 時の最大メモリ(RSS)           | —           | **3.2GB**                       |
| クエリ応答(vsearch、ウォーム)       | 2.1〜4.0 秒 | **1.2〜2.4 秒**                 |
| クエリ応答(コールド/セッション初回) | —           | 11.4 秒(2.3GB のディスクロード) |
| index.sqlite                        | 17.6MB      | 25.2MB(次元増 1024→2560)        |
| モデルのディスク                    | 610MB       | 2.3GB                           |

- 応答時間の大半は node/llama.cpp の起動で、モデル計算の増分は体感に乗らない。大きいモデルが誤差範囲で速く出たのは起動後の処理構成の差
- コストは初期化(全再埋め込みと初回コールドロード)に集中し、常用の体感は 0.6B と変わらない
- メモリは常駐せず、qmd プロセス実行中のみ確保される。embed 時に絞るには `qmd embed --max-batch-mb` / `--max-docs-per-batch` を使う

## A/B ベンチ(2026-12-18 追記、`qmd bench`、gold 10 クエリ)

| バックエンド          | 0.6B Q8_0        | 4B Q4_K_M    |
| --------------------- | ---------------- | ------------ |
| vector top1 / top3    | **9/10** / 10/10 | 8/10 / 10/10 |
| vector MRR            | **0.95**         | 0.88         |
| hybrid top1 / MRR     | **0.8** / 0.9    | 0.7 / 0.82   |
| vector 平均レイテンシ | **85ms**         | 424ms        |

- 差異は q10 の 1 クエリのみ(0.6B が top1、4B が 3 位)。残り 9 クエリは両モデルで同じ順位。10 クエリの 1 件差で有意とは言えず、方向も 4B に不利
- 小規模 wiki(60 ページ・短文)では 0.6B で十分。4B/8B の多言語スコア差(MTEB 64.3→72.3)は、長文・大規模コーパスの文脈で効く差で、この規模では現れない
- 既知の失敗ケース「コマンド出力を節約したい」(ADR-015)は両モデルで top1 正解。ADR-026 の vec-only 6/6 と同じ水準
- fixture は 10 クエリ(ADR-001/002/005/014/016/019/026/027、renovate-ci-failure-linter-major)。日々の wiki 成長で再測定する価値はある

## 運用上の注意

- 埋め込みモデルを変えたら必ず `qmd embed -f` で全再埋め込み(ベクトルはモデル間で非互換)。4B→0.6B への復帰は config を 1 行戻して `qmd embed -f` のみ
- qmd は mise shim 経由だとアクティブ node(24.22.2)ではエラーになり、`mise exec node@26.15.0 -- qmd ...` が必要(dotfiles 側の配管で要確認)
- (2026-12-20 追記) 上記は解消済み。node を固定せず最新の qmd を動的に解決するラッパ `tools/cli/qmd/qmd` を PATH 最優先に置いた（[ADR-033](ADR-033-corpus-diff-fetch-qmd-wrapper.md)）

## 関連

- [ADR-026: wiki検索の第2ルートとしてqmd+Qwen3埋め込みを試験運用する](ADR-026-qmd-wiki-search-second-route.md) — この ADR で導入した 0.6B を 4B に更新した(その後 A/B で 0.6B に戻した)
- [ADR-027: qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する](ADR-027-qmd-index-yml-template-generation.md) — モデル指定を書き換えた index.yml の配布方式。テンプレート(`scripts/gen-qmd-config.sh`)側にも差し替えを反映する必要あり
- [ADR-016: sembleの埋め込みモデルを日本語対応bekko-static-embeddingに差し替える](ADR-016-semble-japanese-embedding-bekko.md) — ModernBERT 系 GGUF が qmd/llama.cpp のファミリー外である点の先例
- [ADR-015: llm-wiki検索の意味検索はembeddingでなく語彙翻訳で補う](ADR-015-wiki-search-vocabulary-translation-over-embeddings.md) — 日本語検索品質検証の出発点
