#!/usr/bin/env python3
"""curl-guard.py の回帰テスト。

OpenCode 側 ax-fetch.ts の curlGuard と同値を保つためのケースも含む。
TS 側の判定を変えたときはここも更新する。
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).parent / "curl-guard.py"


def guard(command: str, tool: str = "Bash") -> str | None:
    payload = {"tool_name": tool, "tool_input": {"command": command}}
    r = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload), capture_output=True, text=True, check=False,
    )
    assert r.returncode == 0, r.stderr
    if not r.stdout.strip():
        return None
    return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"]


class CurlGuardTest(unittest.TestCase):
    def test_no_curl_passes_through(self):
        for command in ["ls", "rg curl src", "echo curl", "curling スケジュールを調べて"]:
            self.assertIsNone(guard(command), command)

    def test_non_bash_tool_passes_through(self):
        self.assertIsNone(guard("curl https://e.com", tool="PowerShell"))

    def test_simple_curl_suggests_ax(self):
        cases = {
            "curl -fsSL https://example.com": "ax https://example.com -f",
            "curl -s https://example.com": "ax https://example.com",
            "curl -X POST -H 'content-type: application/json' -d '{\"a\":1}' https://api.example.com/x":
                "ax https://api.example.com/x -X POST -H 'content-type: application/json' -d '{\"a\":1}'",
            "curl -o out.json https://example.com/data": "ax https://example.com/data -o out.json",
            "curl -m5 https://e.com": "ax https://e.com -m 5",
            "curl -XPOST https://e.com": "ax https://e.com -X POST",
            "curl -A 'My UA' https://e.com": "ax https://e.com -H 'user-agent: My UA'",
            "curl --user-agent=Foo https://e.com": "ax https://e.com -H 'user-agent: Foo'",
            "curl --json '{\"x\":1}' https://e.com":
                "ax https://e.com -H 'content-type: application/json' -H 'accept: application/json' -d '{\"x\":1}'",
            "curl -I https://e.com": "ax https://e.com -I",
            "curl --head https://e.com": "ax https://e.com -I",
            "curl -u user:pass https://e.com": "ax https://e.com -u user:pass",
            "curl -kfi https://e.com": "ax https://e.com -k -f",
            "curl --compressed -L https://e.com": "ax https://e.com",
            "curl --url https://e.com -I": "ax https://e.com -I",
            "curl -d@req.json https://e.com": "ax https://e.com -d @req.json",
            "curl -f -o 'a b.json' https://e.com": "ax https://e.com -f -o 'a b.json'",
            "FOO=1 curl https://e.com": "ax https://e.com",
            "/usr/bin/curl https://e.com": "ax https://e.com",
        }
        for command, expected in cases.items():
            reason = guard(command)
            self.assertIsNotNone(reason, command)
            self.assertIn(f"`{expected}`", reason, command)

    def test_unconvertible_curl_denies_with_reason(self):
        cases = [
            "curl --retry 3 https://e.com",
            "curl -F a=b https://e.com",
            "curl https://a.com https://b.com",
            "curl",
        ]
        for command in cases:
            reason = guard(command)
            self.assertIsNotNone(reason, command)
            self.assertIn("`ax <url> [flags...]`", reason, command)

    def test_compound_command_denies(self):
        cases = [
            "cd /tmp && curl https://e.com",
            "curl -s https://e.com | jq .",
            "echo hi > /dev/null; curl https://e.com",
        ]
        for command in cases:
            reason = guard(command)
            self.assertIsNotNone(reason, command)
            self.assertIn("単独の ax コマンド", reason, command)


if __name__ == "__main__":
    unittest.main(verbosity=2)
