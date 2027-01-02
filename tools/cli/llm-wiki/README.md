# llm-wiki

LLM-wiki の**配管 CLI**。保存先(root)を一度設定しておけば、任意のディレクトリから
記憶の蓄積・読み込みができる。

`llm-wiki` スキル（LLM）が「何を・どのカテゴリに・どう相互リンクして書くか」を判断し、
その結果の**ファイル配置・`_index.md`/`_log.md` 更新・検索呼び出し**という
機械的な部分だけをこの CLI が肩代わりする。中身の執筆・分類・重複判断は CLI では行わない。

## 前提

- Python 3.8+（標準ライブラリのみ。サードパーティ依存なし）
- 検索には qmd の埋め込み検索を使い、qmd が使えないときは `semble` に戻す。
  qmd は `wiki` コレクションと埋め込みモデル（Qwen3-Embedding-0.6B）を設定しておく（下の「qmd の設定」）。
  qmd・semble の両方が PATH に無い場合、`search` は警告を出してスキップする
- 明示的な再インデックスは不要。qmd は検索のたびに `qmd update` で変更を取り込み、
  新規・更新の文書があるときだけ `qmd embed` で埋め込みを作る。semble はファイル変更を自動検知する
- シークレット検査には `gitleaks` を使う。検査を省略しない場合、PATH に無いときは
  `add` と `scan` がエラーで終わる（fail-closed）

## セットアップ

`~/dotfiles/tools/cli/llm-wiki` は `zshenv` で PATH に追加済みなので、シェルを開き直せば
`llm-wiki` コマンドがどこからでも使える。

保存先(root)は `host-private/config/llm-wiki/config.toml`（dotfiles リポジトリ内）で管理し、
rcup が `~/.config/llm-wiki/config.toml`（XDG）にリンクする。CLI は XDG パスを読むため、
rcup 済みのマシンで個別の設定作業は不要である。root を変えるときはリポジトリ内の
`config.toml` を直接編集する。

rcup を使わない環境では `llm-wiki config set-root <path>` で設定できる。
設定ファイルがシンボリックリンクのときは、リンク先の実体を書き換えるため確認なしでは
書かない（rcup が作成したリンクでは、実体がリポジトリ内のファイルになる）。
書き換える場合は `--force` を付ける。

### qmd の設定

qmd の設定はテンプレート `config/qmd/index.yml.template` から生成する。このファイルが `wiki` コレクションと埋め込みモデルを決めている。

```sh
mise run gen:qmd-config
```

`mise run setup` の depends にも組み込んであるため、新マシン構築時は個別実行が不要である。

- `wiki` コレクションのパスは llm-wiki の設定（`host-private/config/llm-wiki/config.toml` の root）
  を生成スクリプトが読んで置換する。`wiki/**/*.md` を対象にし、`_index.md` と `_log.md` を除く。
  この 2 文書は `llm-wiki add` のたびに書き換わり、対象に含めるとページを 1 つ足すごとに全体を埋め込み直すことになる
- qmd はパスの `~` を展開しないため、テンプレートには `%%HOME%%` と `%%WIKI_ROOT%%` の
  プレースホルダを書いてあり、生成スクリプトがマシンの実パスに置換する。
  HOME が違うマシンや llm-wiki の root を変えたときは生成の再実行で済む
- 埋め込みモデルは `models.embed` の Qwen3-Embedding-0.6B。環境変数 `QMD_EMBED_MODEL` より設定ファイルが優先される
- 生成した `~/.config/qmd/index.yml` はリポジトリ外の実ファイルで、rcup のリンク対象にならない
  よう rcrc の EXCLUDES で除いている。qmd は設定ファイルの横にロック用の `index.yml.lock.sqlite` を作るが、
  リポジトリ外なので gitignore 対象ではない

qmd を入れて最初の埋め込みを作るまでの手順は次のとおりである。最初の `qmd embed` はモデルの取得を含めて 10 分以上かかる。

```sh
mise install   # qmd は host-private/config/mise/config.toml の npm バックエンド pin で入る
mise run gen:qmd-config
qmd update
qmd embed
```

版の更新は Renovate が行う（`okhiroyuki/renovate-config` の custom manager が `host-private/config/mise/config.toml` の pin を更新する）。新版への更新後は `qmd update && qmd embed` の再実行と、埋め込みの再構築を確認する。

