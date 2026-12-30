// V2 plugin: registers the `ax` custom tool (ax CLI wrapper).
// V2 requires a default-exported Plugin.define({ id, setup }) and JSON Schema tool inputs.

import { Plugin } from "@opencode/plugin"
import { spawnText } from "./lib/spawn.ts"
import { splitShellWords } from "./lib/shell.ts"

// ---------------------------------------------------------------------------
// curl → ax 強制（Claude 側の claude/hooks/curl-guard.py と同値の判定。
// どちらかを変えるときは両方を同じ値に揃える。OpenCode は書き換え、
// Claude Code は deny+提案）
// ---------------------------------------------------------------------------

// メタ文字があるコマンドは単一コマンドとみなさない（rtk.ts と同じ基準）。
const UNSAFE = /[;&|<>`$()\n]/

// 値を1つ取る curl オプション → ax オプション。
const VALUE_FLAGS: Record<string, string> = {
  "-X": "-X",
  "--method": "-X",
  "-H": "-H",
  "--header": "-H",
  "-d": "-d",
  "--data": "-d",
  "--data-raw": "--data-raw",
  "--data-binary": "--data-binary",
  "-u": "-u",
  "--user": "-u",
  "-o": "-o",
  "--output": "-o",
  "-m": "-m",
  "--max-time": "-m",
}

// ax 側で no-op 受け入れや意味を持たないため落としてよい curl オプション。
const DROP_FLAGS = new Set([
  "-L",
  "--location",
  "-i",
  "-s",
  "-S",
  "-v",
  "-g",
  "--globoff",
  "-q",
  "-#",
  "--compressed",
  "--silent",
  "--show-error",
  "--fail",
  "--fail-with-body",
  "-N",
  "--no-buffer",
  "--no-progress-meter",
  "--http1.1",
  "--http2",
  "--http0.9",
  "-4",
  "-6",
])

// 引数を取らず、ax の同名オプションに対応する curl オプション。
const SINGLE_FLAGS: Record<string, string> = {
  "-I": "-I",
  "--head": "-I",
  "-k": "-k",
  "--insecure": "-k",
  "-f": "-f",
}

// 値を1つ取り、ax では -H ヘッダに読み替える curl オプション。
const HEADER_FLAGS: Record<string, string> = {
  "-A": "user-agent",
  "--user-agent": "user-agent",
  "-b": "cookie",
  "--cookie": "cookie",
  "-e": "referer",
  "--referer": "referer",
}

// 結合短縮フラグ（-fsSL 等）用。DROP_FLAGS・SINGLE_FLAGS・VALUE_FLAGS・HEADER_FLAGS
// の文字版。変えるときは対応する長い方の表も揃える。
const DROP_CHARS = new Set(["L", "i", "s", "S", "v", "g", "q", "#", "4", "6"])
const SINGLE_CHARS: Record<string, string> = { I: "-I", k: "-k", f: "-f" }
const VALUE_CHARS: Record<string, string> = { X: "-X", H: "-H", d: "-d", u: "-u", o: "-o", m: "-m" }
const HEADER_CHARS: Record<string, string> = { A: "user-agent", b: "cookie", e: "referer" }

export type CurlGuard = { rewrite?: string; deny?: string }

function quote(value: string): string {
  return /^[\w@%+=:,./-]+$/.test(value) ? value : `'${value.replaceAll("'", `'\\''`)}'`
}

// curl の引数トークンを ax のコマンドラインに変換する。
// 変換できない要素があれば deny に理由を入れて返す。
export function curlToAx(args: string[]): CurlGuard {
  const fail = (reason: string): CurlGuard => ({ deny: reason })
  const out: string[] = []
  let url: string | null = null

  for (let i = 0; i < args.length; i++) {
    const token = args[i]
    if (token.startsWith("--")) {
      const eq = token.indexOf("=")
      const name = eq === -1 ? token : token.slice(0, eq)
      const attached = eq === -1 ? undefined : token.slice(eq + 1)
      const value = () => (attached !== undefined ? attached : args[++i])
      if (name === "--url") {
        if (url !== null) return fail(`URL が重複しています: ${token}`)
        url = value()
        if (url === undefined) return fail(`オプション ${name} に値がありません`)
      } else if (name in VALUE_FLAGS) {
        const v = value()
        if (v === undefined) return fail(`オプション ${name} に値がありません`)
        out.push(VALUE_FLAGS[name], v)
      } else if (DROP_FLAGS.has(name)) {
        // curl 側の振る舞い制御。ax では無効化してよい
      } else if (name in SINGLE_FLAGS) {
        out.push(SINGLE_FLAGS[name])
      } else if (name in HEADER_FLAGS) {
        const v = value()
        if (v === undefined) return fail(`オプション ${name} に値がありません`)
        out.push("-H", `${HEADER_FLAGS[name]}: ${v}`)
      } else if (name === "--json") {
        const v = value()
        if (v === undefined) return fail(`オプション ${name} に値がありません`)
        out.push("-H", "content-type: application/json", "-H", "accept: application/json", "-d", v)
      } else {
        return fail(`オプション ${name} は ax に変換できません`)
      }
      continue
    }
    if (token.length > 1 && token.startsWith("-")) {
      const chars = token.slice(1)
      for (let c = 0; c < chars.length; c++) {
        const ch = chars[c]
        if (DROP_CHARS.has(ch)) continue
        if (ch in SINGLE_CHARS) {
          out.push(SINGLE_CHARS[ch])
          continue
        }
        if (ch in VALUE_CHARS || ch in HEADER_CHARS) {
          // curl は結合フラグの直後に値を取れる（-XPOST・-d@file）
          const rest = chars.slice(c + 1)
          const v = rest ? rest : args[++i]
          if (v === undefined) return fail(`オプション -${ch} に値がありません`)
          if (ch in VALUE_CHARS) out.push(VALUE_CHARS[ch], v)
          else out.push("-H", `${HEADER_CHARS[ch]}: ${v}`)
          c = chars.length
          continue
        }
        return fail(`オプション -${ch} は ax に変換できません`)
      }
      continue
    }
    // 位置引数。2つ目以降は ax では CSS セレクタになるので、黙って通さない
    if (url === null) url = token
    else return fail(`URL 以外の引数 ${token} があります（ax では CSS セレクタと解釈されます）`)
  }
  if (url === null) return fail("URL がありません")
  return { rewrite: ["ax", quote(url), ...out.map(quote)].join(" ") }
}

