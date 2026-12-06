#!/bin/sh
# OpenCode の本体・常駐サービス・runtime plugin の版ずれを検出する
# 版が一致しない(または取得できない)とき macOS に通知し、非ゼロで終了する
# (毎日 9:00 の shell action automation から呼ぶ。通知と履歴の exit code が検出手段)
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="/opt/homebrew/bin/jq"
plugin_version_file="${HOME}/.config/opencode/node_modules/@opencode/plugin/package.json"

binary=$(opencode_version=$("$opencode_bin" --version 2>/dev/null) && printf '%s\n' "$opencode_version" | sed 's/^opencode v//')
service=$("$opencode_bin" api get /api/info 2>/dev/null | "$jq_bin" -r '.version // empty')
plugin=$(test -r "$plugin_version_file" && "$jq_bin" -r '.version // empty' "$plugin_version_file")

missing=""
[ -n "$binary" ] || missing="${missing}本体 "
[ -n "$service" ] || missing="${missing}サービス "
[ -n "$plugin" ] || missing="${missing}plugin "

if [ -n "$missing" ]; then
    /usr/bin/osascript -e "display notification \"版の取得失敗: ${missing}\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    printf 'error: 版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" != "$service" ] || [ "$binary" != "$plugin" ]; then
    /usr/bin/osascript -e "display notification \"本体 ${binary} / サービス ${service} / plugin ${plugin}\" with title \"OpenCode 版ずれ\"" >/dev/null 2>&1
    printf 'drift: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
    exit 1
fi

printf 'ok: %s\n' "$binary"
