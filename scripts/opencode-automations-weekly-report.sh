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
    (.data[]? // .[])
    | select(.name != $self)
    | [ .name,
        (.lastRunAt // "未実行"),
        (.lastOutcome // "未実行"),
        ((.lastOutput // "") | gsub("[\\r\\n]+"; " ") | .[0:160]) ]
    | join(" | ")' --arg self "$self_name")

abnormal=$(printf '%s\n' "$rows" | awk -F' \\| ' '
    $3 == "failed" || $3 == "late" || $3 == "skipped" ||
    $3 == "disabled" || $3 == "expired" || $3 == "未実行" { n++ } END { print n + 0 }')
total=$(printf '%s\n' "$rows" | wc -l | tr -d ' ')

body="状況: 各automationの直近実行結果。全 ${total} 件のうち、結果が failed・late・skipped など、または未実行のものが ${abnormal} 件。

名前 | 最終実行 | 結果 | 出力の先頭
${rows}

対処: 結果列が failed・late・skipped・disabled・expired・未実行 の行は、対話セッションで原因を確認してください。正常(fired)の行に対応は不要です。"

if ! "$gwscli_bin" gmail send_message \
    --to "$email_to" \
    --subject "[OpenCode] automation週次サマリ: 全${total}件 / 要確認${abnormal}件" \
    --body "$body" </dev/null >/dev/null 2>&1; then
    printf 'warn: メール連絡の送信に失敗\n'
    exit 1
fi
printf 'sent: %s 件(要確認 %s)\n' "$total" "$abnormal"
