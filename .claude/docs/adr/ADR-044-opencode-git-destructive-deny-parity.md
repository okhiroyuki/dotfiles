---
date: 2026-12-31
status: accepted
---

# OpenCode に git 破壊系の bash deny を Claude 側と同値で足す

## 背景と問題

エージェントの禁じ手をフックと permission で機械的に強制する運用（ADR-042）を拡張する調査で、両ハーネスの permission の不揃いが見つかった。

Claude Code 側の `host-private/claude/settings.json` は、git の破壊的な操作を deny している。対象は `reset --hard`、`clean -f`、`branch -d/-D`、`tag -d`、`push --force/-f/--delete/-d`、`checkout *`、`git -C *`、`git diff --no-index` とその rtk 前置きである。一方、OpenCode 側の `opencode.jsonc` の bash deny は curl・wget・grep・sudo・`rm -rf`・秘密ファイル系と `git diff --no-index` だけで、破壊系が無い。OpenCode では破壊系コマンドが `"*": ask` に一致して実行のたびに承認を求められるため、うっかり承認するリスクと、両ハーネスで挙動が違う不揃いが残っていた。

調査の過程で、既存の deny が迂回できる問題も見つかった。OpenCode の `rtk.ts` プラグインは `git diff …` を `rtk git diff …` に前置き書き換えし、書き換え後のコマンドが permission 対象になる。これは ADR-042 の curl → ax と同じ仕組みである。OpenCode permission は最後にマッチした規則が勝つ（公式 docs で確認済み）。その結果、`git diff --no-index a b` を実行すると、書き換え後の `rtk git diff --no-index a b` には `"rtk git diff *": allow` が最後のマッチになる。そのため既存の `git diff --no-index*` deny を素通ししていた。Claude 側には `rtk git diff --no-index*` の deny が既にあり、この点だけが片側落ちしていた。

## 決定

1. `opencode.jsonc` の bash deny に、Claude 側 `settings.json` の `permissions.deny` と同値の git 破壊系パターン群を追加する。`checkout *` と `git -C *` を含む全セットとする（ユーザー承認 2026-12-31）。OpenCode permission は最後のマッチが勝つため、deny は bash オブジェクト内で対応する allow より後ろに置く。追加位置は既存の `--no-index` deny の直後とし、それより後ろにある gwscli 系 allow はパターンが git 系と交差しないため影響しない。
2. `rtk git diff --no-index*` と `rtk git diff*--no-index*` も deny に追加し、rtk 前置き書き換えによる `--no-index` の迂回を塞ぐ。
3. permission の同値維持は ADR-042 と同じ規律とする。ただし相互参照コメントは JSON コメントを書けない `settings.json` 側には置けないため、`opencode.jsonc` 側のみに置く。どちらかの git deny を変えるときは、もう一方と両方を揃える。
4. 強制しないものを次のとおり決めた。いずれも、機械的な強制の価値が誤検知や保守のコストを下回ると判断した。

   | 候補                                                 | 除外理由                                                                                                                                                                                                        |
   | ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | `rules/zat.md` の強制                                | 「シグネチャだけ見たい」という意図がコマンド文字列から判定できない。cat・Read 全般を止めると誤検知が支配的になる                                                                                                |
   | `rules/semble.md` の Claude 側 `Bash(grep *)`        | ルール自体が「特定文字列の完全洗い出しでは grep 可」と許しており、コマンドから意図を判定できない。allow を ask に変えると、パイプ中の grep など正当な用途まで承認待ちになる（ユーザー確認 2026-12-31 で不採用） |
   | `rules/gwscli.md` の強制                             | 違反経路（生 API 呼び出し・ブラウザ自動化）が多様で、部分的な deny はすり抜けと誤検知の両方を生む。ADR-040 で rules 文による強制を決定済み                                                                      |
   | `rules/git.md` の git config 書き込み禁止・`-i` 禁止 | 両ハーネスとも未 allow で、実行時には ask の確認が既に入る。Claude は deny が ask より優先するため、読み系 allow と書き込み deny の共存が組みにくい                                                             |
   | commit と push の `&&` 連結禁止                      | 両ハーネスとも連結の各半分が個別に permission 対象になるため、連結自体を検知する追加価値が薄い                                                                                                                  |
   | `rules/writing.md` の OpenCode 側スキル起動強制      | Claude の `require-tech-writing-skill.py` 相当の機構が OpenCode になく、自作コストが高い。`textlint.ts` と `doc-review.ts` が事後の品質網として機能する                                                         |

## 結果

`mise run lint` と `mise run test` を通した。`test:claude-hooks` の CritReviewGateTest 3 件は既存の無関係な失敗で、今回の変更によるものではない。プラグインコードの変更はなく、TS/Py の二重管理も発生しない。`opencode.jsonc` は rcm のシムリンク配下にあるため rcup は不要で、実際の拒否挙動は OpenCode 自体の再起動後に確認する事項として残る。

## 運用上の注意

- OpenCode permission は最後のマッチが勝つ。git 系の deny を足すときは、マッチする allow より後ろに置く。
- deny ルール適用下では、OpenCode のシェルスキャナが解析不能と判定したコマンド（`eval` など）はスキャナエラーで落ちる。deny の追加は、解析不能コマンドによる迂回の余地も狭める。
- OpenCode 側は `git switch` を allow していない（Claude 側は allow）。`checkout *` deny で switch へ誘導した直後に ask が出るが、OpenCode が元々 commit 等にも ask を課している方針と整合するため許容する。運用で支障が出たら、あらためて allow の追加を検討する。
  - （2026-12-31 追記）ユーザーの確認で `git switch` / `git switch *` を allow に追加した。この項目は解消済み。
- 両側の git deny を変えるときは、両ハーネスの設定ファイルを同じ値に揃える。対象は `host-private/config/opencode/opencode.jsonc` と `host-private/claude/settings.json` である。

## 関連

- [ADR-042-force-curl-to-ax.md](ADR-042-force-curl-to-ax.md)：前置き書き換えが permission 対象になる絡みの先例。二重管理の規律もこちらに従う。
- [ADR-040-gwscli-required-for-mail-calendar.md](ADR-040-gwscli-required-for-mail-calendar.md)：強制を rules 文に留めた判断。
