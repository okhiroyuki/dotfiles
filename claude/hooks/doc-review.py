#!/usr/bin/env python3
"""日本語Markdownの文書レビューを、変更量に応じてユーザーに提案する。

2 つの使い方がある。

    doc-review.py gate              Stop hook。stdin に hook 入力を受け取る
    doc-review.py mark FILE...      文書の現状を「確認済み」として記録する
    doc-review.py baseline FILE...  記録のない既存文書の編集前の本文を記録する（書き込み前に呼ぶ）

記録は文書と同じディレクトリの `.doc-review/<ファイル名>` に、確認した時点、
または初めて編集する直前の本文のコピーとして置く。
`.doc-review/.gitignore` に `*` を書き、記録自体は git の対象外にする。

gate は、このターンで書き込んだ `.md` ごとに記録との差分を数える。記録がない新規作成の文書は全文を差分とみなす。
変更した日本語が閾値を超える文書があれば、ターンの終了を止め、レビューするかをユーザーに確認させる。
実行するか、指摘を採用するかは常にユーザーが決める。
同じターンでレビュー確認の質問（選択肢に crit を含む AskUserQuestion）をすでに出していれば止めない。
crit のデーモンが動いていて、その文書をレビュー中であれば止めない。crit はラウンドごとに
差分をユーザーに見せるため、修正のたびに確認を出すと同じ質問のくり返しになる。
このとき本文を記録として保存し、crit を閉じたあとはそれ以降の変更だけを数える。
llm-wiki（~/Documents/llm-wiki）のページは判断の記録であり推敲対象ではないため、レビュー提案の対象外にする。
スキル起動の強制（require-tech-writing-skill）は llm-wiki にも適用される。

判断できない状況（入力の解析失敗・ターン識別子がない）は fail open で通す。
"""

from __future__ import annotations

import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_THRESHOLD = 400
JAPANESE_CHAR = re.compile(r"[぀-ヿ一-鿿]")
TARGET_SUFFIXES = (".md", ".markdown")
STATE_DIR = ".doc-review"
def _llm_wiki_root():
    """wiki の保存先(root)を llm-wiki の設定から読む。単一ソースは config.toml で、
    qmd 生成(scripts/gen-qmd-config.sh)と同じ方針。読めないときは既定値にフォールバックする。"""
    default = Path("~/Documents/llm-wiki").expanduser().resolve()
    config = Path(
        os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    ) / "llm-wiki" / "config.toml"
    try:
        for line in config.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("root") and "=" in line:
                val = line.partition("=")[2].strip().strip('"').strip("'")
                if val:
                    return Path(val).expanduser().resolve()
    except OSError:
        pass
    return default


# レビュー提案の対象外にするディレクトリ。llm-wiki の記録は判断のメモであり、
# 5 レビュアーによる推敲対象の文書ではない。
LLM_WIKI_ROOT = _llm_wiki_root()
STATE_HOOK = Path(__file__).with_name("doc-review-state.py")
# crit のデータ置き場。crit migrate-xdg（2026-12-20 実行済み）で reviews 等は
# ~/.local/state/crit に移ったため、XDG 側を先に解決し、legacy (~/.crit) にフォールバックする。
# テストでは環境変数で差し替える。
def _crit_dir():
    xdg_state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    new = Path(xdg_state) / "crit"
    if (new / "reviews").is_dir():
        return str(new)
    return "~/.crit"


DEFAULT_CRIT_DIR = _crit_dir()


def load_state_module():
    spec = importlib.util.spec_from_file_location("doc_review_state", STATE_HOOK)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def japanese_count(text: str) -> int:
    return len(JAPANESE_CHAR.findall(text))


def snapshot_path(doc: Path) -> Path:
    return doc.parent / STATE_DIR / doc.name


def changed_japanese(doc: Path) -> int:
    """記録した本文からの変更量を、変更行に含まれる日本語の文字数で返す。"""
    current = doc.read_text(encoding="utf-8").splitlines()
    snap = snapshot_path(doc)
    if not snap.exists():
        return japanese_count("\n".join(current))
    previous = snap.read_text(encoding="utf-8").splitlines()
    total = 0
    matcher = difflib.SequenceMatcher(a=previous, b=current, autojunk=False)
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        removed = japanese_count("\n".join(previous[a1:a2]))
        added = japanese_count("\n".join(current[b1:b2]))
        total += max(removed, added)
    return total


