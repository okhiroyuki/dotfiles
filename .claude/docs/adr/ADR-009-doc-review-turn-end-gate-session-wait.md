---
date: 2026-11-13
status: draft
tags: []
models_considered: []
---

# doc-reviewのターン終了ゲートをsession.idleイベントからsession.waitへ移行

# doc-reviewのターン終了ゲートをsession.idleイベントからsession.waitへ移行

## 背景

OpenCode V2 プラグイン（`host-private/config/opencode/plugins/doc-review.ts`）のターン終了ゲートは、`session.idle` イベントを購読し、ゲートスクリプト（`doc-review.py gate`）が exit 2 を返したら `ctx.session.synthetic` でレビュー確認メッセージを注入する設計だった。実機テストしたところ、書込前ゲートと状態記録は正しく動くのに、ターン終了の注入だけが無言で発火しなかった。

## 切り分けの過程

1. 最初の疑いはイベント形状の誤りだった。V2 の `session.idle` は `{ type, data: { sessionID } }` で、セッション識別子は `data` 配下にある。プラグインは `e.properties?.sessionID ?? e.sessionID ?? "default"` と読んでおり、常に `"default"` にフォールバックして `prompt_id: "0"` でゲートを呼び、fail open して無音だった。これを `e.data?.sessionID` に直しても届かなかった
2. 型フィルタを外した無フィルタ購読で実機のストリームを観測した。`session.text.*` / `session.tool.*` / `session.step.*` / `permission.*` / `shell.*` は届くのに、`session.idle` と `session.status` だけが複数回のターン終了で一度も届かなかった。サーバーは v2.2.7 desktop
3. テストハーネス（`doc-review.test.ts`）の `event.subscribe` が idle イベントを一切流さない設計だったため、ターン終了ゲート経路が丸ごと未検証のまま通っていた。バグが実機でだけ発覚した原因

## 決定

ターン終了の検出をイベント購読から `ctx.session.wait` へ移行する。プロンプトフック内でターン番号を進めたあと、非同期タスクとして `await ctx.session.wait({ sessionID })` を起動し、実行完了（ターン終了）でゲートスクリプトを走らせる。exit 2 なら `ctx.session.synthetic` でレビュー確認を注入する。同一ターンの複数回注入は `nudged` セットで抑止する。実装は `turnEndWatch`。

## 理由

- `session.idle` はスキーマにもドキュメントにも存在するが、実機では配信されない。ドキュメントどおりのAPIに依存したままではゲートが恒久的に機能しない
- `session.wait` は実行完了で解決するため、イベント配信の不具合に依存しない。プロンプト時点でランが開始しているため、待機はターン終了までブロックする
- 書込前ゲートと状態記録（`execute.before` / `execute.after`）は top-level `sessionID` を持つため影響を受けない。壊れていたのは idle 購読だけ

## 恒久的な学び（OpenCode V2 プラグイン実装の落とし穴）

- V2 のイベントペイロードは `data` 配下にデータを持つ。top-level や `properties` ではない。型定義は `@opencode/client/dist/promise/generated/types.d.ts` が一次情報
- `session.idle` は v2.2.7 desktop 実機で未配信（バグの疑い。opencode への報告候補）。ターン終了に反応したいプラグインは `session.wait` を使う
- プラグイン内の `console.error` はサーバーログ（`~/.local/share/opencode/log/opencode.log`）に出ない。実機デバッグは `/tmp` への `appendFileSync` で観測するのが確実だった
- ホットリロード（プラグインファイルの変更検知）でプラグイン内メモリ（ターンカウンタ）がリセットされ、リロード前に記録された状態ファイルのキー（`sha256(sessionID:turn)`）と衝突しうる。サーバー再起動では起きない
- テストハーネスがイベントを流さない設計だと、その経路が未検証のまま出荷される。ハーネスは実機と同じ形状のイベントを流せる必要がある
- 2つのゲートは同じ閾値でも判定対象が違う。書込前ゲートは「書き込もうとしているテキスト」、ターン終了ゲートは「ディスク上の最終本文の変更量」。スキル起動後の推敲で字数が縮むと、前者は発火したのに後者は不発になる

## 結果

- 実機でターン終了注入を確認した（日本語529字の未レビュー文書でゲート exit 2 → 注入 → `mark` で記録）。全観点合格
- テスト21件合格。ターン終了ゲート3件は `session.wait` を解決可能なテストハーネスで検証している
- コミット: c391190（data.sessionID 修正）、c2f8e2e（wait 方式へ刷新）、9c98bfd（テスト刷新）

## 関連

- 状態ファイル方式の基礎は [doc-reviewフックの状態ファイル移行](ADR-008-doc-review-hook-state-file.md)
- レビュー実施の手順は [レビューとevalの手順書統一](ADR-005-review-eval-procedure-orchestration.md)
- 未解決: `session.idle` 非配信は opencode 本体のバグ疑い。`report` スキルでの報告を検討
