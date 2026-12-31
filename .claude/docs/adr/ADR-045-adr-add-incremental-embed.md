---
date: 2026-12-31
status: accepted
---

# ADR の追加・更新時に dotfiles-adr コレクションの埋め込みを増分更新する

## 背景と問題

2026-12-31 の wiki 健康診断で、qmd の `dotfiles-adr` コレクションの埋め込みが旧モデルのまま残っている実害が見つかった。gold eval で正解 ADR のうち 3 件が top-10 にも入らず、`qmd embed -f -c dotfiles-adr` の強制再構築（41 文書・106 チャンク・26 秒）で 6/6 から 100% に回復した。wiki コレクションは `llm-wiki search` が毎回 update と embed を走らせるためこの劣化が起きないが、wiki 以外のコレクションには自動的な再構築経路が存在しない。

埋め込みの鮮度ずれには 2 種類ある。文書の追加・変更に伴う部分ずれと、モデル切替に伴うベクトル空間全体のずれである。前者は増分 embed で数秒の処理で直る。後者は増分 embed では直らない。既存文書にベクトルが記録されている限り処理対象にならず、当日の実測でも増分 embed は 30 文書のみを処理して、残り 11 文書の旧ベクトルを残した。対処を週次 automation の強制再構築にする案もあった。モデル切替は不定期で、変更がない週の embed は不要な GPU 負荷になるため、採用しなかった。

## 決定

1. ADR の追加・更新のコミット後に、dotfiles-adr スキルの手順 6 で `qmd update && qmd embed -c dotfiles-adr` を実行する。更新を書いた直後のタイミングで部分ずれを解消するためである。
2. 埋め込みは `-c` で絞った `qmd embed -c dotfiles-adr` だけを回す。`qmd update` はコレクション絞り込みに対応しないため全コレクションの再走査をするが、埋め込みは行わないので短時間で終わる。裸の `qmd embed` は他コレクションの未処理文書（当日実測で 1557 ハッシュ）まで処理を始めるため使わない。
3. `-f` 付きの強制再構築は、モデル切替によるベクトル空間のずれを gold eval が検知したときに限って実行する。ずれの検知は search_evals_adr.json の gold eval が担うため、週次 automation は設けない。
4. `qmd` が使えない環境では手順 6 をスキップしてよい（fail-open）。埋め込みが欠けても gold eval が劣化を検知できるためである。

## 結果

当日中にスキル手順への追加を済ませ、`qmd embed -c dotfiles-adr` が既存ベクトルに対して即返ること（「All content hashes already have embeddings.」の出力）を確認した。gold eval の異常検知からの `-f` 再構築の実効性は、次回のモデル切替時に確認する（要確認）。

## 運用上の注意

- gold eval は手動運用である。実行するまではずれに気づかない期間が残る。
- llm-wiki 側の wiki コレクションにはこの手順を適用しない。`llm-wiki search` が毎回最新化するため重複になる。

## 関連

- [ADR-026-qmd-wiki-search-second-route.md](ADR-026-qmd-wiki-search-second-route.md)
- [ADR-027-qmd-index-yml-template-generation.md](ADR-027-qmd-index-yml-template-generation.md)
- [ADR-036-dotfiles-adr-repository-management.md](ADR-036-dotfiles-adr-repository-management.md)
- llm-wiki: wiki/Concepts/wiki-retrieval-health.md
