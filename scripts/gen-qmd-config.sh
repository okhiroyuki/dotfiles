#!/bin/bash

set -e

# qmd の index.yml は HOME がマシンごとに違うため、リポジトリでは共有できない。
# テンプレート(config/qmd/index.yml.template)の %%HOME%% を実パスに置換して
# ~/.config/qmd/index.yml に生成する。生成物はリポジトリ外なのでコミットせず、
# HOME が違うマシンや wiki の場所を変えたときはこのスクリプトの再実行で済む。
# wiki コレクションのパスは llm-wiki の設定(~/.config/llm-wiki/config.toml の root、
# rcup が host-private/config/llm-wiki からリンク)を単一ソースにして %%WIKI_ROOT%%
# に置換する。設定が無い・root が読めないマシンでは既定の ~/Documents/llm-wiki を
# 使い、警告を出す。llm-wiki の root を変えたらこのスクリプトを再実行する。
# private な collection(bookmeter・tabelog など)は host-private/config/qmd/
# index.yml.private.template(コミット対象外)に置き、collections: の下に連結する。
# private 側のテンプレートが無いマシンでは連結せずに生成する。
# mise run setup / gen:qmd-config から呼ばれる。何度実行しても同じ結果になる。
script_dir="${BASH_SOURCE[0]%/*}"
template="$script_dir/../config/qmd/index.yml.template"
private_template="$script_dir/../host-private/config/qmd/index.yml.private.template"
out="$HOME/.config/qmd/index.yml"

llm_wiki_config="${XDG_CONFIG_HOME:-$HOME/.config}/llm-wiki/config.toml"
if [[ -f "$llm_wiki_config" ]]; then
    wiki_root=$(sed -n 's/^[[:space:]]*root[[:space:]]*=[[:space:]]*"\(.*\)".*/\1/p' "$llm_wiki_config")
    wiki_root="${wiki_root/#\~/$HOME}"
fi
if [[ -z "${wiki_root:-}" ]]; then
    echo "警告: $llm_wiki_config が無いか root が読めないため、wiki コレクションに既定のパス ~/Documents/llm-wiki を使います" >&2
    wiki_root="$HOME/Documents/llm-wiki"
fi

if [[ ! -f "$template" ]]; then
    echo "template not found: $template" >&2
    exit 1
fi

mkdir -p "$(dirname "$out")"

# config/qmd/index.yml を EXCLUDES に入れる前の rcup が張ったリンク
# (~/.config/qmd/index.yml → リポジトリの config/qmd/index.yml)は rcup が消さない。
# 残っていると生成物がリンクをたどってリポジトリ内に書かれるため、外してから実ファイルとして書く。
if [[ -L "$out" ]]; then
    rm "$out"
fi

if [[ -f "$private_template" ]]; then
    sed "s|%%HOME%%|$HOME|g; s|%%WIKI_ROOT%%|$wiki_root|g" "$template" |
        awk -v private="$private_template" '
            NR == FNR { frag[++n] = $0; next }
            /^collections:/ && n > 0 {
                print
                for (i = 1; i <= n; i++) print frag[i]
                n = 0
                next
            }
            { print }
        ' <(sed "s|%%HOME%%|$HOME|g" "$private_template") - > "$out"
else
    # private collection の無い生成物は、対応するスキルの qmd 検索が静かに効かなくなるため、
    # 見過ごせない。テンプレートの作成手順は ADR-038 を参照
    echo "警告: $private_template が無いため private collection（bookmeter・tabelog など）を連結しませんでした" >&2
    sed "s|%%HOME%%|$HOME|g; s|%%WIKI_ROOT%%|$wiki_root|g" "$template" > "$out"
fi
echo "wrote $out"
