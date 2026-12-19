---
date: 2026-12-19
status: draft
tags: []
models_considered: []
---

# 個人データ系qmdスキルをhost-private配置にする

# 決定

個人データを扱う qmd 検索型スキル（`bookmeter-cooper`、`tabelog-cooper`）は、`claude/skills/` ではなく `host-private/claude/skills/` に置く。対象は、自分の読書記録や口コミなど、コミット・再配布しない個人データを参照するスキルである。

## 背景

`bookmeter-cooper` は当初、全マシン共通領域の `claude/skills/` に作成した。個人データを参照するスキルは private マシン専用の `host-private/` 配置が適切であり、先行していた `tabelog-cooper` と統一した（2026-12-19）。コーパス（`references/` 配下の感想・投稿全文）は `.gitignore` 対象とし、リポジトリには SKILL.md・scripts・evals のみを追跡させる。

## 運用手順

1. 配置: `host-private/claude/skills/<スキル名>/` に置く。evals は引き続き rcup 配布外とし（[ADR-017](ADR-017-skill-evals-not-deployed-via-rcup.md)）、eval は host-private 側の配信元にある `evals/evals.json` を読む
2. 配布: 私用マシンで `rcup -B private` を実行すると `host-<name>/` がホスト規約で選ばれ、リンクが張られる（rcm の host 規約。`.claude/rules/rcm.md` を参照）
3. qmd: private な collection は public テンプレートには書かず、`host-private/config/qmd/index.yml.private.template`（コミット対象外）に置く。`scripts/gen-qmd-config.sh` がこれを public テンプレートの `collections:` 直後に連結して `~/.config/qmd/index.yml` を生成する（[ADR-038](ADR-038-qmd-private-collections-separate-template.md)）。その後 `qmd update` を実行する。内容が同一のファイルは再埋め込みされない
4. 更新フロー: CLI（`tools/cli/bookmeter`、`host-private/tools/cli/tabelog`）で全件取得 → `build_corpus.py` で corpus 再生成 → `qmd update && qmd embed -c <collection>`。bookmeter の CLI だけ共有側に置いている（公式サイトの読み取りという共用性の高い機能のため。tabelog は投稿取得で本人アカウントに依存するため host-private 側に置く）

### 追記（2026-12-20）

手順 3 は ADR-038（2026-12-19）の決定で置き換えた。旧手順（public テンプレートのパスを host-private 側に向けて生成）は private パスを public リポジトリに露出させるため、使ってはいけない。手順 2 の「`rcup -d $HOME/dotfiles/host-private` を使う一時指定」も rcm の host 規約の理解と合わないため、`rcup -B private` の方式に訂正した。手順 4 の bookmeter CLI の所在は誤記で、実体は `tools/cli/bookmeter` である。

## build_corpus.py のテスト方式

スキル配下の corpus 生成スクリプトには、CLI の単体テスト（`test_bookmeter.py`・`test_tabelog.py`）と同形式の `test_build_corpus.py` を置く。`SourceFileLoader` でスクリプトをロードし、`CORPUS`/`INDEX` を一時ディレクトリへ差し替えて `main()` を実行する。ネットワークは使わず、`--data-dir` でサンプルの CSV / raw JSON を渡す。検証項目は、レビューID・bid によるファイル命名、（感想なし）/（本文なし）マーカー、安定ハッシュID、差分更新時の不要ファイル清掃、引用符を含むタイトル・店名の JSON エスケープである。JSON エスケープは、タイトル内の `"` で YAML フロントマンダが壊れ、qmd がそのファイルを索引から除外する事故への対策である。

## eval の知見（2026-12-19、tabelog-cooper）

スキルあり / baseline を同一ターンで並行実行した結果、3ケースともスキル版は expectations を満たした。ただし baseline（explore subagent）が自分でローカル記録を発見・参照したため、両者の差は出典の付け方と前提・限界の明示という構造面にとどまった。ファイルアクセス可能なエージェントを baseline に使うと、スキル有無の効果判定がぼやける。この点は [ADR-002](ADR-002-prd-writer-dependency-skill-before-writing.md) の baseline 汚染と同型の現象である。

また、量的質問の expectation（`stats` CLI の使用を確認する項目）は、実行環境で CLI が PATH にないと検証できなかった。tabelog-cooper の SKILL.md に CLI の実在パスを誤記していた点は修正済みである。CLI が使えなかった主因が PATH 起因か、この誤記起因かは確認できていない。

## 更新フローの差分化（2026-12-20 追記）

「運用手順 4」の更新フローは当初「CLI で全件取得」だったが、bookmeter・tabelog 両CLIとも差分取り込みが既定になった（[ADR-033](ADR-033-corpus-diff-fetch-qmd-wrapper.md)）。OpenCode automation が毎週日曜 7:00（tabelog）・7:30（bookmeter）JST に `fetch && export && build_corpus.py && qmd update && qmd embed -c <collection>` を実行する。差分が破損した場合は `--full` で全件再構築する。
