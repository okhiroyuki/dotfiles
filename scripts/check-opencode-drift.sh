#!/bin/sh
# OpenCode の本体・常駐サービス・runtime plugin の版ずれを検出し、自動修復を試みる
# 検知したらまず非破壊の 2 手順(本体 upgrade / plugin の npm update)を実行して再突合する
# 揃えば ok で終了。それでも揃わない(service restart が必要なずれ)ときだけ
# macOS とスマホ(ntfy)に通知し、非ゼロで終了する
# (毎日 9:00 の shell action automation から呼ぶ。通知と履歴の exit code が検出手段)
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"
plugin_dir="${HOME}/.config/opencode"
plugin_version_file="${plugin_dir}/node_modules/@opencode/plugin/package.json"
ntfy_topic_file="${HOME}/.config/opencode/env/ntfy-topic"

# 完了結果をスマホ(ntfy)に通知する。失敗しても監視の exit code は変えない
# プレーンテキストで送り、ok は priority low(無音)、異常は high にする
notify_phone() {
    priority=$1
    marker=$2
    message=$3
    topic=$(cat "$ntfy_topic_file" 2>/dev/null) || return 0
    [ -n "$topic" ] || return 0
    /usr/bin/curl -fsS -m 10 -H "Title: OpenCode drift check" \
        -H "Priority: ${priority}" \
        -d "${marker} ${message}" "https://ntfy.sh/${topic}" >/dev/null 2>&1 || true
}

# 3 版のバージョンを取り直す。結果は binary / service / plugin に入る
collect_versions() {
    binary=$(opencode_version=$("$opencode_bin" --version 2>/dev/null) && printf '%s\n' "$opencode_version" | sed 's/^opencode v//')
    service=$("$opencode_bin" api get /api/info 2>/dev/null | "$jq_bin" -r '.version // empty')
    plugin=$(test -r "$plugin_version_file" && "$jq_bin" -r '.version // empty' "$plugin_version_file")
}

# 版が取得できなかったものを返す(なければ空)
missing_versions() {
    missing=""
    [ -n "$binary" ] || missing="${missing}本体 "
    [ -n "$service" ] || missing="${missing}サービス "
    [ -n "$plugin" ] || missing="${missing}plugin "
    printf '%s' "$missing"
}

# ずれを非破壊の手順で修復する。service restart(稼働セッションを中断する)はしない
repair_drift() {
    # 本体がサービスより古い(=restart なしで揃えられる)ときだけ upgrade する
    if [ -n "$binary" ] && [ -n "$service" ] && [ "$binary" != "$service" ]; then
        "$opencode_bin" upgrade >/dev/null 2>&1
    fi
    # plugin を lockfile から解き放って caret 範囲の最新へ(素の npm install では上がらない)
    npm_bin=$(command -v npm 2>/dev/null || printf '%s' "${HOME}/.local/share/mise/shims/npm")
    if [ -x "$npm_bin" ] && [ -n "$plugin" ] && [ "$plugin" != "$binary" ]; then
        (cd "$plugin_dir" && "$npm_bin" update @opencode/plugin) >/dev/null 2>&1
    fi
    collect_versions
}

collect_versions
missing=$(missing_versions)
if [ -n "$missing" ]; then
    /usr/bin/osascript -e "display notification \"版の取得失敗: ${missing}\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    notify_phone "high" "🚨" "版の取得失敗: ${missing}"
    printf 'error: 版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" = "$service" ] && [ "$binary" = "$plugin" ]; then
    notify_phone "low" "✅" "問題なし (opencode ${binary})"
    printf 'ok: %s\n' "$binary"
    exit 0
fi

printf 'drift: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
repair_drift

missing=$(missing_versions)
if [ -n "$missing" ]; then
    /usr/bin/osascript -e "display notification \"修復後に版の取得失敗: ${missing}\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    notify_phone "high" "🚨" "自動修復後に版の取得失敗: ${missing}"
    printf 'error: 自動修復後に版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" = "$service" ] && [ "$binary" = "$plugin" ]; then
    notify_phone "low" "🔧" "ずれを自動修復 (opencode ${binary})"
    printf 'repaired: %s\n' "$binary"
    exit 0
fi

# ここに来るのは本体がサービスより新しい場合など。service restart は
# 稼働セッションを中断するため自動実行せず、人間の判断に任せる
/usr/bin/osascript -e "display notification \"自動修復できず service restart が必要: 本体 ${binary} / サービス ${service} / plugin ${plugin}\" with title \"OpenCode 版ずれ\"" >/dev/null 2>&1
notify_phone "high" "🚨" "自動修復できず service restart が必要: 本体 ${binary} / サービス ${service} / plugin ${plugin}"
printf 'drift-after-repair: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
exit 1