## コマンド

| コマンド                                                                                           | 役割                                                                                                                                |
| -------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `llm-wiki config set-root <path>`                                                                  | 保存先(root)を設定する。設定ファイルがリンクのときは `--force` でしか書き換えない                                                   |
| `llm-wiki config get`                                                                              | 現在の root を表示する                                                                                                              |
| `llm-wiki config path`                                                                             | 設定ファイルのパスを表示する（シンボリックリンクなら実体も表示する）                                                                |
| `llm-wiki search [--scope wiki\|raw\|root] [--engine auto\|qmd\|semble] <query> [-- <semble引数>]` | 意味検索する。既定の範囲は `wiki/`。`--scope raw` で raw/、`--scope root` で全体。`--scope` と `--engine` は query より前に指定する |
| `llm-wiki read <relpath>`                                                                          | root（または root/wiki）配下のページを表示する                                                                                      |
| `llm-wiki list [--category <cat>]`                                                                 | カテゴリ別にページ（パスとタイトル）を一覧する                                                                                      |
| `llm-wiki add ...`                                                                                 | ページを新規作成し、`_index.md`/`_log.md` を更新する                                                                                |
| `llm-wiki log "<msg>"`                                                                             | `_log.md` に1行追記する                                                                                                             |
| `llm-wiki scan --stdin \| --body-file <path>`                                                      | シークレットと個人情報パターンを gitleaks（カスタムルール込み）で検査する。書き込みはしない                                         |
| `llm-wiki backup [--dest <dir>]`                                                                   | root 全体を tar.gz にする                                                                                                           |
| `llm-wiki restore <archive> [--to <dir>]`                                                          | backup で作った tar.gz を展開する                                                                                                   |

### `llm-wiki search` の検索エンジン

`--engine auto`（既定）は、範囲が `wiki/` で JSON を出すときに qmd の埋め込み検索
（`qmd query "vec: <query>" --no-rerank -c wiki`）を使う。
言い換えた問いでの的中率が semble より高く、速いことを `search_eval.py` で確かめた。
次のときは semble（`semble search --content docs`）を使い、結果の `engine` が `semble` になる。

- 範囲が `raw/` か全体のとき。qmd の `wiki` コレクションは `wiki/` だけを索引している
- `--format text` や、`-k`・`--top-k`・`--max-snippet-lines` 以外の semble の引数を渡したとき
- qmd が無い、`wiki` コレクションが無い、qmd の実行に失敗したとき。標準エラーに警告を出す
- qmd の `wiki` コレクションのパスが llm-wiki の root と一致しないときは、警告を出し、
  `mise run gen:qmd-config` で設定を再生成するよう促す

`--engine qmd` は semble に戻らず、qmd が使えなければエラーで終わる。`--engine semble` は常に semble を使う。

### `llm-wiki search` の完全一致の併用

semble の BM25 は英数字の語しか索引しないため、「ラック」のような日本語の短い語は意味検索だけで探すことになり、正解のページが下位に沈みやすい。
そこで、空白を含まない 20 文字以下のクエリでは、語をそのまま含むページを上位に寄せる。

- 検索結果のうち語を含むものを、検索エンジンの順位のまま先頭に置く。
- 検索エンジンが返さなかった一致ページを、ファイル名の一致、見出しの一致、本文の一致の順に補う。補った結果は `score` が `0.0` で、`"match": "literal"` が付く。
- 語を含まない結果は、その後ろに回す。件数は `--top-k`（既定 5）で切る。
- `_index.md` と `_log.md` は全ページの語を含むため、一致として数えない。

複数語のクエリでは、検索エンジンの順位をそのまま返す。`--format text` では semble の出力をそのまま返す。複数語では語ごとの一致が多くのページに当たり、意味検索で上位に来たページを押しのけてしまうためである。

### PC の移行（`backup` / `restore`）

ウィキを新しい PC に移す手順は次のとおりである。

1. 旧 PC で `llm-wiki backup` を実行する。`~/Documents/llm-wiki-backups/llm-wiki-<日時>.tar.gz` ができる。
2. アーカイブを新 PC に移す。アーカイブは暗号化されていないので、業務資料と同じ扱いで運ぶ。
3. 新 PC で `llm-wiki restore <アーカイブのパス>` を実行する。展開先は設定されている root である。
4. 「qmd の設定」の手順で検索索引を作り直す。

