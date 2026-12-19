---
date: 2026-11-12
status: draft
tags: []
models_considered: []
---

# doc-reviewフックの判定をtranscript解析から状態ファイル方式へ移行

## 背景と問題

PR #308（dotfiles）で、まとまった日本語文書の執筆前に `japanese-tech-writing` スキルの起動を強制し、Stop 時に文書レビューを提案するフックを実装した。当初の実装は、transcript を解析して「このターンで書き込んだ `.md`」と「スキル起動の有無」を判定していた。その後のコードレビューで、この判定方法には構造的な弱点があることが分かった。

- transcript は非同期に書き込まれるため遅延する。直前の Skill 呼び出しがまだ記録されていないと、フックは誤ってブロックする。逆に、書き込んだ直後のファイルが未記録だと、内容を確かめずにそのまま書き込まれる。この挙動は公式ドキュメントに明記されている
- PreToolUse は毎回 transcript 全行を O(n)で走査するため、長いセッションでは書き込みのたびに遅延が体感される
- matcher の `|` 区切りは完全一致リストとして評価されるため、`MultiEdit` には一致しない
- サブエージェントとメインで `session_id` が共有されるため，transcript ベースでは状態を分離できない

## 決定

判定を transcript 解析から、PostToolUse フック自身が記録を保つ状態ファイル方式へ移行する。実装は `claude/hooks/doc-review-state.py` である。

1. PostToolUse フックが、書き込みツールと Skill の `tool_input` を状態ファイルに記録する。パスは `$TMPDIR/claude-doc-review/<sha256(session_id:prompt_id)>.json` である。対象ツールは `Write|Edit|MultiEdit|NotebookEdit` と `Skill` で、PreToolUse と Stop フックは状態ファイルを読むだけにする
2. Skill の記録はメインエージェント（`agent_id` なし）に限定する。サブエージェントのスキル起動は、メインが起動した証拠にならないためである
3. 書き込みは `agent_id` に関係なく記録する。除外すると「サブエージェントに書かせればレビューを回避できる」という別経路が生まれる
4. フックは、ターン識別子があるのに状態ファイルがない場合をターン開始直後とみなし、スキル未起動の大きな書き込みをブロックする。識別子が取れないときだけ、判断できないとして fail open する
5. スキル名の比較は `rsplit(":")[-1]` で行い、名前空間付きの名前にも対応する
6. `flock` の取得に失敗したら更新を中止する。起動時に、1 時間より古い状態・ロック・一時ファイルを掃除する
7. `mark` コマンドは、保存先のシンボリックリンクを拒否する。一時ファイルを `O_NOFOLLOW|O_EXCL` で作り、`os.replace` で配置する。これにより、悪意あるチェックアウト内のリンク経由で任意ファイルを上書きされる経路を遮断する

## 理由

- 公式ドキュメントに「transcript は in-memory の会話より遅延しうる」と明記されている。確定的に取りこぼす前提を「強制」として使うのは不適切である
- フック入力に `session_id` / `prompt_id` / `agent_id` が来るため、ターン境界とエージェントの区別を自前で取れる
- 状態をファイルで持つため、Claude Code（Python hooks）と OpenCode（TypeScript plugin）の両方から同じ状態を再利用できる。実際に `host-private/config/opencode/plugins/doc-review.ts` が同一の状態ファイルを使う

## 結果

- テスト 30 件（`claude/hooks/test_doc_review.py`）が、ターン分離・エージェント分岐・閾値境界・不正 JSON からの回復・symlink 対策を検証している
- コードレビュー2 回のうち「修正必須」は symlink 経路の 1 件に収束し、対応済みである

## 追記（2026-11-13）: OpenCodeプラグインのサブエージェント対応を実機で確認した

OpenCode 側プラグイン（`doc-review.ts`）について、実機での確認結果と実装を追記する。

- サブエージェントのツール呼び出しでも `execute.before` / `execute.after` は発火する。日本語 455 字の `.md` 書き込みがフックで止まることで確かめた
- サブエージェントの判別には agent の mode を使う。ツールイベントは `agent: Agent.ID` を持ち、`Agent.Info.mode` は `subagent` / `primary` / `all` のいずれかである。起動時に `ctx.agent.list()` で mode が `subagent` の agent を一覧化し、フックからは Set 参照で同期判定する
- `execute.before` は同期的に throw してツールを止める必要があるため、async な判別をフック内で行わない。async にするとブロックが働かなくなる
- 書き込みは `ctx.session.get({ sessionID })` の `parentID` で親セッションを取り、親の状態キーに記録する。これでサブエージェントの成果物が、メインのターン終了チェックのレビュー対象になる
- Skill の記録はサブエージェント分を行わない。メインの「起動済み」証拠にならないためである
- ターン番号はプラグインのメモリ上にしかない。プラグイン起動後に始まったセッションは prompt フックで turn が進むが、それより前のセッションは turn 0 のまま残る。ターン途中の再起動では提案が漏れ得るが、次に同じ文書を書いた時に全文差分として再度提案されるため、対応しないことを決めた

実機確認の方法として、次の 2 点も記録しておく。

- プラグインは `COPY_ALWAYS`（実体コピー）で配備されるため、リポジトリ編集の反映には `rcup -B private` が必要である。変更後の再読み込みは watcher が自動で行う
- プラグインのプロセスからは直接のファイル書き込みが拒否される。検証用の出力は、状態スクリプト経由でマーカーを状態ファイルの `written` に積む方法で行った

## 追記（2026-11-14）: レビュー確認を同じターンで繰り返さない仕組みをOpenCodeプラグインへ移植

Claude 側には「同じターンで聞いたレビュー確認を gate が再要求しない」という修正があった（dotfiles d9152b3）。これを OpenCode 側プラグイン（`doc-review.ts`）へ移植した（dotfiles 3a0f10a）。

- `question` ツール（crit を含む選択肢の質問）の完了を `execute.after` で検出し、状態スクリプトの `ask` モードに payload を中継する。crit を含むかどうかの判定と `asked` への記録は `doc-review-state.py` 側が担当し、プラグインは判定ロジックを持たない。状態ファイルを再利用する既存設計と同じ分業である
- サブエージェントの質問は記録しない。ユーザーに直接聞けないため、メインの確認済み証拠にならない（Claude 版と同じ契約）
- `doc-review.py gate` は Claude 側の修正時に既に `asked` を参照して停止するため、プラグイン側は記録を足すだけで挙動が揃う
- テストは `crit` 記録・`crit` なし・サブエージェント・記録済みターンの注入抑制と次ターンの再注入の 4 件を追加し、全 26 件が合格した

## 関連

- 実装は dotfiles リポジトリの `claude/hooks/doc-review*.py`。PR #308 の後継コミットは 3c4da13、b0bf0c5、aa3eac3、2a1f7b5
- [レビューとevalの手順書統一](ADR-005-review-eval-procedure-orchestration.md) の手順に従って、本件のコードレビューを実施した
- OpenCode プラグイン版のターン終了確認が `session.idle` イベント配信の不具合のため `session.wait` 方式へ移行した経緯は [ターン終了確認のsession.wait移行](ADR-009-doc-review-turn-end-gate-session-wait.md)
