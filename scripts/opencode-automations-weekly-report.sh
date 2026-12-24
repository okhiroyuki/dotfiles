#!/bin/sh
# 全automationの直近実行結果を1通のメールにまとめて送る(月曜朝の生存確認)
# 件名に全件数と要確認件数を出す。要確認は lastOutcome が
# failed / late / skipped / disabled / expired、および runCount が 0 の未実行
# (週次サマリの shell action automation から毎週月曜 10:00 に呼ぶ)
# shellcheck disable=SC2016  # jq プログラム内の $ は jq 変数で、シェル展開しない
set -u

opencode_bin="${HOME}/.opencode/bin/opencode"
jq_bin="$(command -v jq || echo /opt/homebrew/bin/jq)"
gwscli_bin="${HOME}/.local/share/mise/shims/gwscli"
[ -x "$gwscli_bin" ] || gwscli_bin=$(command -v gwscli)
self_name="automation 週次サマリ（毎週月曜10:00）"
email_to="ok.okada.hiroyuki@gmail.com"

live=$("$opencode_bin" api get /api/experimental/automation 2>/dev/null) || {
    printf 'error: automations の取得に失敗\n'
    exit 1
}

rows=$(printf '%s' "$live" | "$jq_bin" -r '
    def status:
        if (.lastOutcome // "") == "fired" then "正常"
        elif (.lastOutcome // "") == "" then "未実行"
        else
            .lastOutcome +
            (if ((.lastOutput // "") != "") then
                "（" + ((.lastOutput | gsub("[\\r\\n]+"; " ") | gsub("^ +| +$"; "")) | .[0:80]) + "）"
            else "" end)
        end;
    (.data[]? // .[])
    | select(.name != $self)
    | "- \(.name | sub("（[^）]*）$"; "")): \(status)"
    ' --arg self "$self_name")

abnormal=$(printf '%s' "$live" | "$jq_bin" -r '
    (.data[]? // .[])
    | select(.name != $self)
    | select((.lastOutcome // "") != "fired")
    | .name' --arg self "$self_name" | wc -l | tr -d ' ')
total=$(printf '%s' "$live" | "$jq_bin" -r '
    (.data[]? // .[])
    | select(.name != $self)
    | .name' --arg self "$self_name" | wc -l | tr -d ' ')

# jq の失敗や0件のときは送らずに終える(誤った内容のメールを防ぐ)
[ -n "$rows" ] && [ "$total" -gt 0 ] || {
    printf 'error: 集計結果が空のためメールを送らない\n'
    exit 1
}

body="各automationの直近実行結果です。要確認は ${abnormal} 件です。

${rows}

対処: 正常以外（failed・late・skipped・disabled・expired・未実行）の項目は、対話セッションで原因を確認してください。"

if ! "$gwscli_bin" gmail send_message \
    --to "$email_to" \
    --subject "[OpenCode] automation週次サマリ: 全${total}件 / 要確認${abnormal}件" \
    --body "$body" </dev/null >/dev/null 2>&1; then
    printf 'warn: メール連絡の送信に失敗\n'
    exit 1
fi
printf 'sent: %s 件(要確認 %s)\n' "$total" "$abnormal"
