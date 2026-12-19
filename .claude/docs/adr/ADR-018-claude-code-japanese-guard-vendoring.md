---
date: 2026-11-25
status: accepted
tags: []
models_considered: []
---

# Claude Code 日本語ガードの vendoring と運用判断

## 背景

dotfiles リポジトリに [minorun365/claude-code-japanese-guard](https://github.com/minorun365/claude-code-japanese-guard)（Apache License 2.0）を vendoring し、Claude Code の hook として導入した。以下は導入時の決定と計測結果である。

## 決定

- 本体を `claude/hooks/japanese-guard.py` に置き、`rcup -B private` で `~/.claude/hooks/` に symlink 配布する。`settings.json` には既存 hook と同じ `python3 ~/.claude/hooks/<名前>.py` 形式で登録し、upstream 更新時は差分を確認して反映する。（dotfiles コミット `af6dbc6`）
- upstream のテストは構造を変えずに保持し、参照パスだけ修正する。リポジトリ固有のテストはファイル末尾に追加し、コメントで upstream 由来ではないことを明示する。テスト構造を保つことで、upstream の更新差分を取り込みやすくする。（`e9351de`）
- hook 単体テストに加え、`settings.json` への登録と matcher を確認するテストを追加する。スクリプトのテストだけでは設定の登録漏れや matcher の誤記を検出できないためである。既存の `test_confluence_write_guard.py` にある `test_registered_in_settings` と同じパターンを使う。（`e9351de`）

## hook の挙動と計測結果

Stop hook は transcript を読み、最終回答が未書き込みの場合は最大 3 秒間、100 ms 間隔で再読み込みする。実装上は transcript 全体を読むが、計測対象中で最大の transcript（3.1 MB、582 エントリ）でも Stop 経路の実測は 21〜24 ms だった。この計測では実害が確認されなかったため、追加の性能対策は行わず upstream 実装を維持した。（計測は今回の導入作業で実施。関連コミット: `af6dbc6`、`e9351de`、`65a0113`）

また、Stop hook は回答本文の英字と日本語文字の比率を判定し、英語主体と判定した場合は `decision: block` で日本語への書き直しを促す。差し戻しは1ターンにつき1回までで、`stop_hook_active` により再実行を抑止する。コードブロック、URL、JSON 出力は判定対象外である。（upstream 実装の挙動として今回の作業概要で確認）

## 運用上の判断基準

vendoring した処理に性能上の懸念が出た場合は、まず実測する。実害が確認できなければ追加対策を加えず、upstream への追従性を保つため元の実装を維持する。今回の Stop hook 計測は、この判断基準を適用した事例である。

## 未確認事項

upstream の更新頻度や、追従時に使用するバージョン固定の方式は、今回の作業情報では確認できていない。

## 出典

- dotfiles コミット `af6dbc6`: hook 本体と settings 登録
- dotfiles コミット `e9351de`: テストと mise タスク
- dotfiles コミット `65a0113`: レビュー指摘の反映
- upstream: [minorun365/claude-code-japanese-guard](https://github.com/minorun365/claude-code-japanese-guard)

## 関連

- [doc-review フックの状態ファイル方式](ADR-008-doc-review-hook-state-file.md)
- AI ハーネス設定のパッケージ化評価（llm-wiki: wiki/research/harness-packaging-assessment.md）