アーカイブには、`.git`、`raw/`、未コミットと未追跡のファイルも入る。除くのは `.DS_Store` だけである。

`restore` は、展開先に中身があるときは何も書かずに終わる。root が未設定の PC では `--to <dir>` で展開先を指定し、展開後に `llm-wiki config set-root <dir>` を実行する。

アーカイブを旧 PC に置いたままでは、PC の故障や紛失には備えられない。

### `llm-wiki add`

```sh
# 意思決定(ADR)。ADR番号は Decisions/ を走査して自動採番する
echo "本文…" | llm-wiki add --category decision \
  --title "Claude vs GPT でClaudeを採用" --slug claude-vs-gpt \
  --summary "コスト・日本語性能で採用" --stdin

# 概念ページ。本文はファイルから
llm-wiki add --category concept --title "OAuth 2.0" --slug oauth2 \
  --summary "認可の標準プロトコル" --body-file /tmp/oauth2.md

# セッション。ファイル名は YYYY-MM-DD-<slug>.md になる
llm-wiki add --category session --title "設計レビュー 議事メモ" --slug design-review \
  --summary "論点整理" --stdin < notes.md
```

| オプション                | 説明                                                                         |
| ------------------------- | ---------------------------------------------------------------------------- |
| `--category`              | `decision` / `prd` / `concept` / `research` / `session`                      |
| `--title`                 | ページタイトル（`# 見出し` と `_index.md` のリンク文言になる）               |
| `--summary`               | `_index.md` の1行要約                                                        |
| `--slug`                  | ファイル名の slug。省略時は title から自動生成。title が非ASCIIなら必須      |
| `--status`                | `decision` の frontmatter `status`（既定: `draft`。例: `accepted`）          |
| `--body-file` / `--stdin` | 本文の入力元（排他）。省略・空本文はエラー（タイトルだけのページは作らない） |
| `--dry-run`               | 書き込まず、作成予定のファイル・index/log 更新内容だけ表示する               |
| `--no-secret-scan`        | シークレット検査を省略する（誤検知をユーザーが確認済みのときだけ）           |

シークレットの検査:

`add` は書き込む前に、title・summary・本文を gitleaks（`gitleaks stdin --redact`）で検査する。
検査には、スクリプトと同じ場所の `gitleaks.toml` カスタムルールも渡す
（`[extend] useDefault = true` で既定のシークレットルールに、個人情報パターンのルールを足してある）。
検知したらファイルを作らず、検知内容（RuleID・行番号）を標準エラーに出して終了コード 1 で終わる。
gitleaks が無い・実行できないときは終了コード 2 で止まる。
検知値はマスク済みのため、エラーメッセージをそのまま転送してよい。

誤検知のときは、ユーザーに確認したうえで `--no-secret-scan` を付けて再実行する。

`gitleaks.toml` の個人情報パターンルール:

| RuleID              | 検知対象                                                                                                                                                      |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `japan-my-number`   | マイナンバー（個人番号）らしき12桁。検査デジットの検証は gitleaks の正規表現 (RE2) では不可能なため行わない。クレジットカード番号の前半12桁なども取りこみうる |
| `japan-medical-id`  | 患者ID・カルテ番号などのラベル+番号。値のみマスクされる                                                                                                       |
| `japan-employee-id` | 社員番号・職員番号などのラベル+番号。値のみマスクされる                                                                                                       |

氏名や「病歴と個人の結びつき」のような意味判断はこの検査では行わない（LLM の点検の担当）。
電話番号・住所・生年月日の単体は要配慮個人情報に該当しないため対象外である。
ルールはコードではなく設定データとして管理し、追加・調整は `gitleaks.toml` の編集で行う。

誤検知の承認を蓄える `gitleaksignore`:

誤検知をユーザーが承認した検知の fingerprint（`:<ruleID>:<行番号>` 形式）は、
スクリプトと同じ場所の `gitleaksignore` に蓄える。CLI はファイルがあれば
`-i` で gitleaks に渡すので、次回から同じ検知は表示されない。
fingerprint は検知レポートの 1 行に含まれるため、そこからコピーする。

