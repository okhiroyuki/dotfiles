#!/bin/bash

# claude CLI と、settings.json で有効化されたプラグインを導入する初回セットアップ。
# 対話シェル起動を遅くしないため、zsh の対話設定からは自動実行せず、
# 新しいマシンで一度だけ手動で実行する（README の Install から案内される）。
#
# プラグイン一覧はハードコードせず ~/.claude/settings.json から導出する。
# 新しいプラグインを増やすときは settings.json の enabledPlugins /
# extraKnownMarketplaces に追記するだけでよく、このスクリプトの変更は不要。

set -euo pipefail

# claude CLI は ~/.local/bin に入るため、このスクリプト実行中のみ PATH に追加する。
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

if ! command -v claude >/dev/null 2>&1; then
  echo "claude CLI をインストールします..."
  curl -fsSL https://claude.ai/install.sh | bash
fi

if ! command -v claude >/dev/null 2>&1; then
  echo "claude CLI のインストールに失敗しました。" >&2
  exit 1
fi

settings_file="$HOME/.claude/settings.json"

if command -v jq >/dev/null 2>&1 && [ -f "$settings_file" ]; then
  # 導入済みプラグイン一覧は1回だけ取得して使い回す（plugin list はノード起動を伴い重い）。
  installed_plugins="$(claude plugin list 2>/dev/null || true)"

  # enabledPlugins（値が true）のプラグインを順に導入する。
  # plugin_ref は "<plugin>@<marketplace>" 形式。marketplace の GitHub リポジトリは
  # extraKnownMarketplaces から引く（未登録なら marketplace add を省略して install だけ試す）。
  # 1 件の導入失敗で残りを中断しない。失敗を数えて最後に非ゼロで返す
  # （update-plugins.sh と同じ方式。set -e 配下のため install は明示的に処理する）
  failed=0
  # プロセス置換内の jq 失敗は set -e で検知されないため、対象リストは先に計算して
  # 検証する。jq 失敗（JSON 崩れ等）は明示的に終了し、空結果は警告する
  plugin_list="$(jq -r '.enabledPlugins // {} | to_entries[] | select(.value == true) | .key' "$settings_file")" || {
    echo "エラー: enabledPlugins の解決に失敗しました。settings.json の JSON 崩れを疑ってください" >&2
    exit 1
  }
  [ -n "$plugin_list" ] || echo "警告: 有効なプラグインが1つもありません" >&2
  while IFS= read -r plugin_ref; do
    [ -n "$plugin_ref" ] || continue
    # 導入済み判定はエントリ行（`❯ <plugin>@<marketplace>` 行）の末尾アンカーで行う。
    # 単純な部分一致だと、接頭辞の異なる別プラグイン（例: x-dig@foo と dig@foo）の存在で
    # 導入がスキップされ、失敗が静かになる。plugin_ref を grep の正規表現として素通し
    # しないよう、メタ文字をエスケープする
    escaped_ref=$(printf '%s' "$plugin_ref" | sed 's/[][\.*^$+?()|{}]/\\&/g')
    if grep -Eq "[[:space:]]*❯[[:space:]]+${escaped_ref}[[:space:]]*$" <<< "$installed_plugins"; then
      continue
    fi
    marketplace_name="${plugin_ref##*@}"
    marketplace_repo="$(jq -r --arg mp "$marketplace_name" \
      '.extraKnownMarketplaces[$mp].source.repo // empty' "$settings_file")"
    if [ -n "$marketplace_repo" ]; then
      claude plugin marketplace add "$marketplace_repo" || failed=$((failed + 1))
    fi
    if ! claude plugin install "$plugin_ref"; then
      echo "プラグインの導入に失敗しました: $plugin_ref" >&2
      failed=$((failed + 1))
    fi
  done <<<"$plugin_list"
  [ "$failed" -eq 0 ] || exit "$failed"
else
  echo "jq または $settings_file が見つからないため、プラグインの自動導入と更新をスキップしました。" >&2
  exit 0
fi

# 導入済みプラグインを最新へ更新する。
"$(dirname "$0")/update-plugins.sh"
