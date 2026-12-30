// コマンド文字列を単一コマンド前提で単語分割する。
// シェルのメタ文字（;&| など）は区切りとして扱わない（トークンに残る）。
// 呼び出し側でメタ文字の有無を別途判定すること（rtk.ts の UNSAFE と同じく）。
export function splitShellWords(input: string): string[] | null {
  const tokens: string[] = []
  let cur = ""
  let hasToken = false
  let i = 0
  while (i < input.length) {
    const ch = input[i]
    if (ch === "'") {
      const end = input.indexOf("'", i + 1)
      if (end === -1) return null
      cur += input.slice(i + 1, end)
      hasToken = true
      i = end + 1
    } else if (ch === '"') {
      hasToken = true
      i++
      let closed = false
      while (i < input.length && input[i] !== '"') {
        if (input[i] === "\\" && ['"', "\\", "$", "`"].includes(input[i + 1])) {
          cur += input[i + 1]
          i += 2
        } else {
          cur += input[i]
          i++
        }
      }
      if (i >= input.length) return null
      i++
    } else if (ch === "\\") {
      if (i + 1 >= input.length) return null
      cur += input[i + 1]
      hasToken = true
      i += 2
    } else if (/\s/.test(ch)) {
      if (hasToken) tokens.push(cur)
      cur = ""
      hasToken = false
      i++
    } else {
      cur += ch
      hasToken = true
      i++
    }
  }
  if (hasToken) tokens.push(cur)
  return tokens
}
