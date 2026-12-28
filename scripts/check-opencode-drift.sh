#!/bin/sh
# OpenCode の本体・常駐サービス・runtime plugin の版ずれを検出し、自動修復を試みる
# 検知したらまず非破壊の 2 手順(本体 upgrade / plugin の npm update)を実行して再突合する
# 揃えば ok で終了。それでも揃わない(service restart が必要なずれ)ときだけ
# macOS 通知とメールに連絡し、非ゼロで終了する
# (毎日 9:00 の shell action automation から呼ぶ。通知と履歴の exit code が検出手段)
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"
plugin_dir="${HOME}/.config/opencode"
plugin_version_file="${plugin_dir}/node_modules/@opencode/plugin/package.json"
email_to="ok.okada.hiroyuki@gmail.com"

# 結果をメールに連絡する。送信失敗は監視の exit code を変えない(macOS 通知が併用経路)
# 問題なしはメールしない。連絡は「自動修復した」と「手動対応が必要」のときだけ
notify_email() {
    subject=$1
    body=$2
    gwscli_bin="${HOME}/.local/share/mise/shims/gwscli"
    [ -x "$gwscli_bin" ] || gwscli_bin=$(command -v gwscli)
    if ! "$gwscli_bin" gmail send_message \
        --to "$email_to" \
        --subject "$subject" \
        --body "$body" </dev/null >/dev/null 2>&1; then
        printf 'warn: メール連絡の送信に失敗\n'
    fi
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
    # 版がずれていれば upgrade を試す(サービスが先行していればこれで揃う。本体が先行する場合は
    # upgrade は no-op のため揃わず、service restart の案内に落ちる)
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
    notify_email "[OpenCode] 版ずれチェック: 版の取得失敗" "状況: 本体・常駐サービス・runtime plugin のうち次の版が取得できませんでした。
${missing}

対処: 対話セッションで opencode が動いているか確認してください。常駐サービスが落ちているときはセッションを閉じてから「opencode service restart」を実行します。"
    printf 'error: 版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" = "$service" ] && [ "$binary" = "$plugin" ]; then
    printf 'ok: %s\n' "$binary"
    exit 0
fi

printf 'drift: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
repair_drift

missing=$(missing_versions)
if [ -n "$missing" ]; then
    /usr/bin/osascript -e "display notification \"修復後に版の取得失敗: ${missing}\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    notify_email "[OpenCode] 版ずれチェック: 自動修復後に版の取得失敗" "状況: 本体 upgrade と plugin 更新を実行しましたが、次の版が取得できません。
${missing}

対処: 稼働セッションを閉じてから「opencode service restart」を実行します。その後も取得できないときは対話セッションで相談してください。"
    printf 'error: 自動修復後に版の取得失敗 %s\n' "$missing"
    exit 1
fi

if [ "$binary" = "$service" ] && [ "$binary" = "$plugin" ]; then
    /usr/bin/osascript -e "display notification \"ずれを自動修復 (opencode ${binary})\" with title \"OpenCode 版ずれチェック\"" >/dev/null 2>&1
    notify_email "[OpenCode] 版ずれチェック: ずれを自動修復 (opencode ${binary})" "状況: 本体・常駐サービス・runtime plugin の版がずれていたため、本体 upgrade と plugin 更新で揃えました(現版 ${binary})。

対処: 不要です。次回以降も揃わないときは対話セッションで相談してください。"
    printf 'repaired: %s\n' "$binary"
    exit 0
fi

# ここに来るのは本体がサービスより新しい場合など。service restart は
# 稼働セッションを中断するため自動実行せず、人間の判断に任せる
/usr/bin/osascript -e "display notification \"自動修復できず service restart が必要: 本体 ${binary} / サービス ${service} / plugin ${plugin}\" with title \"OpenCode 版ずれ\"" >/dev/null 2>&1
notify_email "[OpenCode] 版ずれ: service restart が必要" "状況: 本体 ${binary} / 常駐サービス ${service} / runtime plugin ${plugin} が一致しません。upgrade と plugin 更新を試みましたが揃いませんでした(本体が常駐サービスより新しい場合など)。

対処: 稼働セッションを閉じてから「opencode service restart」を実行します。翌朝の監視でも揃わないときは対話セッションで相談してください。"
printf 'drift-after-repair: binary=%s service=%s plugin=%s\n' "$binary" "$service" "$plugin"
exit 1
