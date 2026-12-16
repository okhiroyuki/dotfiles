#!/bin/bash

set -e

# qmd の index.yml は HOME がマシンごとに違うため、リポジトリでは共有できない。
# テンプレート(config/qmd/index.yml.template)の %%HOME%% を実パスに置換して
# ~/.config/qmd/index.yml に生成する。生成物はリポジトリ外なのでコミットせず、
# HOME が違うマシンや wiki の場所を変えたときはこのスクリプトの再実行で済む。
# mise run setup / gen:qmd-config から呼ばれる。何度実行しても同じ結果になる。
script_dir="${BASH_SOURCE[0]%/*}"
template="$script_dir/../config/qmd/index.yml.template"
out="$HOME/.config/qmd/index.yml"

if [[ ! -f "$template" ]]; then
    echo "template not found: $template" >&2
    exit 1
fi

mkdir -p "$(dirname "$out")"
sed "s|%%HOME%%|$HOME|g" "$template" > "$out"
echo "wrote $out"