- fingerprint には行番号が含まれるため、本文の更新で行がずれると一致しなくなる。
  そのときは検知が再表示され、確認フローに戻る（消したままにしない。承認の再確認の機会とする）。
  失効を定期レビューで掃除する必要はない
- 追記するのはユーザーが誤検知を承認した検知だけ。本体エージェントが承認後に追記して
  dotfiles にコミットする（fingerprint だけを含み、シークレット値は含まないためコミットしてよい）
- 特定の語を常に検知から外したい（パターン単位の誤検知）場合は、fingerprint ではなく
  `gitleaks.toml` の `[[allowlists]]` を使う
  `llm-wiki scan --stdin` 単体でも同じ検査を先に実行できる（record subagent の手順で使う）。

カテゴリと配置・ファイル名・frontmatter の対応:

| category   | ディレクトリ      | ファイル名                      | frontmatter                              |
| ---------- | ----------------- | ------------------------------- | ---------------------------------------- |
| `decision` | `wiki/Decisions/` | `ADR-NNN-<slug>.md`（自動採番） | あり(date/status/tags/models_considered) |
| `prd`      | `wiki/PRDs/`      | `<slug>.md`                     | なし                                     |
| `concept`  | `wiki/Concepts/`  | `<slug>.md`                     | なし                                     |
| `research` | `wiki/research/`  | `<slug>.md`                     | なし                                     |
| `session`  | `wiki/sessions/`  | `YYYY-MM-DD-<slug>.md`          | なし                                     |

## 検索品質のeval

`search_eval.py` は評価セット（クエリと正解ページの対）について
実際の `llm-wiki search` を実行して、top-1 的中率と top-10 内の到達率を報告する。
あわせてノイズケース（どのページも正解でないクエリ）について
スコアの平たさを報告する。
プロンプトの言い換えで正解ページに辿り着けるかを確認する回帰テストである。

```sh
# 文書が20件程度に増えた時点・検索まわりを変更した時 恒例
python3 tools/cli/llm-wiki/search_eval.py                 # 人間可読
python3 tools/cli/llm-wiki/search_eval.py --json          # 機械可読
python3 tools/cli/llm-wiki/search_eval.py --gold <path>   # 評価セットを指定
python3 tools/cli/llm-wiki/search_eval.py --engine qmd-vec # qmd の埋め込み検索で測る
```

`--engine` は `semble`（既定）・`llm-wiki`・`qmd-vec`・`qmd-bm25` から選ぶ。
`llm-wiki` は `llm-wiki search` の既定の動き（qmd、使えなければ semble）をそのまま測る。
`semble` と `llm-wiki` は、PATH 上ではなく `search_eval.py` と同じ場所の `llm-wiki` を実行する。
qmd は、llm-wiki の root から生成した `wiki` コレクション（`wiki/**/*.md`）を検索する。
各クエリの実行時間・CPU 時間・ピークメモリ・GPU 使用率も出力する。
GPU 使用率はマシン全体の値なので、他に GPU を使う処理がない状態で測る。

wiki の中身はマシンごとに違うため、評価セットは次の順で探す。

1. `--gold` で指定したファイル
2. `<root>/search_evals.json`（wiki 側。dotfiles の管理外）
3. このディレクトリの `search_evals.json`（私用マシンの wiki 向け）

業務の語を含む評価セットは 2 に置き、dotfiles にコミットしない。
正解ページが root 配下にないケースは「対象外」として的中率に数えない。
正解ケースがすべて対象外なら、評価セットがその wiki に合っていないので、
警告を出して終了コード 1 で終わる。

クエリ追加は評価セットに `"query"` と `"expected"`（root 相対パス。
正解なしのノイズ計測なら `null`）を追記するだけ。
任意で `"kind"`（例: `具体` / `言い換え`）を付けると、kind ごとの内訳も出る。

## 設計メモ

- `raw/` は不変資料のため `add` の対象外（`raw/` への配置は手動で行う）
- `_index.md` への挿入は `## <セクション>` 見出しを起点に、該当セクション末尾へ追記する。
  見出し構造を変えると挿入位置がずれるので、セクション見出しは現行のまま維持する
- 保存先の実データ（`~/Documents/llm-wiki`）は dotfiles の管理外
