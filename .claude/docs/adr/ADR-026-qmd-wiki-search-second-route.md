---
date: 2026-12-16
status: draft
tags: []
models_considered: []
---

# wiki検索の第2ルートとしてqmd+Qwen3埋め込みを試験運用する

# wiki検索の第2ルートとしてqmd+Qwen3埋め込みを試験運用する

## 決定

llm-wiki 検索の第2ルートとして `qmd`（現 `@tobilu/qmd` 2.9.0。決定時点の表記は `tobi/qmd`）＋Qwen3-Embedding-0.6B(ローカルGGUF) を試験運用する。第一正本は現行の `llm-wiki search`(semble=bekko-static＋完全一致補完) のまま維持する。

- OpenCode: `host-private/config/opencode/plugins/qmd.ts` に `qmd_vsearch` / `qmd_search` カスタムツールを追加(semble.ts と同型)
- Claude Code: `claude/rules/llm-wiki.md` に「semble で見つからないときは `qmd vsearch`」の第2ルート規律を追記
- モデル指定: `~/.config/qmd/index.yml` の `models.embed` に `hf:Qwen/Qwen3-Embedding-0.6B-GGUF/Qwen3-Embedding-0.6B-Q8_0.gguf`。**環境変数 `QMD_EMBED_MODEL` は無視された**ので設定ファイルで指定する
- `llm-wiki` CLI への組み込みは見送り(試験運用のため)。-claude でも qmd は PATH 上にあるので直接実行できる

### 追記（2026-12-20）: CLI への組み込みを実施

試験運用の結果、埋め込み検索の精度と速度が semble の正本を上回ることが実測されたため、`llm-wiki` CLI に qmd を組み込んだ。現行は wiki 範囲の JSON 検索の既定エンジンが qmd vec（`--engine auto`）で、semble は raw/・全体の範囲と qmd が使えないときのフォールバックである。本 ADR 決定節の「CLI 組み込みは見送り」は試験運用時点の記録であり、現行の運用はこの追記が正である（README の「qmd の埋め込み検索」節と [ADR-015](ADR-015-wiki-search-vocabulary-translation-over-embeddings.md) の第一正本記述も同様に試験運用時点のもの）。

## 背景

qmd は 2026-07-31 に semble へ置き換え済み(`dc77f01`)だが、ユーザーの記憶にある「エンベディングが重い」を再検証した。重さの正体は (1) 全量再埋め込み、(2) ハイブリッド検索時の3モデル同時ロード(query-expansion-1.7B 約1.2GB＋reranker-0.6B＋embeddingモデル)。GPU(Metal)がUIと取り合いになり「Macが固まる」体感と整合する。

## 実測(gold評価セット 7クエリ、wiki 78ページ)

| エンジン                  | top1    | top5    |
| ------------------------- | ------- | ------- |
| qmd + Qwen3-0.6B          | **5/6** | **6/6** |
| qmd + embeddinggemma-300M | 2/6     | 4/6     |
| semble (bekko-static)     | 2/6     | 5/6     |

- [ADR-015](ADR-015-wiki-search-vocabulary-translation-over-embeddings.md) の既知失敗3ケースのうち、「PRDを書くとき」「prd-writerのbaseline合わせ」は Qwen3 で top1 正解。「コマンド出力を節約したい」は10位で到達
- embeddinggemma は「英語最適化」とREADMEに書かれるが実体は100+言語の多言語モデル(JMTEB Avg 70.59)。日本語はそこそこ効くが、Qwen3 に明確に負けた
- qmd の BM25(`qmd search`)は日本語の助詞入り自然文をほぼ拾えない(`rtkを使う方式` → 0件)。単語単位のキーワードは効く

## コストの実測

| 項目                            | embeddinggemma-300M   | Qwen3-0.6B   |
| ------------------------------- | --------------------- | ------------ |
| 初回全量embed(1932チャンク相当) | 3分22秒(1683チャンク) | **11分55秒** |
| モデルのディスク                | 318MB                 | 610MB        |

