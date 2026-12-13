#!/bin/bash
# update-plugins.sh を毎朝 10:00 に実行する launchd エージェントを登録する(macOS 専用)。
# rcm は ~/Library にリンクを張れないため、plist はこのスクリプトが生成して配置する。
# 再実行すると plist を作り直して登録し直す。--uninstall で登録を解除して plist を消す。
# - launchd はシェルの PATH を読まないため、claude と jq の場所を PATH に明示する
# - スリープ中に 10:00 を過ぎた場合は復帰時に実行される(電源オフ中の分は実行されない)
# - ログは ~/Library/Logs/claude-plugin-update.log に追記される

set -eu

label="local.dotfiles.claude-plugin-update"
plist="$HOME/Library/LaunchAgents/$label.plist"
script="$HOME/dotfiles/scripts/update-plugins.sh"
log="$HOME/Library/Logs/claude-plugin-update.log"
domain="gui/$(id -u)"

if [ "$(uname)" != "Darwin" ]; then
    echo "macOS 以外では launchd を使えないため何もしない" >&2
    exit 1
fi

# 既に登録済みなら一度外す(未登録なら失敗するので無視する)
launchctl bootout "$domain/$label" 2>/dev/null || true

if [ "${1:-}" = "--uninstall" ]; then
    rm -f "$plist"
    echo "登録を解除した: $label"
    exit 0
fi

if [ ! -x "$script" ]; then
    echo "実行スクリプトが見つからない: $script" >&2
    exit 1
fi

mkdir -p "$(dirname "$plist")" "$(dirname "$log")"
cat >"$plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$label</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>$script</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
    </dict>
    <key>WorkingDirectory</key>
    <string>$HOME</string>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>10</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>$log</string>
    <key>StandardErrorPath</key>
    <string>$log</string>
</dict>
</plist>
EOF

plutil -lint "$plist" >/dev/null
launchctl bootstrap "$domain" "$plist"
echo "登録した: $label(毎日 10:00、ログ: $log)"
echo "すぐ試すときは: launchctl kickstart $domain/$label"
