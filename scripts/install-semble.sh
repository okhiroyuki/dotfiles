#!/bin/bash

set -e

# バージョンは dotfiles にピン留めし、renovate が pypi datasource で自動更新する。
# CLI と MCP サーバーは同じ版を使う。pin を上げた反映はこのスクリプトの再実行
# (MCP 登録の remove+add)まで自動で行われる。pin はこの1箇所が真実であり、他の箇所・テスト・
# eval:semble-model・semble-pin.zsh・renovate.json の matchStrings はここから読む。
# この行の書式を変えるときは読み取り側すべてと renovate.json を一緒に直すこと。
SEMBLE_PIN="0.9.2"

if ! command -v uv >/dev/null 2>&1; then
    echo "uv not found (mise管理下のuvが有効になっているか確認してください)" >&2
    exit 1
fi

uv tool install "semble==$SEMBLE_PIN"

# semble 用の bekko モデル(正規化を有効にしたもの)を作る。zshenv はこれがあれば
# SEMBLE_MODEL_NAME に使う。理由は build-semble-model.py の冒頭を参照。作成済みなら何もしない。
# model2vec の版を semble に揃えるため、semble と同じ pin の環境で実行する。
bekko_normalized="$HOME/.local/share/semble/models/bekko-static-embedding-v1-normalized"
uv run --no-project --with "semble==$SEMBLE_PIN" python "${BASH_SOURCE[0]%/*}/build-semble-model.py" \
    "$bekko_normalized"

# MCP サーバーは Claude Code が zsh を通さずに起動するため、zshenv の SEMBLE_MODEL_NAME が
# 届かず semble の既定モデル(日本語に弱い)で動く。登録時に同じ値を env として渡す。
# 値の決め方は zshenv と揃える(正規化版があればそのパス、なければ HF のモデル名)。
if [[ -f "$bekko_normalized/config.json" ]]; then
    semble_model="$bekko_normalized"
else
    semble_model="hotchpotch/bekko-static-embedding-v1"
fi

# Claude Code の user スコープに semble MCP サーバーを登録する。
# 登録先の ~/.claude.json は Claude Code が自分で書き換えるファイルで dotfiles 管理外のため、
# 設定はここでコード化し、新マシンでは install:semble タスクの再実行で登録し直す。
# 既存登録があっても remove してから登録し直す(user スコープを明示)。pin の変更も
# 再実行で実体に届く。claude mcp add は既存登録があると失敗するためスキップ判定はしない。
if ! command -v claude >/dev/null 2>&1; then
    echo "claude not found (Claude CodeへのMCP登録をスキップしました)" >&2
    echo "Claude Code導入後に mise run install:semble を再実行すると登録されます" >&2
else
    claude mcp remove semble -s user >/dev/null 2>&1 || true
    # -e は可変長引数なので、-- で区切ってから起動コマンドを書く。
    claude mcp add semble -s user -e "SEMBLE_MODEL_NAME=$semble_model" -- uvx --from "semble[mcp]==$SEMBLE_PIN" semble
fi

# 正規化モデルのパスとモデル名は zshenv が独立に決めている（zshenv はこのスクリプトより先に読まれ、
# 変数を共有できない）。出力先・モデル名を変えて zshenv を追従させないと、zshenv は存在チェックに
# 失敗して意味検索が静かに基底モデルへフォールバックする。変え忘れをここで防ぐ。
# zshenv は "$HOME/..." 形で書かれているため、展開後の絶対パスではなく basename の
# 部分一致で比較する（展開値の grep は常に不一致になり、検知が失効する）。
zshenv_file="$HOME/dotfiles/zshenv"
model_base="$(basename "$bekko_normalized")"
if [ -f "$zshenv_file" ] && ! grep -Fq "$model_base" "$zshenv_file"; then
    echo "警告: 正規化モデルの出力先が zshenv の bekko パスと一致しません。zshenv を追従させてください" >&2
fi
if [ -f "$zshenv_file" ] && [ "$semble_model" != "$bekko_normalized" ] && ! grep -Fq "$semble_model" "$zshenv_file"; then
    echo "警告: モデル($semble_model)が zshenv の SEMBLE_MODEL_NAME と一致しません。zshenv を追従させてください" >&2
fi
