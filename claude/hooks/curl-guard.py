#!/usr/bin/env python3
"""bash の curl を ax へ誘導する PreToolUse フック。

OpenCode 側の ax-fetch.ts プラグイン(curlGuard/curlToAx)と同値の判定を
入れる。どちらかを変えるときは両方を同じ値に揃える。
Claude Code では PreToolUse の updatedInput による Bash 書き換えが
信頼できない(複数フック併存で無視される既知バグが多い)ため、
「deny + 変換済み ax コマンドを理由に提示」で1手順のやり直しにする。
変換できるケースは拒否理由に ax コマンドを添え、できないケースは
理由と `ax <url> [flags...]` の形だけを返す。
"""

from __future__ import annotations

import json
import shlex
import sys

# 値を1つ取る curl オプション → ax オプション。
VALUE_FLAGS = {
    "-X": "-X", "--method": "-X",
    "-H": "-H", "--header": "-H",
    "-d": "-d", "--data": "-d",
    "--data-raw": "--data-raw",
    "--data-binary": "--data-binary",
    "-u": "-u", "--user": "-u",
    "-o": "-o", "--output": "-o",
    "-m": "-m", "--max-time": "-m",
}

# ax 側で no-op 受け入れや意味を持たないため落としてよい curl オプション。
DROP_FLAGS = {
    "-L", "--location", "-i", "-s", "-S", "-v", "-g", "--globoff", "-q", "-#",
    "--compressed", "--silent", "--show-error", "--fail", "--fail-with-body",
    "-N", "--no-buffer", "--no-progress-meter",
    "--http1.1", "--http2", "--http0.9", "-4", "-6",
}

# 引数を取らず、ax の同名オプションに対応する curl オプション。
SINGLE_FLAGS = {"-I": "-I", "--head": "-I", "-k": "-k", "--insecure": "-k", "-f": "-f"}

# 値を1つ取り、ax では -H ヘッダに読み替える curl オプション。
HEADER_FLAGS = {
    "-A": "user-agent", "--user-agent": "user-agent",
    "-b": "cookie", "--cookie": "cookie",
    "-e": "referer", "--referer": "referer",
}

# 結合短縮フラグ(-fsSL 等)用の文字版。長い方の表と必ず揃える。
DROP_CHARS = set("LisSv gq#46".replace(" ", ""))
SINGLE_CHARS = {"I": "-I", "k": "-k", "f": "-f"}
VALUE_CHARS = {"X": "-X", "H": "-H", "d": "-d", "u": "-u", "o": "-o", "m": "-m"}
HEADER_CHARS = {"A": "user-agent", "b": "cookie", "e": "referer"}

OPERATORS = {";", ";;", ";&", "&", "&&", "|", "||", "`", "(", ")", ">", "<", ">>"}


def curl_to_ax(args: list[str]) -> tuple[str | None, str | None]:
    """curl の引数トークンを ax のコマンドラインに変換する。"""
    out: list[str] = []
    url: str | None = None

    def value(i: int, attached: str | None) -> tuple[str | None, int]:
        if attached is not None:
            return attached, i
        if i + 1 < len(args):
            return args[i + 1], i + 1
        return None, i

    i = 0
    while i < len(args):
        token = args[i]
        if token.startswith("--"):
            name, _, attached = token.partition("=")
            if name == "--url":
                if url is not None:
                    return None, f"URL が重複しています: {token}"
                url, i = value(i, attached or None)
                if url is None:
                    return None, f"オプション {name} に値がありません"
            elif name in VALUE_FLAGS:
                v, i = value(i, attached or None)
                if v is None:
                    return None, f"オプション {name} に値がありません"
                out += [VALUE_FLAGS[name], v]
            elif name in DROP_FLAGS:
                pass  # curl 側の振る舞い制御。ax では無効化してよい
            elif name in SINGLE_FLAGS:
                out.append(SINGLE_FLAGS[name])
            elif name in HEADER_FLAGS:
                v, i = value(i, attached or None)
                if v is None:
                    return None, f"オプション {name} に値がありません"
                out += ["-H", f"{HEADER_FLAGS[name]}: {v}"]
            elif name == "--json":
                v, i = value(i, attached or None)
                if v is None:
                    return None, f"オプション {name} に値がありません"
                out += ["-H", "content-type: application/json",
                        "-H", "accept: application/json", "-d", v]
            else:
                return None, f"オプション {name} は ax に変換できません"
        elif len(token) > 1 and token.startswith("-"):
            chars = token[1:]
            c = 0
            while c < len(chars):
                ch = chars[c]
                if ch in DROP_CHARS:
                    c += 1
                    continue
                if ch in SINGLE_CHARS:
                    out.append(SINGLE_CHARS[ch])
                    c += 1
                    continue
                if ch in VALUE_CHARS or ch in HEADER_CHARS:
                    # curl は結合フラグの直後に値を取れる(-XPOST・-d@file)
                    rest = chars[c + 1:]
                    if rest:
                        v = rest
                        i_next = i
                    elif i + 1 < len(args):
                        v = args[i + 1]
                        i_next = i + 1
                    else:
                        return None, f"オプション -{ch} に値がありません"
                    if ch in VALUE_CHARS:
                        out += [VALUE_CHARS[ch], v]
                    else:
                        out += ["-H", f"{HEADER_CHARS[ch]}: {v}"]
                    i = i_next
                    c = len(chars)
                    continue
                return None, f"オプション -{ch} は ax に変換できません"
        else:
            # 位置引数。2つ目以降は ax では CSS セレクタになるので通さない
            if url is None:
                url = token
            else:
                return None, f"URL 以外の引数 {token} があります(ax では CSS セレクタと解釈されます)"
        i += 1

    if url is None:
        return None, "URL がありません"
    return "ax " + " ".join([shlex.quote(url), *[shlex.quote(t) for t in out]]), None


def basename(token: str) -> str:
    return token.rsplit("/", 1)[-1]


def guard(command: str) -> str | None:
    """deny 理由を返す。curl を含まない・引数としての curl は None。"""
    if "curl" not in command:
        return None
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=";&|()`")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return "Web 取得は curl ではなく ax を使ってください: `ax <url> [flags...]`(コマンドを解析できませんでした)"

    operators = [t for t in tokens if t in OPERATORS]
    # 先頭の環境変数代入(FOO=1 curl ...)を飛ばす
    start = 0
    while start < len(tokens) and tokens[start] not in OPERATORS and "=" in tokens[start] and \
            tokens[start].split("=", 1)[0].isidentifier():
        start += 1

    if start < len(tokens) and basename(tokens[start]) == "curl" and not operators:
        argv, reason = curl_to_ax(tokens[start + 1:])
        if argv is not None:
            return f"Web 取得は curl ではなく ax を使ってください。次のコマンドをそのまま実行してください: `{argv}`"
        return f"Web 取得は curl ではなく ax を使ってください: `ax <url> [flags...]`({reason})"

    if operators and any(basename(t) == "curl" for t in tokens):
        return ("Web 取得は curl ではなく ax を使ってください: `ax <url> [flags...]`"
                "(連結コマンドの中の curl は変換できません。curl 部分を単独の ax コマンドにしてください)")
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        return 0
    reason = guard(command)
    if reason is None:
        return 0
    json.dump({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
    }, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
