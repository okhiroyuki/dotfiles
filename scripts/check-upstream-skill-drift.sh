#!/bin/sh
# vendoring した上流スキル・CLI の追随ずれを検出する
# (毎日の shell action automation から呼ぶ。macOS 通知とスマホ(ntfy)通知と履歴の
#  exit code が検出手段)
# 検出対象:
#   dig  : 上流 fumiya-kume/claude-code の dig コマンドの更新。
#          vendoring 先はハーネス用の読み替え(frontmatter・質問ツール名)が入るため、
#          local との直接比較ではなく「上流ファイルのハッシュ基準」との比較で見る
#   crit : crit CLI の新リリース(ローカル版 vs GitHub latest)
# 反映は手動: 通知が出たら上流の差分を確認し、vendoring 先に反映したあとで基準を更新する
#   dig の基準更新: このスクリプトから基準ファイルを削除して 1 回実行する(基準が再記録される)
#   crit の基準更新: brew upgrade crit 後は自動で追従する
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

notify() {
    /usr/bin/osascript -e "display notification \"$1\" with title \"上流スキルずれ\"" >/dev/null 2>&1
}

# 完了結果をスマホ(ntfy)に通知する。失敗しても監視の exit code は変えない
# プレーンテキストで送り、ok は priority low(無音)、異常は high にする
notify_phone() {
    priority=$1
    marker=$2
    message=$3
    topic=$(cat "${HOME}/.config/opencode/env/ntfy-topic" 2>/dev/null) || return 0
    [ -n "$topic" ] || return 0
    /usr/bin/curl -fsS -m 10 -H "Title: Upstream skill drift check" \
        -H "Priority: ${priority}" \
        -d "${marker} ${message}" "https://ntfy.sh/${topic}" >/dev/null 2>&1 || true
}

baselines_dir="$(dirname "$0")/upstream-drift"
dig_url="https://raw.githubusercontent.com/fumiya-kume/claude-code/master/dig/commands/dig.md"
crit_latest_url="https://api.github.com/repos/tomasz-tomczyk/crit/releases/latest"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"

drift=""

# dig: 上流ファイルのハッシュを基準と比較する
# curl は単独で実行して成否を見る。パイプでつなぐと curl が失敗しても
# 空入力の shasum が有効なハッシュを返し、基準を汚染するため
dig_raw=$(curl -fsSL "$dig_url" 2>/dev/null) || dig_raw=""
if [ -z "$dig_raw" ]; then
    notify "dig の取得失敗"
    notify_phone "high" "🚨" "dig の取得失敗"
    printf 'error: dig の取得失敗\n'
    exit 1
fi
dig_hash=$(printf '%s' "$dig_raw" | shasum -a 256 | cut -d' ' -f1)
if [ ! -r "${baselines_dir}/dig.sha256" ]; then
    # 基準がない初回は記録する(初回実行は常に ok になる)
    mkdir -p "$baselines_dir"
    printf '%s\n' "$dig_hash" >"${baselines_dir}/dig.sha256"
else
    dig_known=$(cat "${baselines_dir}/dig.sha256")
    if [ "$dig_known" != "$dig_hash" ]; then
        drift="${drift}dig の上流が更新 "
    fi
fi

# crit: ローカル版と GitHub latest を比較する
crit_local=$(crit --version 2>/dev/null | sed -n 's/^crit \([0-9.]*\).*/\1/p')
crit_latest=$(curl -fsSL "$crit_latest_url" 2>/dev/null | "$jq_bin" -r '.tag_name // empty' | sed 's/^v//')
if [ -z "$crit_local" ] || [ -z "$crit_latest" ]; then
    notify "crit の版の取得失敗"
    notify_phone "high" "🚨" "crit の版の取得失敗 local=${crit_local} latest=${crit_latest}"
    printf 'error: crit の版の取得失敗 local=%s latest=%s\n' "$crit_local" "$crit_latest"
    exit 1
fi
if [ "$crit_local" != "$crit_latest" ]; then
    drift="${drift}crit CLI ${crit_local}→${crit_latest} "
fi

if [ -n "$drift" ]; then
    notify "$drift"
    notify_phone "high" "🚨" "上流ずれ: ${drift}"
    printf 'drift: %s\n' "$drift"
    exit 1
fi

notify_phone "low" "✅" "問題なし (crit ${crit_local})"
printf 'ok: 上流と一致(crit %s)\n' "$crit_local"
