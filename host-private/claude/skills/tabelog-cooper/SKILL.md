---
name: tabelog-cooper
description: okhiroyuki（食べログ rvwr/002547624）の投稿した口コミ48件超（店名・ジャンル・点数・予算・本文全文）をローカルコーパス（references/corpus/*.md）に保持し、qmd 検索で関連する自分の感想を引いて、店探し・食べた店の話題・過去の感想の参照を出典つきで返す。「この店について以前何と評価したか」「辛いもの・カレー系の自分の評価傾向」「行った店の候補出し」といった問いが対象。他人の口コミの参照、食べログへの書き込み・投稿代行、店舗情報の転載には使わない。
model: opus
---

# tabelog 食事記録の参照

食べログ（tabelog.com）の自分のアカウント（okhiroyuki / rvwr/002547624）が投稿した口コミを一次情報として、食事・店に関する問いに答える。返す内容は自分の感想に基づく見解であり、記録（口コミに書かれたこと）と推論（ユーザーの状況への当てはめ）を区別して返す。

## 手順

1. **関連する口コミを探す**: qmd（ローカルの全文・ベクトル検索 CLI）で `references/corpus/*.md`（口コミ1件1ファイル）を検索する。
   - 店名・ジャンル・食べ物のキーワードが分かるとき: `qmd search "<キーワード>" -c tabelog`（BM25 全文検索で高速）
   - 自然文・言い換え・店名に出ない語のとき: `qmd vsearch "<依頼のままの言い回し>" -c tabelog`
   - BM25 で 0 件のときは vsearch に切り替える。
   - qmd が使えない環境のときだけ、`references/index.tsv`（bid・訪問月・更新日・店名・ジャンル・点数・URL）へのキーワード grep にフォールバックする。
2. **口コミを読む**: 候補を `references/corpus/<bid>.md` で Read する。本文全文と訪問月・点数・ジャンル・予算はフロントマンダと見出し配下にある。
   5件以上読むときは `explore` subagent に読み取りと要約を委譲し、要点だけ受け取る。
3. **答えを組み立てる**: 結論（1〜2文）、根拠、適用案、前提と限界の順で返す。
   - 根拠: 口コミごとに「店名（ジャンル、訪問 YYYY-MM、点数）」と自分の感想の要点を書き、口コミURL を付ける（corpus のフロントマンダにある）。
   - 適用案: 店探しなら候補を1〜3店、感想の参照なら要点をそのまま返す。
   - 前提と限界: 点数だけの投稿は本文が無い点を明示し、根拠が自分の投稿48件に偏る点に言及する。
4. **記録にない場合**: 「食べログの投稿には該当する口コミが見つからなかった」と明言する。この判断は vsearch と index.tsv の確認の後に限る。その場合のみ一般論として補足し、一般論であることを明記する。

## 統計（tabelog CLI）

量的な質問（投稿数、点数分布、ジャンル比率、年別）は corpus 検索より CLI が正確である。

- `tabelog stats` — 件数・平均点・年別・ジャンルTop10・予算帯
- `tabelog stats --format json` — 機械可読（LLMでの分析の入り口）

## index.tsv の位置づけ

index.tsv は検索の第一手段ではなく、訪問月順の一覧と qmd が使えないときのフォールバック先である。

## 成功基準（MUST）

- 助言の根拠として、少なくとも1件の店名と訪問月（・点数）を示している
- 自分の口コミは全文を貼らず、1件あたり1〜2文の要約で引用している
- 記録（口コミに書かれたこと）と、ユーザーの問いへの推論を区別して書いている
- corpus の検索と本文確認を経ずに、感想を根拠として書いていない
- 本文のない投稿（点数のみ）について、本文があるかのように書いていない

## 更新（新しい投稿を取り込む）

1. `tabelog fetch && tabelog export` — 食べログから取得し、raw と CSV/MD を更新する。既存 raw があるときは差分（新規と、一覧の更新日が変わった投稿だけ再取得）、`--full` で全件再取得。
2. `python3 ~/dotfiles/host-private/claude/skills/tabelog-cooper/scripts/build_corpus.py` — raw/reviews.json から corpus と index.tsv を再生成する（差分のみ書き換え）。
3. `qmd update && qmd embed -c tabelog` — qmd の索引と埋め込みを更新する。

corpus は個人の投稿内容であるため、コミット・再配布しない（.gitignore 対象）。

## 導入（dotfiles を pull した後）

1. `rcup` を実行し、`~/.claude/skills/tabelog-cooper` にリンクを張る。
2. `~/dotfiles/scripts/gen-qmd-config.sh` を実行し、`tabelog` コレクションを含む `~/.config/qmd/index.yml` を生成する。
3. corpus が空のときは `build_corpus.py` を実行する（既存の `~/Documents/Default Project/tabelog-export/raw/reviews.json` を読む。`--data-dir` で変更可）。その後に `qmd update && qmd embed -c tabelog` を実行する。
4. 前提: qmd（ローカル実行）、`tabelog` CLI（`~/dotfiles/host-private/tools/cli/tabelog`、PATH 通り）、Python 3.9 以上（標準ライブラリのみ）。

## 注意

- corpus と index.tsv は取得時点のスナップショットである。新しい投稿を扱うときは「更新」のフローを実行する。
- 点数のみの投稿（2022年の5件など）は本文・写真が無い。検索で本文に引っかからない点に注意する。
- 1店に複数回訪問している場合も、口コミ（投稿）単位で別ファイルになっている。助言ではまとめて言及してよい。
