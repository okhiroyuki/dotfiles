#!/usr/bin/env python3
"""llm-wiki のブラックボックステスト（標準ライブラリのみ）。

CLI を一時 root に対して実行し、ファイル配置・_index.md/_log.md 更新・
命名規則・エラー処理を検証する。semble には依存しない（search は偽の semble で検証する）。

実行: python3 tools/cli/llm-wiki/test_llm-wiki.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "llm-wiki"

INDEX_TEMPLATE = """# Wiki Index

AI-managed knowledge base. Last updated: 2020-01-01

## Decisions
意思決定ログ（ADR）

- [ADR-001](Decisions/ADR-001-x.md) — 既存

## PRDs
1枚企画書（One Paper PRD）

## Concepts
概念・用語集

## Research
調査

## Sessions
セッションごとの学び

- [既存](sessions/2020-01-01-x.md) — 既存
"""


class WikiFixture(unittest.TestCase):
    """一時 root と XDG 設定を用意する共通の土台。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "wiki-root"
        self.xdg = self.base / "xdg"
        wiki = self.root / "wiki"
        for sub in ("Decisions", "PRDs", "Concepts", "research", "sessions"):
            (wiki / sub).mkdir(parents=True)
        (wiki / "_index.md").write_text(INDEX_TEMPLATE, encoding="utf-8")
        (wiki / "_log.md").write_text("# Log\n", encoding="utf-8")
        # ADR 採番テスト用に 001 と 003 を置く（次は 004 になるはず）
        (wiki / "Decisions" / "ADR-001-x.md").write_text("", encoding="utf-8")
        (wiki / "Decisions" / "ADR-003-y.md").write_text("", encoding="utf-8")
        self.run_cli("config", "set-root", str(self.root))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.xdg))
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
        )

    def index_text(self):
        return (self.root / "wiki" / "_index.md").read_text(encoding="utf-8")

    def log_text(self):
        return (self.root / "wiki" / "_log.md").read_text(encoding="utf-8")