def is_target(doc: Path) -> bool:
    return (
        doc.suffix in TARGET_SUFFIXES
        and STATE_DIR not in doc.parts
        and "node_modules" not in doc.parts
        and ".git" not in doc.parts
        and not doc.resolve().is_relative_to(Path(LLM_WIKI_ROOT).resolve())
        and doc.is_file()
    )


def threshold() -> int:
    try:
        return int(os.environ.get("DOC_REVIEW_THRESHOLD", DEFAULT_THRESHOLD))
    except ValueError:
        return DEFAULT_THRESHOLD


def crit_dir() -> Path:
    return Path(os.environ.get("DOC_REVIEW_CRIT_DIR", DEFAULT_CRIT_DIR)).expanduser()


def crit_process_alive(pid: object) -> bool:
    """pid のプロセスが生きていて、crit であるかを返す。pid の再利用で誤判定しないよう名前も見る。

    インタプリタ経由の起動では argv[0] が ps の表示に出ない環境がある（macOS の
    フレームワーク Python など）ため、コマンド全体のトークンから basename が
    crit のものを探す。cron 経由など PATH で起動された crit は basename 一致で
    捕まる。crit という名前のファイルを引数に持つ別プロセスを誤認しうるが、
    それは crit のセッション記録が残っている場合に限る。
    """
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    except OSError:
        return False
    try:
        result = subprocess.run(
            ["ps", "-p", str(pid), "-o", "command="],
            capture_output=True, text=True, timeout=2, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    command = result.stdout.strip().split()
    return any(Path(tok).name == "crit" for tok in command)


def _read_json_dict(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def crit_review_docs() -> tuple[set[Path], set[str]]:
    """動いている crit セッションのレビュー対象を返す。

    `<crit>/sessions/<id>.json` はデーモンごとに pid・cwd・起動時の引数を持つ。
    引数はファイルかディレクトリで、cwd からの相対パスになりうる。
    引数なしで起動すると git の変更から対象を決めるため、`review.json` の `files`
    （リポジトリのルートからの相対パス）も集め、末尾一致で照合する。
    返り値は（引数から解決した絶対パス、review.json の相対パス）の組。
    """
    paths: set[Path] = set()
    relatives: set[str] = set()
    try:
        sessions = list((crit_dir() / "sessions").glob("*.json"))
    except OSError:
        return paths, relatives
    for session_file in sessions:
        session = _read_json_dict(session_file)
        if not crit_process_alive(session.get("pid")):
            continue
        cwd = Path(str(session.get("cwd") or "/"))
        for arg in session.get("args") or []:
            if isinstance(arg, str) and not arg.startswith("-"):
                try:
                    paths.add((cwd / arg).resolve())
                except (OSError, ValueError):
                    continue
        review_path = session.get("review_path")
        if isinstance(review_path, str):
            files = _read_json_dict(Path(review_path) / "review.json").get("files")
            if isinstance(files, dict):
                relatives.update(k for k in files if isinstance(k, str) and k)
    return paths, relatives


def in_crit_review(doc: Path, reviewed: tuple[set[Path], set[str]]) -> bool:
    paths, relatives = reviewed
    target = doc.resolve()
    if any(target == p or target.is_relative_to(p) for p in paths):
        return True
    text = target.as_posix()
    return any(text.endswith("/" + rel.lstrip("/")) for rel in relatives)


def gate() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    # 配列や数値など dict 以外の入力は判断できないとして fail open する。
    if not isinstance(payload, dict):
        return 0

    # 一度止めたあとの再停止では通す。記録の更新を忘れても無限ループにしない。
    if payload.get("stop_hook_active"):
        return 0

    # prompt_id 欠落時の "none" キー状態は参照しない。require ゲートと同じく、
    # ターンを特定できないときは判断できないとして fail open する。
    if not payload.get("prompt_id"):
        return 0

    try:
        state_module = load_state_module()
        state = state_module.read_state(payload) if state_module else None
        docs = [Path(p) for p in (state or {}).get("written", [])]
        asked = bool((state or {}).get("asked"))
    except (OSError, TypeError):
        return 0

    # このターンですでにレビュー確認を出していれば、同じ確認を再要求しない。
    # 5 人のレビュアーの経路は dig の採否確認でターンをまたぐため、mark は経路の終わりまで来ない。
    if asked:
        return 0

    limit = threshold()
    pending = []
    reviewed = None
    for doc in docs:
        if not is_target(doc):
            continue
        try:
            count = changed_japanese(doc)
        except (OSError, UnicodeDecodeError):
            continue
        if count <= limit:
            continue
        # crit を読むのは閾値を超えた文書があるときだけにする。
        if reviewed is None:
            reviewed = crit_review_docs()
        if in_crit_review(doc, reviewed):
            # crit の次のラウンドでユーザーが差分を見るので、ここまでを確認済みとする。
            save_snapshot(doc.resolve())
            continue
        first = not snapshot_path(doc).exists()
        pending.append((doc, count, first))

    if not pending:
        return 0

    lines = [
        f"- {doc}（{'新規・全文' if first else '前回確認または編集前から'} {count} 字）"
        for doc, count, first in pending
    ]
    mark = f"python3 ~/.claude/hooks/doc-review.py mark <ファイル>"
    print(
        "次の文書は日本語の変更量が閾値を超えています。ターンを終える前に以下を行ってください。\n"
        + "\n".join(lines)
        + "\n\n"
        "1. AskUserQuestion で、文書ごとにレビューするかユーザーに確認する。自分で判断して省略しない。"
        "選択肢と、選ばれたあとの進め方は ~/.claude/rules/review.md の「文書を書いたあとのレビュー確認」に従う\n"
        "2. どの選択肢が選ばれた場合も、その経路を終えたあとに"
        f" `{mark}` を実行して確認済みとして記録する",
        file=sys.stderr,
    )
    return 2


def save_snapshot(doc: Path) -> str | None:
    """文書の現在の本文を記録として保存する。失敗したら理由を返す。"""
    state = doc.parent / STATE_DIR
    # 保存先がシンボリックリンクだと copyfile がリンク先を上書きする。
    # 信頼できないチェックアウトからの攻撃を防ぐため、リンクなら使わない。
    if state.is_symlink():
        return f"保存先がシンボリックリンクです: {state}"
    try:
        state.mkdir(exist_ok=True)
    except OSError as e:
        return f"記録に失敗しました: {doc}（{e}）"
    ignore = state / ".gitignore"
    if ignore.is_symlink():
        # dangling symlink も exists() は False になるため、書く前に拒否する。
        return f"保存先がシンボリックリンクです: {ignore}"
    snapshot = state / doc.name
    # 一時ファイルはリンクをたどらない O_NOFOLLOW|O_EXCL で作り、
    # os.replace なら保存先がリンクでもリンク自体を差し替えるので安全。
    temporary = state / f".{doc.name}.{os.getpid()}.tmp"
    nofollow = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        if not ignore.exists():
            fd = os.open(ignore, nofollow, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("*\n")
        fd = os.open(temporary, nofollow, 0o600)
        with os.fdopen(fd, "wb") as dst, open(doc, "rb") as src:
            shutil.copyfileobj(src, dst)
        os.replace(temporary, snapshot)
    except OSError as e:
        return f"記録に失敗しました: {doc}（{e}）"
    return None


def mark(paths: list[str]) -> int:
    status = 0
    for raw in paths:
        doc = Path(raw).resolve()
        if not doc.is_file():
            print(f"見つかりません: {raw}", file=sys.stderr)
            status = 1
            continue
        error = save_snapshot(doc)
        if error:
            print(error, file=sys.stderr)
            status = 1
            continue
        print(f"記録しました: {doc}")
    return status


def baseline(raw: str) -> bool:
    """記録のない既存文書について、編集前の本文を記録として保存する。

    書き込み前の hook から呼ぶ。記録がないまま編集すると全文が差分になり、
    1 行の追記でもレビュー確認が出るため、編集前の本文を比較の基準にする。
    git の HEAD を基準にしないのは、ターン内でコミットすると差分が消えるからである。
    既に記録がある文書・新規作成・対象外の文書には何もしない。保存したら True を返す。
    """
    try:
        doc = Path(raw).resolve()
        if not is_target(doc) or snapshot_path(doc).exists():
            return False
        return save_snapshot(doc) is None
    except (OSError, ValueError):
        return False


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "gate":
        return gate()
    if len(sys.argv) >= 3 and sys.argv[1] == "mark":
        return mark(sys.argv[2:])
    if len(sys.argv) >= 3 and sys.argv[1] == "baseline":
        # 書き込み前に呼ばれるため、失敗しても書き込みは止めない（fail open）。
        for raw in sys.argv[2:]:
            baseline(raw)
        return 0
    print("使い方: doc-review.py gate | doc-review.py mark FILE... | doc-review.py baseline FILE...",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
