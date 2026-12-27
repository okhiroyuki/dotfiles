#!/bin/sh
# vendoring した上流スキル・CLI の追随ずれを検出する
# (毎日の shell action automation から呼ぶ。macOS 通知とメール連絡と履歴の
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

email_to="ok.okada.hiroyuki@gmail.com"

notify() {
    /usr/bin/osascript -e "display notification \"$1\" with title \"上流スキルずれ\"" >/dev/null 2>&1
}

# 結果をメールに連絡する。送信失敗は監視の exit code を変えない(macOS 通知が併用経路)
# 問題なしはメールしない。連絡は「手動での反映が必要」「取得失敗」のときだけ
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

baselines_dir="$(dirname "$0")/upstream-drift"
dig_url="https://raw.githubusercontent.com/fumiya-kume/claude-code/master/dig/commands/dig.md"
crit_latest_url="https://api.github.com/repos/tomasz-tomczyk/crit/releases/latest"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"

drift=""

# dig: 上流ファイルのハッシュを基準と比較する
# curl は単独で実行して一時ファイルに保存してからハッシュを取る。
# パイプでつなぐと curl が失敗しても空入力の shasum が有効なハッシュを
# 返し、基準を汚染するため。コマンド置換で受け取ると末尾の改行が落ちて
# 上流が無変更でも基準と一致しなくなるため、ファイル経由にする
dig_tmp=$(mktemp)
if ! curl -fsSL "$dig_url" -o "$dig_tmp" 2>/dev/null || [ ! -s "$dig_tmp" ]; then
    rm -f "$dig_tmp"
    notify "dig の取得失敗"
    notify_email "[OpenCode] 上流スキルずれ: dig の取得失敗" "状況: 上流 fumiya-kume/claude-code の dig/commands/dig.md が取得できませんでした(ネットワーク断または URL 変更)。

対処: 対話セッションでネットワークと上流リポジトリを確認してください。URL が変わっていれば ~/dotfiles/scripts/check-upstream-skill-drift.sh の dig_url を更新します。"
    printf 'error: dig の取得失敗\n'
    exit 1
fi
dig_hash=$(shasum -a 256 "$dig_tmp" | cut -d' ' -f1)
rm -f "$dig_tmp"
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
    notify_email "[OpenCode] 上流スキルずれ: crit の版の取得失敗" "状況: crit CLI の版が取得できませんでした。local=${crit_local} latest=${crit_latest}

対処: 対話セッションで crit コマンドの存在と GitHub Releases (tomasz-tomczyk/crit) への到達性を確認してください。"
    printf 'error: crit の版の取得失敗 local=%s latest=%s\n' "$crit_local" "$crit_latest"
    exit 1
fi
if [ "$crit_local" != "$crit_latest" ]; then
    drift="${drift}crit CLI ${crit_local}→${crit_latest} "
fi

if [ -n "$drift" ]; then
    notify "$drift"
    notify_email "[OpenCode] 上流スキルずれ: 反映が必要" "状況: ${drift}

対処: 対話セッションで次の反映を行ってください。
- dig: 上流の差分を確認して vendoring 先に反映したあと、基準を更新する(基準ファイル ~/dotfiles/scripts/upstream-drift/dig.sha256 を削除してこの監視を 1 回実行する)
- crit: 「brew upgrade crit」で更新する(基準は自動で追従)"
    printf 'drift: %s\n' "$drift"
    exit 1
fi

printf 'ok: 上流と一致(crit %s)\n' "$crit_local"
