---
date: 2026-12-19
status: accepted
---

# qmdのprivate collection定義はコミット対象外のテンプレートに分離する

## 背景と問題

qmd の設定は ADR-027 の方式で、テンプレート(`config/qmd/index.yml.template`)から
`scripts/gen-qmd-config.sh` が `~/.config/qmd/index.yml` を生成して配布している。
このテンプレートは public リポジトリにコミットしてあるが、bookmeter・tabelog など
host-private 配下の private なコーパスのパスも同じテンプレートに書いていたため、
private な運用のディレクトリ構造が public から見えていた。

llm-wiki の場所(`~/Documents/llm-wiki`)は host-private/config/llm-wiki/config.toml で
すでに公開情報になっており、問題視するものではない。private として扱うのは
host-private 配下の私的なコーパスの所在である。

## 決定

private な collection 定義を、public テンプレートから別の未コミットのテンプレートに
分ける。生成時に両方を連結する方式にした。

1. `config/qmd/index.yml.template` から private な collection(bookmeter・tabelog)を削除する。
   このテンプレートには public で共有してよい collection(wiki・ryuzee・dotfiles-adr)だけを書く。
2. private な定義は `host-private/config/qmd/index.yml.private.template` に置く。
   このファイルは `.gitignore` で除外してコミットしない。理由は、public に置く内容が
   なくなること自体が目的であり、テンプレートの実体を配布する必要がないためである。
   `collections:` の下にそのまま連結できる形(2 スペースインデントの YAML 断片)にする。
3. `scripts/gen-qmd-config.sh` は private テンプレートが存在するとき、
   `%%HOME%%` を実パスに置換したうえで、public テンプレートの `collections:` の直後に
   断片を連結して生成する。存在しないマシンでは従来どおり public テンプレートだけで生成する。
   連結先を `collections:` の直後に固定するのは、断片がインデントされた
   `collections` の子キーとして有効になる位置だからである。

## 結果

- `scripts/gen-qmd-config.sh` を再実行し、生成した `~/.config/qmd/index.yml` に
  wiki・ryuzee・dotfiles-adr・bookmeter・tabelog の 5 collection が重複なく並ぶことを
  YAML パースで確認した。
- pre-commit の lint(actionlint・yamllint・dprint・shellcheck)を通過した。

## 運用上の注意

- 新規マシンでは private テンプレートはコミットされてこないので、手動で作る。
  私的なコーパスを持たないマシンでは作らなくてよい。
- 旧テンプレートに書かれていた private コーパスのパスは public リポジトリの git 履歴に
  残る。bookmeter・tabelog の SKILL.md は当初から public にコミットしてあるため、
  履歴の書き換えはしないことで合意した。

## 追記（2026-12-20）: wiki コレクションのパスを llm-wiki の設定から取る

wiki のパスの記述が llm-wiki の設定（`host-private/config/llm-wiki/config.toml` の root）と
テンプレートの 2 箇所に分かれ、root を変えたときに片方だけ残る状態になっていた。
テンプレートの wiki collection の path を `%%HOME%%/Documents/llm-wiki` から `%%WIKI_ROOT%%`
に変え、`scripts/gen-qmd-config.sh` が config.toml の root を読んで置換するようにした。
root を変えたときは `mise run gen:qmd-config` の再実行で collection を合わせる。
設定が無いマシンでは既定の `~/Documents/llm-wiki` を使い、警告を出す。

あわせて `llm-wiki search` は、qmd の wiki コレクションのパスが root と一致しないときに
警告を出す。不一致のまま検索結果が黙って空になるのを防ぐためである。
実装は dotfiles コミット 43bbb26。

## 関連

- [ADR-027: qmdのindex.ymlはマシン差分をコミットせずテンプレートから生成する](ADR-027-qmd-index-yml-template-generation.md) — 分離元のテンプレート生成方式
- [ADR-032: 私的データを扱うスキルをhost-privateに置く](ADR-032-private-data-skill-host-private.md) — private なコーパスの置き場所
- [ADR-031: ryuzee-agile-advisorのコーパスをqmdコレクションに登録する](ADR-031-ryuzee-agile-advisor-qmd-corpus.md) — collection 追加の手順の例