- `qmd embed` は未使用の query-expansion-1.7B(1.2GB)まで pull してくる
- `qmd vsearch` でもクエリ時に vec/HyDE 展開が走り、query-expansion-1.7B がロードされる(reranker は未ロードで確認)
- 差分更新(embed --force なし)は新規・変更分だけなので日次コストは小さい見込み

## 未解決点

- 普段運用での負荷体感(クエリ時の1.7Bロードが頻発して重いか)。`lex:` 付きの構造化クエリで展開を回避できるかは未確認
- キャッシュに落ちた未使用モデル(query-expansion 1.2GB)の扱い
- 第2ルートで十分なら `llm-wiki search` への統合、不十分なら削除を判断する

## 2026-12-16 追記: vec-onlyモードでtop1 6/6・0.7秒に改善

- `qmd query "vec: <query>" --no-rerank`(クエリ展開・リランクなしの純ベクトル検索)は、`vsearch`(vec/HyDE展開あり)より**速く正確**だった: top1 **6/6**(vsearchは5/6)、実時間 0.69秒(vsearchは3.32秒)
- 小規模wikiでは1.7Bによるクエリ展開がノイズ源になっていた。このモードでは展開モデルがロードされず、クエリ時のメモリスパイクもQwen3の約610MBだけ
- 「未使用モデル」としていた query-expansion-1.7B は vsearch 時に使われる(訂正)。vec-only運用では不要だが、BM25/ハイブリッドを併用するならキャッシュに残す
- OpenCodeプラグイン(`qmd.ts`)とClaudeルール(`rules/llm-wiki.md`)はvec-only方式へ変更済み

## 2026-12-18 追記2: 実wiki gold 6クエリのqmd benchで6/6、資源実測を追加

- gold セット（`tools/cli/llm-wiki/search_evals.json` の6クエリ）を `qmd bench` fixture 化し、Qwen3-0.6B と embeddinggemma を同条件で比較した: vector R@1 は Qwen3-0.6B **1.000（6/6）**、gemma **0.333（2/6）**。hybrid は 0.833 で vector を下回り、vec-only 運用を再確認
- 資源実測（`/usr/bin/time -l`）: wiki 157チャンク再embed は Qwen3-0.6B 41秒・gemma 10秒。ピークメモリは両者約1.3GB、CPU時間はほぼ同等。ディスクは gemma 334MB / Qwen3-0.6B 639MB
- 合成コーパス（2000文書・干渉49:1）では gemma が Qwen3-0.6B を上回ったが、実wikiに転送しなかった。詳細は research: qmd日本語埋め込みベンチ比較（llm-wiki: wiki/research/qmd-japanese-embedding-benchmark.md） と concept: 埋め込み評価の転送性（llm-wiki: wiki/Concepts/embedding-benchmark-corpus-transferability.md）

## 関連

- [ADR-028: qmdの埋め込みモデルをQwen3-Embedding-4Bに差し替える](ADR-028-qmd-embed-qwen3-4b.md) — 4B への差し替えを検証したが A/B ベンチで有意差がなく、**0.6B を維持**する決定を撤回付きで記録
- [ADR-027: qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する](ADR-027-qmd-index-yml-template-generation.md) — この ADR で設定した index.yml の配布方式を、共有ymlのping-pongコミット問題を受けて変更した
- [ADR-015: llm-wiki検索の意味検索はembeddingでなく語彙翻訳で補う](ADR-015-wiki-search-vocabulary-translation-over-embeddings.md) — 再検討トリガーに到達し今回の実測をした
- [ADR-016: sembleの埋め込みモデルを日本語対応bekko-static-embeddingに差し替える](ADR-016-semble-japanese-embedding-bekko.md) — semble側のbekkoは静的埋め込みで別物。bekko-embedding-v1-a8m(ModernBERT版)はGGUFがあるがqmd内蔵ではファミリー外
