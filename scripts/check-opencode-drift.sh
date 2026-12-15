#!/bin/sh
# OpenCode の本体・常駐サービス・runtime plugin の版ずれを検出する
# 版が一致しない(または取得できない)とき macOS とスマホ(ntfy)に通知し、非ゼロで終了する
# (毎日 9:00 の shell action automation から呼ぶ。通知と履歴の exit code が検出手段)
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="/opt/homebrew/bin/jq"
plugin_version_file="${HOME}/.config/opencode/node_modules/@opencode/plugin/package.json"
ntfy_topic_file="${HOME}/.config/opencode/env/ntfy-topic"

# 完了結果をスマホ(ntfy)に通知する。失敗しても監視の exit code は変えない
# priority: ok は low、異常は high
notify_phone() {
    priority=$1
    message=$2
    topic=$(cat "$ntfy_topic_file" 2>/dev/null) || return 0
    [ -n "$topic" ] || return 0
    payload=$("$jq_bin" -n \
        --arg topic "$topic" \
        --arg title "OpenCode 版ずれチェック" \
        --arg message "$message" \
        --arg priority "$priority" \
        '{topic: $topic, title: $title, message: $message, priority: $priority}')
    /usr/bin/curl -fsS -m 10 -H 'Content-Type: application/json' \
        -d "$payload" https://ntfy.sh/ >/dev/null 2>&1 || true
}

binary=$(opencode_version=$("$opencode_bin" --version 2>/dev/null) && printf '%s\n' "$opencode_version" | sed 's/^opencode v//')
service=$("$opencode_bin" api get /api/info 2>/dev/null | "$jq_bin" -r '.version // empty')
plugin=$(test -r "$plugin_version_file" && "$jq_bin" -r '.version // empty' "$plugin_version_file")

missing=""
[ -n "$binary" ] || missing="${missing}本体 "
[ -n "$service" ] || missing="${missing}サービス "
[ -n "$plugin" ] || missing="${missing}plugin "

if [ -n "$missing" ]; then
    /usr/bin/osascript -e "display notification \"版の取得失敗: ${missing}\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    notify_phone "high" "版の取得失敗: ${missing}"
    printf 'error: 版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" != "$service" ] || [ "$binary" != "$plugin" ]; then
    /usr/bin/osascript -e "display notification \"本体 ${binary} / サービス ${service} / plugin ${plugin}\" with title \"OpenCode 版ずれ\"" >/dev/null 2>&1
    notify_phone "high" "版ずれ: 本体 ${binary} / サービス ${service} / plugin ${plugin}"
    printf 'drift: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
    exit 1
fi

notify_phone "low" "問題なし (opencode ${binary})"
printf 'ok: %s\n' "$binary"
