// OpenCode プラグイン（ax-fetch の curl → ax 強制）のテスト。
// 実行: `node --test host-private/config/opencode/tests/` （mise run test から呼ばれる）
//
// 判定は Claude 側 claude/hooks/test_curl_guard.py と同値を保つ。
// 変換表（VALUE_FLAGS・DROP_FLAGS など）を変えたときは両方のテストを更新する。

import assert from "node:assert/strict"
import test from "node:test"

const { curlGuard, curlToAx } = await import("../plugins/ax-fetch.ts")

test("単純な curl コマンドを ax に書き換える", () => {
  const cases: [string, string][] = [
    ["curl -fsSL https://example.com", "ax https://example.com -f"],
    ["curl -s https://example.com", "ax https://example.com"],
    [
      "curl -X POST -H 'content-type: application/json' -d '{\"a\":1}' https://api.example.com/x",
      "ax https://api.example.com/x -X POST -H 'content-type: application/json' -d '{\"a\":1}'",
    ],
    ["curl -o out.json https://example.com/data", "ax https://example.com/data -o out.json"],
    ["curl -m5 https://e.com", "ax https://e.com -m 5"],
    ["curl -XPOST https://e.com", "ax https://e.com -X POST"],
    ["curl -A 'My UA' https://e.com", "ax https://e.com -H 'user-agent: My UA'"],
    ["curl --user-agent=Foo https://e.com", "ax https://e.com -H 'user-agent: Foo'"],
    [
      "curl --json '{\"x\":1}' https://e.com",
      "ax https://e.com -H 'content-type: application/json' -H 'accept: application/json' -d '{\"x\":1}'",
    ],
    ["curl -I https://e.com", "ax https://e.com -I"],
    ["curl --head https://e.com", "ax https://e.com -I"],
    ["curl -u user:pass https://e.com", "ax https://e.com -u user:pass"],
    ["curl -kfi https://e.com", "ax https://e.com -k -f"],
    ["curl --compressed -L https://e.com", "ax https://e.com"],
    ["curl --url https://e.com -I", "ax https://e.com -I"],
    ["curl -d@req.json https://e.com", "ax https://e.com -d @req.json"],
    ["curl -f -o 'a b.json' https://e.com", "ax https://e.com -f -o 'a b.json'"],
  ]
  for (const [command, expected] of cases) {
    const guard = curlGuard(command)
    assert.equal(guard.rewrite, expected, command)
    assert.equal(guard.deny, undefined, command)
  }
})

test("環境変数代入と絶対パスの curl も書き換える", () => {
  assert.equal(curlGuard("FOO=1 curl https://e.com").rewrite, "ax https://e.com")
  assert.equal(curlGuard("/usr/bin/curl https://e.com").rewrite, "ax https://e.com")
})

test("変換できないフラグは deny 理由を返す", () => {
  for (const command of ["curl --retry 3 https://e.com", "curl -F a=b https://e.com"]) {
    const guard = curlGuard(command)
    assert.match(guard.deny ?? "", /変換できません/, command)
    assert.match(guard.deny ?? "", /ax <url> \[flags\.\.\.\]/, command)
  }
})

test("URL なし・余分な位置引数は deny", () => {
  assert.match(curlGuard("curl").deny ?? "", /URL がありません/)
  assert.match(curlToAx(["https://a.com", "https://b.com"]).deny ?? "", /URL 以外の引数/)
})

test("連結・パイプの中の curl は deny", () => {
  for (const command of ["cd /tmp && curl https://e.com", "curl -s https://e.com | jq ."]) {
    const guard = curlGuard(command)
    assert.match(guard.deny ?? "", /ax/, command)
    assert.equal(guard.rewrite, undefined, command)
  }
})

test("curl を含まない・引数としての curl は素通り", () => {
  assert.deepEqual(curlGuard("ls"), {})
  assert.deepEqual(curlGuard("rg curl src"), {})
  assert.deepEqual(curlGuard("echo curl"), {})
})
