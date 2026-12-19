---
name: bookmeter-cooper
description: okhiroyuki（読書メーター users/9828）の読了記録と感想全文（約1000冊・感想650件超）をローカルコーパス（references/corpus/*.md）に保持し、qmd 検索で関連する自分の感想を引いて、選書・読書助言・過去の感想の参照を出典つきで返す。「どんな本を読むべきか」「この本について以前どんな感想を書いたか」「自分の読書傾向」といった問いが対象。書籍本文の引用、他人の書評の参照、読書メーターへの書き込みには使わない。
model: opus
---

# bookmeter 読書助言

読書メーター（bookmeter.com）の自分のアカウント（okhiroyuki / users/9828）の読了記録と感想を一次情報として、読書に関する問いに答える。返す内容は自分の感想に基づく見解であり、記録（感想に書かれたこと）と推論（ユーザーの状況への当てはめ）を区別して返す。

## 手順

1. **関連する感想を探す**: qmd（ローカルの全文・ベクトル検索 CLI）で `references/corpus/*.md`（書籍ごとの読了記録）を検索する。
   - 書名・著者名・テーマのキーワードが分かるとき: `qmd search "<キーワード>" -c bookmeter`（BM25 全文検索で高速）
   - 自然文・言い換え・タイトルに出ない語のとき: `qmd vsearch "<依頼のままの言い回し>" -c bookmeter`
   - BM25 で 0 件のときは vsearch に切り替える。文庫レーベル名（角川文庫など）が検索の邪魔になるときは外した語で再検索する。
   - qmd が使えない環境のときだけ、`references/index.tsv`（id・読了日・タイトル・著者・URL）へのキーワード grep にフォールバックする。
2. **感想を読む**: 候補を `references/corpus/<id>.md` で Read する。感想全文と読了日・著者・ページ数はファイル内にある。
   5件以上読むときは `explore` subagent に読み取りと要約を委譲し、要点だけ受け取る。
3. **答えを組み立てる**: 結論（1〜2文）、根拠、適用案、前提と限界の順で返す。
   - 根拠: 書籍ごとに「タイトル（著者、読了日 YYYY-MM-DD）」と自分の感想の要点を書き、感想URL を付ける（corpus のフロントマンダにある）。
   - 適用案: 選書なら候補書籍を1〜3冊、感想の参照なら要点をそのまま返す。
   - 前提と限界: 感想がない本は「（感想なし）」と明示し、根拠が自分の読書歴に偏る点に言及する。
4. **記録にない場合**: 「読書メーターの記録には該当する本が見つからなかった」と明言する。この判断は vsearch と index.tsv の確認の後に限る。その場合のみ一般論として補足し、一般論であることを明記する。

## 統計・新刊チェック（bookmeter CLI）

量的な質問（読書冊数、著者ランキング、最近の傾向）は corpus 検索より CLI が正確である。

- `bookmeter stats --by year` / `bookmeter stats --year 2026` — 年別サマリー
- `bookmeter stats --year 2026 --format json` — 機械可読（LLMでの分析の入り口）
- `bookmeter new --unread` — 最近読んだ著者の新刊（既読を除く）。選書の提案に使える

## index.tsv の位置づけ

index.tsv は検索の第一手段ではなく、読了日順の一覧と qmd が使えないときのフォールバック先である。

## 成功基準（MUST）

- 助言の根拠として、少なくとも1件の書籍タイトルと読了日を示している
- 自分の感想は全文を貼らず、1冊あたり1〜2文の要約で引用している
- 記録（感想に書かれたこと）と、ユーザーの問いへの推論を区別して書いている
- corpus の検索と本文確認を経ずに、感想を根拠として書いていない
- 感想のない本について、感想があるかのように書いていない

## 更新（新着の読了を取り込む）

1. `bookmeter fetch && bookmeter export` — 読書メーターから取得し、CSV/MD を更新する。既存 raw があるときは差分（新着を確認して打ち切り）、`--full` で全件（初回は全件、約50秒）。
2. `python3 ~/dotfiles/host-private/claude/skills/bookmeter-cooper/scripts/build_corpus.py` — CSV から corpus と index.tsv を再生成する（差分のみ書き換え）。
3. `qmd update && qmd embed -c bookmeter` — qmd の索引と埋め込みを更新する。

corpus は個人の読書記録・感想であるため、コミット・再配布しない（.gitignore 対象）。

## 導入（dotfiles を pull した後）

1. `rcup` を実行し、`~/.claude/skills/bookmeter-cooper` にリンクを張る。
2. `~/dotfiles/scripts/gen-qmd-config.sh` を実行し、`bookmeter` コレクションを含む `~/.config/qmd/index.yml` を生成する。
3. corpus が空のときは `build_corpus.py` を実行する（既存の `~/Documents/Default Project/bookmeter-export/bookmeter_books_reviews.csv` を読む。`--data-dir` で変更可）。その後に `qmd update && qmd embed -c bookmeter` を実行する。
4. 前提: qmd（ローカル実行）、`bookmeter` CLI（`~/dotfiles/tools/cli/bookmeter`、PATH 通り）、Python 3.9 以上（標準ライブラリのみ）。

## 注意

- corpus と index.tsv は取得時点のスナップショットである。最新の読了を扱うときは「更新」のフローを実行する。
- タイトルに文庫レーベル名や巻数が含まれる。検索で見つからないときはレーベル名を外した語で再検索する。
- 上下巻などの分冊は別ファイルになっている。助言ではまとめて言及してよい。
