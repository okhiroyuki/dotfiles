#!/bin/sh
# host-private/config/opencode/automations.json の定義を稼働中 opencode に反映する
# - 定義にあって実体にない automation を作成する
#   - prompt automation には親セッションが必要なため、タイトル「opencode-automations-parent」の
#     セッションを既定プロジェクトに確保して親に使う(定義ファイルに ses_ ID は書かない)
#   - shell action は承認が必要で無人作成できず 403 になるため、手動作成を案内する
# - 実体にあって定義にない automation は名前を報告する(削除はしない)
# 突合は名前単位。定義を変えた場合は既存 automation を削除してから再実行する
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"
definitions="${HOME}/dotfiles/host-private/config/opencode/automations.json"
parent_title="opencode-automations-parent"

# automations.json 内の automations 名は opencode DB の既存名と一致させる（sync は名前単位で突合）。
# 変更後は一度 automation を削除してから sync を再実行する
live=$("$opencode_bin" api get /api/experimental/automation 2>/dev/null) || {
    printf 'error: automations の取得に失敗(opencode service が起動しているか確認)\n'
    exit 1
}

[ -r "$definitions" ] || {
    printf 'error: 定義ファイルが読めない: %s\n' "$definitions"
    exit 1
}

# 親セッションを確保する(無ければ作る。作り直しても自動化は壊れないが履歴は分かれる)
encoded_title=$("$jq_bin" -rn --arg title "$parent_title" '$title | @uri')
parent=$("$opencode_bin" api get "/api/session?search=$encoded_title&limit=50" 2>/dev/null |
    "$jq_bin" -r --arg title "$parent_title" '[.data[] | select(.title == $title)][0].id // empty')
if [ -z "$parent" ]; then
    parent=$("$opencode_bin" api post /api/session --data "{\"title\":\"$parent_title\"}" 2>/dev/null |
        "$jq_bin" -r '.data.id // empty') || parent=""
fi
if [ -z "$parent" ]; then
    printf 'error: 親セッションを確保できなかった\n'
    exit 1
fi

count=$("$jq_bin" 'length' "$definitions") || {
    printf 'error: 定義ファイルを jq で解釈できなかった: %s\n' "$definitions"
    exit 1
}
case "$count" in
    '' | *[!0-9]*)
        printf 'error: 定義件数を数値として解釈できなかった: %s\n' "$count"
        exit 1
        ;;
esac
[ "$count" -gt 0 ] || {
    printf 'error: 定義が 0 件: %s\n' "$definitions"
    exit 1
}
index=0
while [ "$index" -lt "$count" ]; do
    payload=$("$jq_bin" -c --argjson index "$index" '.[$index] | . + {sessionID: $parent}' \
        --arg parent "$parent" "$definitions")
    name=$(printf '%s' "$payload" | "$jq_bin" -r '.name')
    if printf '%s' "$live" | "$jq_bin" -e --arg name "$name" '.data | any(.name == $name)' >/dev/null; then
        printf 'ok: %s (登録済み)\n' "$name"
    else
        result=$("$opencode_bin" api post /api/experimental/automation --data "$payload" 2>&1) &&
            printf 'created: %s (親セッション %s)\n' "$name" "$parent" ||
            printf 'failed: %s\n  %s\n  → TUI の /automation から手動で作成する(shell action はセッションでの承認が必要)\n' "$name" "$result"
    fi
    index=$((index + 1))
done

printf '%s' "$live" | "$jq_bin" -r '.data[].name' | while IFS= read -r name; do
    "$jq_bin" -e --arg name "$name" 'any(.name == $name)' "$definitions" >/dev/null ||
        printf 'extra: %s (定義にない。手動で確認のこと)\n' "$name"
done