class LwikiTest(WikiFixture):
    """add 等の基本動作を検証する。

    add はシークレット検査で gitleaks を要求する（fail-closed）。CI 環境には
    gitleaks が無いため、add を通すテストは偽の gitleaks を PATH に置く。
    """

    def setUp(self):
        super().setUp()
        self.bindir = self.base / "bin"
        self.bindir.mkdir()
        fake = self.bindir / "gitleaks"
        fake.write_text(FAKE_GITLEAKS, encoding="utf-8")
        fake.chmod(0o755)

    def run_cli(self, *args, stdin=None):
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.xdg))
        if getattr(self, "bindir", None):
            # setUp 後は偽 gitleaks を優先する（CI には本物が無い）
            env["PATH"] = "%s%s%s" % (self.bindir, os.pathsep, os.environ.get("PATH", ""))
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
        )
    # ---- config ----
    def test_config_roundtrip(self):
        got = self.run_cli("config", "get")
        self.assertEqual(got.returncode, 0)
        self.assertEqual(got.stdout.strip(), str(self.root))
        path = self.run_cli("config", "path")
        self.assertIn("llm-wiki/config.toml", path.stdout)

    # ---- config set-root をパス無しで実行してもクラッシュしない ----
    def test_config_set_root_without_path(self):
        r = self.run_cli("config", "set-root")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("パス", r.stderr)

    # ---- リンクされた設定ファイルは確認なしに書き換えない ----
    def test_config_set_root_symlink_requires_force(self):
        target = self.base / "real-config.toml"
        target.write_text('root = "/tmp/old"\n', encoding="utf-8")
        linked_xdg = self.base / "linked-xdg"
        (linked_xdg / "llm-wiki").mkdir(parents=True)
        (linked_xdg / "llm-wiki" / "config.toml").symlink_to(target)
        env = dict(os.environ, XDG_CONFIG_HOME=str(linked_xdg))
        run = lambda *args: subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, env=env)
        r = run("config", "set-root", str(self.root))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--force", r.stderr)
        self.assertIn(str(target), r.stderr)
        # 実体は書き換わっていない
        self.assertEqual(target.read_text(encoding="utf-8"), 'root = "/tmp/old"\n')
        # --force で書き換えると実体が更新される
        r = run("config", "set-root", str(self.root), "--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(str(self.root), target.read_text(encoding="utf-8"))
        # path サブコマンドは実体も表示する
        r = run("config", "path")
        self.assertEqual(r.returncode, 0)
        self.assertIn("実体: %s" % target.resolve(), r.stdout)

    # ---- 連鎖・相対リンクでも最終的な実体を解決して表示する ----
    def test_config_path_resolves_symlink_chain(self):
        target = self.base / "real-config.toml"
        target.write_text('root = "/tmp/x"\n', encoding="utf-8")
        chain_xdg = self.base / "chain-xdg"
        (chain_xdg / "llm-wiki").mkdir(parents=True)
        # link1 は絶対リンク、config.toml は link1 への相対リンクの連鎖
        (chain_xdg / "llm-wiki" / "link1").symlink_to(target)
        (chain_xdg / "llm-wiki" / "config.toml").symlink_to("link1")
        env = dict(os.environ, XDG_CONFIG_HOME=str(chain_xdg))
        r = subprocess.run([sys.executable, str(SCRIPT), "config", "path"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        # macOS では /var が /private/var に解決されるため、期待値も解決して比べる
        self.assertIn("実体: %s" % target.resolve(), r.stdout)

    # ---- add: decision ----
    def test_add_decision_autonumber_and_frontmatter(self):
        r = self.run_cli(
            "add", "--category", "decision", "--title", "Test Decision",
            "--slug", "test-decision", "--summary", "テスト用",
            "--stdin", stdin="本文サンプル",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        adr = self.root / "wiki" / "Decisions" / "ADR-004-test-decision.md"
        self.assertTrue(adr.exists(), "ADR は 004 に自動採番されるべき")
        content = adr.read_text(encoding="utf-8")
        self.assertIn("status: draft", content)
        self.assertIn("models_considered: []", content)
        self.assertIn("# Test Decision", content)
        self.assertIn("本文サンプル", content)
        # index/log 反映
        self.assertIn("(Decisions/ADR-004-test-decision.md) — テスト用", self.index_text())
        self.assertIn("add | Test Decision", self.log_text())
        # Last updated が更新される
        self.assertNotIn("Last updated: 2020-01-01", self.index_text())

    # ---- config: 特殊文字を含む root がラウンドトリップする ----
    def test_config_roundtrip_special_chars(self):
        weird = self.base / 'a"b\\c dir'  # 引用符・バックスラッシュ・空白を含む
        weird.mkdir()
        r = self.run_cli("config", "set-root", str(weird))
        self.assertEqual(r.returncode, 0, r.stderr)
        got = self.run_cli("config", "get")
        self.assertEqual(got.stdout.strip(), str(weird))

    # ---- add: --status で decision の frontmatter status を指定できる ----
    def test_add_decision_status_option(self):
        r = self.run_cli(
            "add", "--category", "decision", "--title", "Accepted One",
            "--slug", "acc", "--status", "accepted",
            "--stdin", stdin="本文",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        adr = self.root / "wiki" / "Decisions" / "ADR-004-acc.md"
        self.assertIn("status: accepted", adr.read_text(encoding="utf-8"))

    # ---- add: --status は decision 以外では無視され警告される ----
    def test_add_status_ignored_for_non_decision(self):
        r = self.run_cli(
            "add", "--category", "concept", "--title", "C", "--slug", "c",
            "--status", "accepted",
            "--stdin", stdin="本文",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("無視", r.stderr)
        self.assertNotIn("status:", (self.root / "wiki" / "Concepts" / "c.md").read_text(encoding="utf-8"))

    # ---- add: --dry-run は何も書き込まない ----
    def test_add_dry_run_writes_nothing(self):
        before_index, before_log = self.index_text(), self.log_text()
        r = self.run_cli(
            "add", "--category", "concept", "--title", "Preview", "--slug", "preview",
            "--summary", "s", "--dry-run", "--stdin", stdin="本文サンプル",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("[dry-run]", r.stdout)
        self.assertFalse((self.root / "wiki" / "Concepts" / "preview.md").exists())
        self.assertEqual(self.index_text(), before_index)
        self.assertEqual(self.log_text(), before_log)

    # ---- add: concept (空セクションへの初挿入で空行が入る) ----
    def test_add_concept_blank_line_after_description(self):
        r = self.run_cli(
            "add", "--category", "concept", "--title", "RAG", "--slug", "rag",
            "--summary", "検索拡張生成", "--stdin", stdin="本文",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / "wiki" / "Concepts" / "rag.md").exists())
        self.assertIn("概念・用語集\n\n- [RAG](Concepts/rag.md)", self.index_text())

    # ---- add: session は日付ファイル名 ----
    def test_add_session_dated_filename(self):
        r = self.run_cli(
            "add", "--category", "session", "--title", "Visit", "--slug", "visit-note",
            "--summary", "要約", "--stdin", stdin="本文",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        files = list((self.root / "wiki" / "sessions").glob("*-visit-note.md"))
        self.assertEqual(len(files), 1)
        self.assertRegex(files[0].name, r"^\d{4}-\d{2}-\d{2}-visit-note\.md$")

    # ---- add: 非ASCIIタイトル + slug 無し → エラー ----
    def test_add_nonascii_without_slug_errors(self):
        r = self.run_cli(
            "add", "--category", "concept", "--title", "日本語タイトル",
            "--summary", "x",
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("slug", r.stderr)

    # ---- add: 重複は上書きしない ----
    def test_add_duplicate_refused(self):
        args = ("add", "--category", "concept", "--title", "Dup", "--slug", "dup",
                "--summary", "s", "--stdin")
        self.assertEqual(self.run_cli(*args, stdin="本文").returncode, 0)
        dup = self.run_cli(*args, stdin="本文")
        self.assertEqual(dup.returncode, 2)
        self.assertIn("既に存在", dup.stderr)

    # ---- add: 空本文はエラーにする（タイトルだけのページを作らない） ----
    def test_add_empty_body_errors_cleanly(self):
        # 本文ソースなし（--stdin も --body-file も無い）
        r = self.run_cli(
            "add", "--category", "concept", "--title", "NoSource", "--slug", "nosource",
            "--summary", "s",
        )
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("本文が空", r.stderr)
        # 空の --stdin でも同じ
        r2 = self.run_cli(
            "add", "--category", "concept", "--title", "NoSource2", "--slug", "nosource2",
            "--summary", "s", "--stdin", stdin="",
        )
        self.assertEqual(r2.returncode, 2)
        self.assertIn("本文が空", r2.stderr)
        # ページも index/log も更新しない
        self.assertFalse((self.root / "wiki" / "Concepts" / "nosource.md").exists())
        self.assertFalse((self.root / "wiki" / "Concepts" / "nosource2.md").exists())

    # ---- add: 存在しない --body-file はトレースバックせずエラー終了 ----
    def test_add_missing_body_file_errors_cleanly(self):
        r = self.run_cli(
            "add", "--category", "concept", "--title", "NoBody", "--slug", "nobody",
            "--summary", "s", "--body-file", str(self.base / "does-not-exist.md"),
        )
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("body-file", r.stderr)
        # 本文ファイルは作られない
        self.assertFalse((self.root / "wiki" / "Concepts" / "nobody.md").exists())

    # ---- add: --body-file と --stdin の同時指定は排他エラー ----
    def test_add_body_file_and_stdin_mutually_exclusive(self):
        r = self.run_cli(
            "add", "--category", "concept", "--title", "Both", "--slug", "both",
            "--summary", "s", "--body-file", "/tmp/x.md", "--stdin",
            stdin="本文",
        )
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.root / "wiki" / "Concepts" / "both.md").exists())

    # ---- add: セクション欠落時はファイルを作らず index/log も変えない ----
    def test_add_missing_section_leaves_no_orphan(self):
        # PRDs セクションを含まない _index.md に差し替える
        idx = self.root / "wiki" / "_index.md"
        idx.write_text("# Wiki Index\n\nLast updated: 2020-01-01\n\n## Concepts\n概念\n",
                       encoding="utf-8")
        before_index = self.index_text()
        before_log = self.log_text()
        r = self.run_cli(
            "add", "--category", "prd", "--title", "Orphan", "--slug", "orphan",
            "--summary", "s",
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("セクション", r.stderr)
        # 本文ファイルが残っていない（孤児化しない）
        self.assertFalse((self.root / "wiki" / "PRDs" / "orphan.md").exists())
        # index/log は無変更
        self.assertEqual(self.index_text(), before_index)
        self.assertEqual(self.log_text(), before_log)

    # ---- add: --body-file 正常系 ----
    def test_add_with_body_file(self):
        bf = self.base / "body.md"
        bf.write_text("ファイル本文\n", encoding="utf-8")
        r = self.run_cli(
            "add", "--category", "concept", "--title", "FromFile", "--slug", "fromfile",
            "--summary", "s", "--body-file", str(bf),
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        content = (self.root / "wiki" / "Concepts" / "fromfile.md").read_text(encoding="utf-8")
        self.assertIn("ファイル本文", content)

    # ---- list: カテゴリ別に一覧し、タイトルも表示する ----
    def test_list_groups_and_shows_titles(self):
        self.run_cli("add", "--category", "concept", "--title", "RAG", "--slug", "rag",
                     "--summary", "s", "--stdin", stdin="本文")
        self.run_cli("add", "--category", "concept", "--title", "gRPC", "--slug", "grpc",
                     "--summary", "s", "--stdin", stdin="本文")
        self.run_cli("add", "--category", "prd", "--title", "One Pager", "--slug", "one",
                     "--summary", "s", "--stdin", stdin="本文")
        r = self.run_cli("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("## Concepts", r.stdout)
        self.assertIn("- Concepts/rag.md — RAG", r.stdout)
        self.assertIn("- Concepts/grpc.md — gRPC", r.stdout)
        self.assertIn("## PRDs", r.stdout)
        self.assertIn("- PRDs/one.md — One Pager", r.stdout)

    # ---- list --category: 指定カテゴリのみ ----
    def test_list_filtered_by_category(self):
        self.run_cli("add", "--category", "concept", "--title", "RAG", "--slug", "rag",
                     "--summary", "s", "--stdin", stdin="本文")
        self.run_cli("add", "--category", "prd", "--title", "One Pager", "--slug", "one",
                     "--summary", "s", "--stdin", stdin="本文")
        r = self.run_cli("list", "--category", "concept")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Concepts/rag.md", r.stdout)
        self.assertNotIn("PRDs/one.md", r.stdout)

    # ---- list: 対象が空ならその旨を出す（research は setUp で空） ----
    def test_list_empty(self):
        r = self.run_cli("list", "--category", "research")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ページがありません", r.stdout)

    # ---- read: root 相対 / wiki 相対フォールバック ----
    def test_read_resolves_paths(self):
        r1 = self.run_cli("read", "wiki/_index.md")
        self.assertEqual(r1.returncode, 0)
        self.assertIn("Wiki Index", r1.stdout)
        # wiki/ を省いても解決する
        r2 = self.run_cli("read", "_index.md")
        self.assertEqual(r2.returncode, 0)
        self.assertIn("Wiki Index", r2.stdout)
        r3 = self.run_cli("read", "does/not/exist.md")
        self.assertEqual(r3.returncode, 2)

    # ---- log 追記 ----
    def test_log_appends(self):
        r = self.run_cli("log", "lint | チェック実行")
        self.assertEqual(r.returncode, 0)
        self.assertIn("lint | チェック実行", self.log_text())

    # ---- root 未設定時のエラー ----
    def test_missing_root_errors(self):
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.base / "empty-xdg"))
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "add", "--category", "concept",
             "--title", "X", "--slug", "x", "--summary", "s"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("root", r.stderr)
        # 設定場所と設定コマンドの案内が欠落していないこと
        self.assertIn("host-private/config/llm-wiki/config.toml", r.stderr)
        self.assertIn("llm-wiki config set-root <path>", r.stderr)


FAKE_SEMBLE = """#!/usr/bin/env python3
import os, sys
sys.stdout.write(os.environ["FAKE_SEMBLE_OUT"])
"""


class SearchLiteralTest(WikiFixture):
    """search の完全一致併用を、固定の JSON を返す偽の semble で検証する。"""

    def setUp(self):
        super().setUp()
        wiki = self.root / "wiki"
        (wiki / "Concepts" / "a.md").write_text("# A\n無関係\n", encoding="utf-8")
        (wiki / "Concepts" / "b.md").write_text("# B\n本文にラックがある\n", encoding="utf-8")
        (wiki / "Decisions" / "ADR-005-rack.md").write_text(
            "---\ndate: x\n---\n# 検証用ラックの段設計\n", encoding="utf-8")
        (wiki / "_log.md").write_text("# Log\nラック\n", encoding="utf-8")
        bindir = self.base / "bin"
        bindir.mkdir()
        fake = bindir / "semble"
        fake.write_text(FAKE_SEMBLE, encoding="utf-8")
        fake.chmod(0o755)
        self.bindir = bindir

    def search(self, *args, semble_results):
        out = json.dumps({"query": "q", "results": semble_results})
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.xdg), FAKE_SEMBLE_OUT=out,
                   PATH="%s%s%s" % (self.bindir, os.pathsep, os.environ.get("PATH", "")))
        # 完全一致の併用は semble の経路で検証する。qmd は QmdSearchTest で扱う
        return subprocess.run([sys.executable, str(SCRIPT), "search", "--engine", "semble", *args],
                              capture_output=True, text=True, env=env)

    @staticmethod
    def hit(path, score=0.01):
        return {"file_path": path, "start_line": 1, "end_line": 2, "score": score, "content": "c"}

    def test_literal_hits_move_to_top(self):
        r = self.search("ラック", semble_results=[self.hit("Concepts/a.md"), self.hit("Concepts/b.md")])
        self.assertEqual(r.returncode, 0, r.stderr)
        paths = [x["file_path"] for x in json.loads(r.stdout)["results"]]
        # 語を含む semble の結果 → 補った一致（見出し一致） → 語を含まない結果。_log.md は数えない
        self.assertEqual(paths, ["Concepts/b.md", "Decisions/ADR-005-rack.md", "Concepts/a.md"])
        extra = json.loads(r.stdout)["results"][1]
        self.assertEqual(extra["match"], "literal")
        self.assertEqual(extra["start_line"], 4)

    def test_top_k_is_respected(self):
        r = self.search("ラック", "--", "-k", "1",
                        semble_results=[self.hit("Concepts/a.md")])
        paths = [x["file_path"] for x in json.loads(r.stdout)["results"]]
        self.assertEqual(paths, ["Decisions/ADR-005-rack.md"])

    def test_multi_word_query_keeps_semble_order(self):
        results = [self.hit("Concepts/a.md"), self.hit("Concepts/b.md")]
        r = self.search("ラック 段", semble_results=results)
        self.assertEqual(json.loads(r.stdout)["results"], results)

    def test_meta_pages_are_excluded(self):
        results = [self.hit("_index.md"), self.hit("Concepts/a.md"), self.hit("_log.md"),
                   self.hit("Concepts/b.md")]
        r = self.search("rack shelf", "--", "-k", "1", semble_results=results)
        self.assertEqual(r.returncode, 0, r.stderr)
        paths = [x["file_path"] for x in json.loads(r.stdout)["results"]]
        self.assertEqual(paths, ["Concepts/a.md"])

    def test_text_format_is_passed_through(self):
        r = self.search("ラック", "--", "--format", "text", semble_results=[self.hit("Concepts/a.md")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("ADR-005", r.stdout)


FAKE_QMD = """#!/usr/bin/env python3
import os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_QMD_LOG"], "a") as f:
    f.write(" ".join(args[:2]) + "\\n")
if args[:2] == ["collection", "show"]:
    if os.environ.get("FAKE_QMD_NO_COLLECTION"):
        sys.stderr.write("Collection not found\\n")
        sys.exit(1)
    print("Collection: wiki\\n  Path:     %s\\n  Pattern:  wiki/**/*.md" % os.environ["FAKE_QMD_ROOT"])
elif args[0] == "update":
    print("Indexed: %s new, 0 updated, 3 unchanged, 0 removed" % os.environ.get("FAKE_QMD_NEW", "0"))
elif args[0] == "embed":
    print("Done")
elif args[0] == "query":
    sys.stdout.write(os.environ["FAKE_QMD_OUT"])
"""


class QmdSearchTest(WikiFixture):
    """search が qmd を使い、使えないときに semble へ戻ることを、偽の qmd と semble で検証する。"""

    def setUp(self):
        super().setUp()
        wiki = self.root / "wiki"
        (wiki / "Concepts" / "a.md").write_text("# A\n", encoding="utf-8")
        self.bindir = self.base / "bin"
        self.bindir.mkdir()
        for name, body in (("qmd", FAKE_QMD), ("semble", FAKE_SEMBLE)):
            fake = self.bindir / name
            fake.write_text(body, encoding="utf-8")
            fake.chmod(0o755)
        self.log = self.base / "qmd.log"
        self.log.write_text("", encoding="utf-8")

    def search(self, *args, qmd_results=(), with_qmd=True, **extra_env):
        bindir = self.bindir
        if not with_qmd:
            bindir = self.base / "bin-semble-only"
            bindir.mkdir(exist_ok=True)
            (bindir / "semble").write_text(FAKE_SEMBLE, encoding="utf-8")
            (bindir / "semble").chmod(0o755)
        semble_out = json.dumps({"query": "q", "results": [
            {"file_path": "Concepts/a.md", "start_line": 1, "end_line": 1, "score": 0.01, "content": "c"}]})
        # 本物の qmd を拾わないよう、PATH は偽のコマンドと python3 の置き場所だけにする
        path = os.pathsep.join([str(bindir), str(Path(sys.executable).parent), "/usr/bin", "/bin"])
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.xdg), PATH=path,
                   FAKE_QMD_LOG=str(self.log), FAKE_QMD_ROOT=str(self.root),
                   FAKE_QMD_OUT=json.dumps(list(qmd_results)), FAKE_SEMBLE_OUT=semble_out)
        env.update(extra_env)
        return subprocess.run([sys.executable, str(SCRIPT), "search", *args],
                              capture_output=True, text=True, env=env)

    @staticmethod
    def qhit(rel, line=8, score=0.9):
        return {"docid": "#x", "score": score, "file": "qmd://wiki/" + rel, "line": line,
                "title": "t", "snippet": "@@ -7,4 @@ (6 before, 9 after)\n\n# 見出し\n本文1\n本文2"}

    def calls(self):
        return self.log.read_text(encoding="utf-8").split()

    def test_qmd_results_are_mapped_to_scope_relative_paths(self):
        r = self.search("棚の組み方", "--", "-k", "2", qmd_results=[
            self.qhit("wiki/_index.md"), self.qhit("wiki/Decisions/ADR-001-x.md"),
            self.qhit("raw/manual.md"), self.qhit("wiki/Concepts/a.md", line=3)])
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["engine"], "qmd")
        # メタページと wiki/ の外の結果は除く
        self.assertEqual([x["file_path"] for x in data["results"]],
                         ["Decisions/ADR-001-x.md", "Concepts/a.md"])
        self.assertEqual(data["results"][0]["content"], "# 見出し\n本文1\n本文2")
        self.assertEqual(data["results"][1]["start_line"], 3)

    def test_snippet_lines_are_limited(self):
        r = self.search("q", "--", "--max-snippet-lines", "1",
                        qmd_results=[self.qhit("wiki/Concepts/a.md")])
        self.assertEqual(json.loads(r.stdout)["results"][0]["content"], "# 見出し")

    def test_embed_runs_only_when_documents_changed(self):
        self.search("q", qmd_results=[self.qhit("wiki/Concepts/a.md")])
        self.assertNotIn("embed", self.calls())
        self.search("q", qmd_results=[self.qhit("wiki/Concepts/a.md")], FAKE_QMD_NEW="1")
        self.assertIn("embed", self.calls())

    def test_falls_back_to_semble_without_qmd(self):
        r = self.search("q", with_qmd=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["engine"], "semble")
        self.assertIn("qmd が見つかりません", r.stderr)

    def test_warns_when_qmd_collection_path_differs_from_root(self):
        # collection のパスが root からずれていると、結果が範囲外として捨てられて
        # 空になる。黙って空を返さず警告を出す
        r = self.search("q", qmd_results=[self.qhit("wiki/Concepts/a.md")],
                        FAKE_QMD_ROOT=str(self.root / "elsewhere"))
        self.assertIn("一致しません", r.stderr)
        self.assertIn(str(self.root / "elsewhere"), r.stderr)

    def test_falls_back_to_semble_without_collection(self):
        r = self.search("q", FAKE_QMD_NO_COLLECTION="1")
        self.assertEqual(json.loads(r.stdout)["engine"], "semble")
        self.assertIn("コレクションがありません", r.stderr)

    def test_engine_qmd_fails_instead_of_falling_back(self):
        r = self.search("--engine", "qmd", "q", FAKE_QMD_NO_COLLECTION="1")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")

    def test_other_scopes_use_semble(self):
        (self.root / "raw").mkdir()
        r = self.search("--scope", "root", "q")
        self.assertEqual(json.loads(r.stdout)["engine"], "semble")
        self.assertEqual(self.calls(), [])


FAKE_GITLEAKS = """#!/usr/bin/env python3
import os, sys
# 呼び出し引数を stderr に残す（--config が渡っているかの検証用。CLI は無視する）
sys.stderr.write("ARGV=" + " ".join(sys.argv[1:]) + "\\n")
sys.stdout.write(os.environ.get("FAKE_GITLEAKS_OUT", "[]"))
sys.exit(int(os.environ.get("FAKE_GITLEAKS_EXIT", "0")))
"""


class SecretScanTest(WikiFixture):
    """scan と add のシークレット検査を、偽の gitleaks で検証する。"""

    def setUp(self):
        super().setUp()
        self.bindir = self.base / "bin"
        self.bindir.mkdir()
        fake = self.bindir / "gitleaks"
        fake.write_text(FAKE_GITLEAKS, encoding="utf-8")
        fake.chmod(0o755)

    def cli(self, *args, stdin=None, out="[]", exit_code=0, with_gitleaks=True):
        if with_gitleaks:
            path = os.pathsep.join([str(self.bindir), os.environ.get("PATH", "")])
        else:
            # 偽物・本物の gitleaks を拾わないよう、python3 とシステム標準だけに絞る
            path = os.pathsep.join([str(Path(sys.executable).parent), "/usr/bin", "/bin"])
        env = dict(os.environ, XDG_CONFIG_HOME=str(self.xdg), PATH=path,
                   FAKE_GITLEAKS_OUT=out, FAKE_GITLEAKS_EXIT=str(exit_code))
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              input=stdin, capture_output=True, text=True, env=env)

    @staticmethod
    def finding(rule="slack-bot-token", line=2, match="REDACTED"):
        return [{"RuleID": rule, "StartLine": line, "Match": match,
                 "Fingerprint": ":%s:%d" % (rule, line)}]

    # ---- scan: クリーンなら終了コード 0 ----
    def test_scan_clean_succeeds(self):
        r = self.cli("scan", "--stdin", stdin="ただの本文")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("検知されませんでした", r.stdout)

    # ---- scan: 検知したら終了コード 1 で RuleID と行を報告する ----
    def test_scan_finding_reports_and_fails(self):
        r = self.cli("scan", "--stdin", stdin="本文",
                     out=json.dumps(self.finding()), exit_code=1)
        self.assertEqual(r.returncode, 1)
        self.assertIn("slack-bot-token", r.stderr)
        self.assertIn("行=2", r.stderr)
        # fingerprint を表示する（誤検知承認後に gitleaksignore へ蓄えるため）
        self.assertIn("fingerprint=:slack-bot-token:2", r.stderr)

    # ---- scan: gitleaks が無ければ fail-closed で終了コード 2 ----
    def test_scan_without_gitleaks_fails_closed(self):
        r = self.cli("scan", "--stdin", stdin="本文", with_gitleaks=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("gitleaks が見つかりません", r.stderr)

    # ---- scan: gitleaks の異常終了は解釈せず fail-closed ----
    def test_scan_abnormal_gitleaks_exit_fails_closed(self):
        r = self.cli("scan", "--stdin", stdin="本文", exit_code=3)
        self.assertEqual(r.returncode, 2)
        self.assertIn("異常終了", r.stderr)

    # ---- scan: 対象の指定が無ければエラー ----
    def test_scan_requires_target(self):
        r = self.cli("scan")
        self.assertEqual(r.returncode, 2)

    # ---- add: 検知したらページを作らず index/log も変えない ----
    def test_add_blocks_secret_before_write(self):
        before_index, before_log = self.index_text(), self.log_text()
        r = self.cli("add", "--category", "concept", "--title", "Leak", "--slug", "leak",
                     "--summary", "s", "--stdin", stdin="本文",
                     out=json.dumps(self.finding()), exit_code=1)
        self.assertEqual(r.returncode, 1)
        self.assertIn("ページは作成していません", r.stderr)
        self.assertFalse((self.root / "wiki" / "Concepts" / "leak.md").exists())
        self.assertEqual(self.index_text(), before_index)
        self.assertEqual(self.log_text(), before_log)

    # ---- add: --no-secret-scan で検査を省略できる（誤検知承認後の再実行用） ----
    def test_add_no_secret_scan_skips_check(self):
        r = self.cli("add", "--category", "concept", "--title", "Allowed", "--slug", "allowed",
                     "--summary", "s", "--stdin", stdin="本文",
                     out=json.dumps(self.finding()), exit_code=1)
        self.assertEqual(r.returncode, 1)
        r = self.cli("add", "--category", "concept", "--title", "Allowed", "--slug", "allowed",
                     "--summary", "s", "--no-secret-scan", "--stdin", stdin="本文",
                     out=json.dumps(self.finding()), exit_code=1)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / "wiki" / "Concepts" / "allowed.md").exists())

    # ---- add: gitleaks が無ければ書き込まない（fail-closed） ----
    def test_add_without_gitleaks_fails_closed(self):
        r = self.cli("add", "--category", "concept", "--title", "NoTool", "--slug", "notool",
                     "--summary", "s", "--stdin", stdin="本文", with_gitleaks=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("gitleaks が見つかりません", r.stderr)
        self.assertFalse((self.root / "wiki" / "Concepts" / "notool.md").exists())

    # ---- scan: カスタムルール（gitleaks.toml）を --config で渡す ----
    # fake の stderr は CLI が異常終了のときだけ報告するため、異常終了経路で確認する
    def test_scan_passes_custom_config(self):
        r = self.cli("scan", "--stdin", stdin="ただの本文", exit_code=3)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--config", r.stderr)
        self.assertIn("gitleaks.toml", r.stderr)

    # ---- scan: dotfiles 管理の gitleaksignore を -i で渡す ----
    def test_scan_passes_ignore_file(self):
        r = self.cli("scan", "--stdin", stdin="ただの本文", exit_code=3)
        self.assertEqual(r.returncode, 2)
        self.assertIn("-i", r.stderr)
        self.assertIn("gitleaksignore", r.stderr)


@unittest.skipUnless(shutil.which("gitleaks"), "gitleaks が無いためスキップ")
class RealGitleaksTest(WikiFixture):
    """本物の gitleaks での結合テスト（検知挙動の回帰を拾う）。"""

    SECRET_BODY = 'token = "xoxb-123456789012-1234567890123-abcdefghijklmnopqrst"'

    def test_add_blocks_real_secret(self):
        r = self.run_cli("add", "--category", "concept", "--title", "Leak", "--slug", "leak",
                         "--summary", "s", "--stdin", stdin=self.SECRET_BODY)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("シークレット", r.stderr)
        self.assertFalse((self.root / "wiki" / "Concepts" / "leak.md").exists())

    def test_scan_clean_body_succeeds(self):
        r = self.run_cli("scan", "--stdin", stdin="シークレットを含まない本文")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_scan_detects_real_secret(self):
        r = self.run_cli("scan", "--stdin", stdin=self.SECRET_BODY)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("slack-bot-token", r.stderr)
        # --redact 済みのため、値そのものは出力に現れない
        self.assertNotIn("abcdefghijklmnopqrst", r.stderr)

    # ---- カスタムルール（gitleaks.toml）の結合テスト ----

    def test_scan_detects_my_number(self):
        r = self.run_cli("scan", "--stdin", stdin="番号は 123456789018 です。")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("japan-my-number", r.stderr)
        # --redact 済みのため、番号そのものは出力に現れない
        self.assertNotIn("123456789018", r.stderr)

    def test_scan_detects_my_number_with_hyphen(self):
        r = self.run_cli("scan", "--stdin", stdin="番号は 1234-5678-9018 です。")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("japan-my-number", r.stderr)

    def test_scan_detects_medical_and_employee_id(self):
        r = self.run_cli("scan", "--stdin",
                         stdin="患者ID: A1234 の記録を社員番号 98765 が参照した。")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("japan-medical-id", r.stderr)
        self.assertIn("japan-employee-id", r.stderr)

    def test_scan_ignores_spec_description(self):
        # ラベルだけ・値を伴わない仕様説明は検知しない（ルールの誤検知防止の回帰）
        for line in ("患者IDは10桁の数字で構成する。",
                     "社員番号の一覧は HR システムで管理する。",
                     "患者番号と受付番号は別の体系である。"):
            r = self.run_cli("scan", "--stdin", stdin=line)
            self.assertEqual(r.returncode, 0, line + " / " + r.stderr)

    def test_add_blocks_pii_and_skips_with_flag(self):
        r = self.run_cli("add", "--category", "concept", "--title", "PII", "--slug", "pii",
                         "--summary", "s", "--stdin", stdin="患者ID: A1234 を確認した。")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ページは作成していません", r.stderr)
        self.assertFalse((self.root / "wiki" / "Concepts" / "pii.md").exists())
        r = self.run_cli("add", "--category", "concept", "--title", "Allowed", "--slug", "allowed",
                         "--summary", "s", "--no-secret-scan", "--stdin", stdin="患者ID: A1234")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / "wiki" / "Concepts" / "allowed.md").exists())


class BackupRestoreTest(WikiFixture):
    def backup(self):
        dest = self.base / "backups"
        r = self.run_cli("backup", "--dest", str(dest))
        self.assertEqual(r.returncode, 0, r.stderr)
        archives = list(dest.iterdir())
        self.assertEqual(len(archives), 1, archives)  # .partial が残らない
        return archives[0]

    def test_roundtrip_keeps_all_files(self):
        for rel in ("raw/doc.pdf", ".git/objects/ab/cd", "secret/memo.md"):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(rel.encode())
        (self.root / ".git" / "objects" / "ab" / "cd").chmod(0o444)
        (self.root / ".DS_Store").write_bytes(b"x")
        archive = self.backup()
        self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
        to = self.base / "restored"
        r = self.run_cli("restore", str(archive), "--to", str(to))
        self.assertEqual(r.returncode, 0, r.stderr)

        def snapshot(base):
            return {p.relative_to(base).as_posix(): p.read_bytes()
                    for p in base.rglob("*") if p.is_file() and p.name != ".DS_Store"}

        self.assertEqual(snapshot(to), snapshot(self.root))
        self.assertFalse((to / ".DS_Store").exists())

    def test_restore_refuses_non_empty_target(self):
        archive = self.backup()
        before = self.index_text()
        r = self.run_cli("restore", str(archive))
        self.assertEqual(r.returncode, 2)
        self.assertIn("空ではありません", r.stderr)
        self.assertEqual(self.index_text(), before)

    def test_restore_into_configured_root(self):
        archive = self.backup()
        shutil.rmtree(self.root)
        self.root.mkdir()
        r = self.run_cli("restore", str(archive))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / "wiki" / "_index.md").is_file())

    def test_broken_archive_leaves_no_target(self):
        archive = self.backup()
        archive.write_bytes(archive.read_bytes()[:100])
        to = self.base / "restored"
        r = self.run_cli("restore", str(archive), "--to", str(to))
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertFalse(to.exists())

    def test_backup_rejects_dest_inside_root(self):
        r = self.run_cli("backup", "--dest", str(self.root / "bk"))
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.root / "bk").exists())

    def test_backup_rejects_link_outside_root(self):
        (self.root / "out").symlink_to("/etc/hosts")
        dest = self.base / "backups"
        r = self.run_cli("backup", "--dest", str(dest))
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(list(dest.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
