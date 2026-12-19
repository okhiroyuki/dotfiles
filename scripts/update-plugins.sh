#!/bin/bash
# Claude Code のマーケットプレイスと、user スコープに導入済みの全プラグインを更新する。
# 手動実行(mise run update:plugins)と launchd の定期実行(install-plugin-update-schedule.sh)の両方から呼ばれる。
# - 1 件の更新に失敗しても残りを続け、最後に失敗件数を終了コードで返す
# - マーケットプレイス側でインストールコマンドが変わったプラグインは、人の確認が要るため -y を付けず失敗として残す
# - project/local スコープのプラグインは対象のリポジトリで実行する必要があるため、名前だけ報告して更新しない

set -u

if ! command -v claude >/dev/null 2>&1; then
    echo "claude CLI not found" >&2
    exit 1
fi
if ! command -v jq >/dev/null 2>&1; then
    echo "jq not found" >&2
    exit 1
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] プラグイン更新を開始"

failed=0

if ! claude plugin marketplace update; then
    echo "マーケットプレイスの更新に失敗" >&2
    failed=$((failed + 1))
fi

if ! plugins_json="$(claude plugin list --json)"; then
    echo "プラグイン一覧の取得に失敗" >&2
    exit 1
fi

# JSON が返ってきたのにパース結果が空の場合は、フィールド名や構造の変化を疑う。
# このチェックが無いと黙って 0 件扱いになり、launchd 実行の更新が静かに止まる
user_ids="$(jq -r '.[] | select(.scope == "user") | .id' <<<"$plugins_json")"
other_ids="$(jq -r '.[] | select(.scope != "user") | "\(.id) (\(.scope))"' <<<"$plugins_json")"
if [ -z "$user_ids" ] && [ -z "$other_ids" ]; then
    echo "プラグイン一覧のパース結果が空です。claude plugin list --json の出力形式の変化を疑ってください" >&2
    exit 1
fi

while IFS= read -r plugin; do
    [ -n "$plugin" ] || continue
    if ! claude plugin update --scope user "$plugin" </dev/null; then
        echo "更新に失敗: $plugin" >&2
        failed=$((failed + 1))
    fi
done <<<"$user_ids"

while IFS= read -r skipped; do
    [ -n "$skipped" ] || continue
    echo "スコープが user でないため更新しない: $skipped"
done <<<"$other_ids"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] プラグイン更新を終了(失敗 ${failed} 件)"
[ "$failed" -eq 0 ]
