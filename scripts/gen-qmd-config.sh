#!/bin/bash

set -e

# qmd の index.yml は HOME がマシンごとに違うため、リポジトリでは共有できない。
# テンプレート(config/qmd/index.yml.template)の %%HOME%% を実パスに置換して
# ~/.config/qmd/index.yml に生成する。生成物はリポジトリ外なのでコミットせず、
# HOME が違うマシンや wiki の場所を変えたときはこのスクリプトの再実行で済む。
# private な collection(bookmeter・tabelog など)は host-private/config/qmd/
# index.yml.private.template(コミット対象外)に置き、collections: の下に連結する。
# private 側のテンプレートが無いマシンでは連結せずに生成する。
# mise run setup / gen:qmd-config から呼ばれる。何度実行しても同じ結果になる。
script_dir="${BASH_SOURCE[0]%/*}"
template="$script_dir/../config/qmd/index.yml.template"
private_template="$script_dir/../host-private/config/qmd/index.yml.private.template"
out="$HOME/.config/qmd/index.yml"

if [[ ! -f "$template" ]]; then
    echo "template not found: $template" >&2
    exit 1
fi

mkdir -p "$(dirname "$out")"

if [[ -f "$private_template" ]]; then
    sed "s|%%HOME%%|$HOME|g" "$template" |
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
    sed "s|%%HOME%%|$HOME|g" "$template" > "$out"
fi
echo "wrote $out"