const DENY_GUIDE = (reason: string) =>
  `Web 取得は curl ではなく ax を使ってください: \`ax <url> [flags...]\`（${reason}）`

// bash コマンド内の curl を判定する。単純な curl コマンドは ax への書き換えを、
// それ以外（変換できないフラグ・パイプや連結の中の curl）は deny の理由を返す。
// curl を含まないコマンドは空で返す。
export function curlGuard(command: string): CurlGuard {
  if (!command.includes("curl")) return {}
  const trimmed = command.trim()
  const tokens = splitShellWords(trimmed)
  if (!tokens) return { deny: DENY_GUIDE("コマンドを解析できませんでした") }
  const basename = (token: string) => token.split("/").pop() ?? token
  // 先頭の環境変数代入（FOO=1 curl ...）を飛ばす
  let start = 0
  while (start < tokens.length && /^[A-Za-z_][A-Za-z0-9_]*=/.test(tokens[start])) start++
  if (basename(tokens[start] ?? "") === "curl") {
    if (UNSAFE.test(trimmed)) {
      return { deny: DENY_GUIDE("パイプ・リダイレクト・連結を含む curl は変換できません。単独の ax コマンドに分けてください") }
    }
    const result = curlToAx(tokens.slice(start + 1))
    if (result.deny !== undefined) return { deny: DENY_GUIDE(result.deny) }
    return result
  }
  // 複合コマンドの中の curl（`cd x && curl ...`）。引数としての curl（rg curl 等）
  // はブロックしない
  if (UNSAFE.test(trimmed) && tokens.some((token) => basename(token) === "curl")) {
    return { deny: DENY_GUIDE("連結コマンドの中の curl は変換できません。curl 部分を単独の ax コマンドにしてください") }
  }
  return {}
}

export default Plugin.define({
  id: "ax-fetch",
  async setup(ctx) {
    // bash の curl を ax へ強制する。execute.before での throw はツールを
    // ブロックする（commit-message.ts と同様）。permission 判定より先に
    // 走るため、書き換えたコマンドがそのまま permission 対象になる
    await ctx.tool.hook("execute.before", (event) => {
      if (event.tool !== "bash") return
      const input = event.input as { command?: unknown } | undefined
      const command = input?.command
      if (typeof command !== "string") return
      const guard = curlGuard(command)
      if (guard.deny !== undefined) throw new Error(guard.deny)
      if (guard.rewrite !== undefined) input.command = guard.rewrite
    })
    await ctx.tool.transform((editor) => {
      editor.add({
        name: "ax",
        description:
          "Fetch a URL or local file with the ax CLI (AI-era curl). Returns status, headers, and body; supports CSS-selector extraction (--row/--table), markdown conversion (--md), structure discovery (--outline/--locate), and curl-style flags (-X, -H, -d, -u, -I). Use this for all web fetching/scraping instead of curl.",
        input: {
          type: "object",
          properties: {
            url: {
              type: "string",
              description: "URL to fetch (http/https), or a file path / - for stdin",
            },
            selector: {
              type: "string",
              description: "CSS selector to extract from the page",
            },
            flags: {
              type: "array",
              items: { type: "string" },
              description:
                'Extra ax CLI flags and values as separate strings, e.g. ["--outline"] or ["--md", "--budget", "800"], ["-H", "authorization: Bearer x", "-X", "POST", "-d", \'{"a":1}\']',
            },
          },
          required: ["url"],
          additionalProperties: false,
        },
        async execute(input) {
          const args = input as { url: string; selector?: string; flags?: string[] }
          const argv = ["ax", args.url]
          if (args.selector) argv.push(args.selector)
          if (args.flags?.length) argv.push(...args.flags)
          const res = await spawnText(argv)
          return { content: res.stderr ? `${res.stdout}\n# stderr\n${res.stderr}` : res.stdout }
        },
      })
    })
  },
})
