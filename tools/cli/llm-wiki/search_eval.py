#!/usr/bin/env python3
"""llm-wiki search の品質eval（ゴールドセット方式）。

評価セットの各クエリを実際の root(設定済み)に対して
`llm-wiki search` で実行し、top-1 が正解ページと一致するか(的中率)、
正解ページが top-k の何位にあるか、
ノイズケースでは top1-top2 のスコア差(平たさ)を報告する。

評価セットは次の順で探す。wiki の中身はマシンごとに違うため、
マシン固有の評価セットは wiki 側(dotfiles の管理外)に置く。
  1. --gold で指定したファイル
  2. <base>/search_evals.json（base は --base。未指定なら root）
  3. このスクリプトと同じ場所の search_evals.json
正解ページが base 配下に存在しないケースは「対象外」として的中率に数えない。
リポジトリ内 ADR(dotfiles/.claude/docs/adr) の評価は
--base ~/dotfiles --collection dotfiles-adr --gold <adr用gold> で行う。

検索エンジンは --engine で切り替え、同じ評価セットで比べられる。
  llm-wiki : llm-wiki search（qmd の埋め込み検索。使えなければ semble）
  semble   : llm-wiki search --engine semble（既定）
  qmd-vec  : qmd query "vec: <q>" --no-rerank（rules/llm-wiki.md の第2ルート）
  qmd-bm25 : qmd search（モデルを読まない BM25）
各クエリについて、実行時間・子プロセスの CPU 時間・ピークメモリ・
GPU 使用率（ioreg の Device Utilization % を 0.1 秒ごとに標本化）も記録する。
GPU 使用率はマシン全体の値なので、他の GPU 負荷がない状態で測る。

実行: python3 tools/cli/llm-wiki/search_eval.py [--json] [--gold <path>] [--engine <name>]
      [--base <path>] [--collection <name>]
"""

import argparse
import json
import re
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
BUNDLED_GOLD = BASE / "search_evals.json"
GOLD_NAME = "search_evals.json"
TOP_K = 10


def get_root() -> Path:
    proc = subprocess.run(["llm-wiki", "config", "get"], capture_output=True, text=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        sys.stderr.write("llm-wiki の root を取得できません:\n%s\n" % proc.stderr)
        sys.exit(2)
    return Path(proc.stdout.strip()).expanduser()


def resolve_gold(arg, base: Path) -> Path:
    if arg:
        return Path(arg).expanduser()
    local = base / GOLD_NAME
    return local if local.is_file() else BUNDLED_GOLD


QMD_COLLECTION = "wiki"
ENGINES = {
    # PATH 上の llm-wiki ではなく、このスクリプトと同じ場所の版を測る
    "llm-wiki": lambda q, k: [str(BASE / "llm-wiki"), "search", q, "--top-k", str(k)],
    "semble": lambda q, k: [str(BASE / "llm-wiki"), "search", "--engine", "semble", q, "--top-k", str(k)],
    "qmd-vec": lambda q, k: ["qmd", "query", "vec: " + q, "--no-rerank", "--json",
                             "-n", str(k), "-c", QMD_COLLECTION],
    "qmd-bm25": lambda q, k: ["qmd", "search", q, "--json", "-n", str(k), "-c", QMD_COLLECTION],
}
GPU_RE = re.compile(r'"Device Utilization %"=(\d+)')
MAXRSS_RE = re.compile(r"^\s*(\d+)\s+maximum resident set size", re.M)


def gpu_utilization():
    """Apple GPU の使用率(%)。取れない環境では None。"""
    try:
        out = subprocess.run(["ioreg", "-r", "-d", "1", "-c", "IOAccelerator"],
                             capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = GPU_RE.search(out)
    return int(m.group(1)) if m else None


def measure(argv):
    """argv を /usr/bin/time -l 経由で実行し、出力と負荷の指標を返す。

    CPU 時間とピークメモリは time が子孫プロセスまで含めて集計した値
    （llm-wiki → semble のような孫プロセスも含む）。
    """
    samples, stop = [], threading.Event()

    def sampler():
        while not stop.is_set():
            v = gpu_utilization()
            if v is not None:
                samples.append(v)
            stop.wait(0.1)

    t = threading.Thread(target=sampler, daemon=True)
    start = time.perf_counter()
    t.start()
    proc = subprocess.run(["/usr/bin/time", "-l", *argv], capture_output=True, text=True)
    wall = time.perf_counter() - start
    stop.set()
    t.join()
    m_user = re.search(r"([\d.]+)\s+user", proc.stderr)
    m_sys = re.search(r"([\d.]+)\s+sys", proc.stderr)
    m_rss = MAXRSS_RE.search(proc.stderr)
    metrics = {
        "wall_s": round(wall, 3),
        "cpu_s": round(float(m_user.group(1)) + float(m_sys.group(1)), 3) if m_user and m_sys else None,
        "max_rss_mb": round(int(m_rss.group(1)) / 1024 / 1024, 1) if m_rss else None,  # macOS は bytes
        "gpu_mean_pct": round(statistics.mean(samples), 1) if samples else None,
        "gpu_max_pct": max(samples) if samples else None,
    }
    return proc, metrics


def run_search(engine: str, query: str, top_k: int = TOP_K):
    """検索を実行し、[{name, score}] と負荷の指標を返す。"""
    proc, metrics = measure(ENGINES[engine](query, top_k))
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        sys.stderr.write("search 出力がJSONではありません:\n%s\n%s\n" % (proc.stdout, proc.stderr))
        sys.exit(2)
    if engine in ("semble", "llm-wiki"):
        results = [{"name": Path(r["file_path"]).name, "score": r["score"]} for r in data["results"]]
    else:
        # qmd://wiki/<root 相対パス>。qmd は文書単位で返す
        results = [{"name": Path(r["file"]).name, "score": r["score"]} for r in data]
    return results, metrics


def summarize_metrics(all_metrics):
    def vals(key):
        return [m[key] for m in all_metrics if m[key] is not None]
    walls = sorted(vals("wall_s"))
    summary = {"queries": len(all_metrics)}
    if walls:
        summary["wall_median_s"] = round(statistics.median(walls), 3)
        summary["wall_p95_s"] = round(walls[min(len(walls) - 1, int(0.95 * len(walls)))], 3)
        summary["wall_total_s"] = round(sum(walls), 2)
    if vals("cpu_s"):
        summary["cpu_mean_s"] = round(statistics.mean(vals("cpu_s")), 3)
        # CPU 時間 / 実行時間。1.0 で 1 コア分を使い切った状態
        summary["cpu_cores_mean"] = round(sum(vals("cpu_s")) / sum(walls), 2)
    if vals("max_rss_mb"):
        summary["max_rss_mb"] = max(vals("max_rss_mb"))
    if vals("gpu_mean_pct"):
        summary["gpu_mean_pct"] = round(statistics.mean(vals("gpu_mean_pct")), 1)
        summary["gpu_max_pct"] = max(vals("gpu_max_pct"))
    return summary


def main() -> int:
    global QMD_COLLECTION
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="機械可読なJSONで出力する")
    ap.add_argument("--flat-gap", type=float, default=0.05,
                    help="top1-top2 スコア差がこの比率以下なら「フラット」とみなす")
    ap.add_argument("--gold", help="評価セットのパス（既定: <root>/search_evals.json、なければ同梱ファイル）")
    ap.add_argument("--engine", choices=sorted(ENGINES), default="semble", help="検索エンジン（既定: semble）")
    ap.add_argument("--collection", default=QMD_COLLECTION,
                    help="qmd-vec / qmd-bm25 が検索するコレクション（既定: wiki）")
    ap.add_argument("--base", help="expected の存在確認と既定goldの起点（既定: root）。"
                                   "リポジトリ内 ADR など wiki 外の実体を測るときに指定する")
    args = ap.parse_args()

    root = get_root()
    base = Path(args.base).expanduser() if args.base else root
    QMD_COLLECTION = args.collection
    gold_path = resolve_gold(args.gold, base)
    try:
        gold = json.loads(gold_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.stderr.write("エラー: 評価セットが見つかりません: %s\n" % gold_path)
        return 2
    except json.JSONDecodeError as e:
        sys.stderr.write("エラー: 評価セットが JSON として読めません: %s (%s)\n" % (gold_path, e))
        return 2
    hits, in_topk, noise_cases = [], [], []
    rows, skipped = [], []
    by_kind = {}  # kind -> [(top1 的中, top-k 到達)]
    all_metrics = []
    idle_gpu = gpu_utilization()

    for q in gold["queries"]:
        if q["expected"] is not None and not (base / q["expected"]).is_file():
            # 別マシンの wiki や別の起点を前提にしたケース。ここでは測れないので数えない
            skipped.append(q["query"])
            rows.append({"query": q["query"], "status": "skipped",
                         "reason": "正解ページが base 配下にない: %s" % q["expected"]})
            continue
        results, metrics = run_search(args.engine, q["query"])
        all_metrics.append(metrics)
        if not results:
            rows.append({"query": q["query"], "status": "no-results", **metrics})
            if q["expected"] is None:
                noise_cases.append(True)
            else:
                hits.append(False)
                in_topk.append(False)
                if q.get("kind"):
                    rows[-1]["kind"] = q["kind"]
                    by_kind.setdefault(q["kind"], []).append((False, False))
            continue

        top1, top2 = results[0], (results[1] if len(results) > 1 else None)
        if q["expected"] is None:
            gap = (top1["score"] - top2["score"]) if top2 else 1.0
            gap_ratio = gap / top1["score"] if top1["score"] else 1.0
            flat = gap_ratio <= args.flat_gap
            rows.append({
                "query": q["query"], "status": "noise-check",
                "top1": top1["name"], "top1_score": round(top1["score"], 4),
                "top2": top2["name"] if top2 else None,
                "gap_ratio": round(gap_ratio, 3), "flat": flat, **metrics,
            })
            noise_cases.append(not flat)
        else:
            # file_path はエンジンごとに起点が違うため、
            # root 相対の expected とは名前だけで比べる。ページ名はこの wiki 内で一意。
            names = [r["name"] for r in results]
            expected = Path(q["expected"]).name
            ok = names[0] == expected
            # 同じページが複数チャンクで返るので、最初に現れた順位を採る
            rank = names.index(expected) + 1 if expected in names else None
            rows.append({
                "query": q["query"], "status": "hit-check",
                "expected": expected,
                "actual": names[0], "top1_score": round(top1["score"], 4),
                "rank": rank, "pass": ok, **metrics,
            })
            if q.get("kind"):
                rows[-1]["kind"] = q["kind"]
                by_kind.setdefault(q["kind"], []).append((ok, rank is not None))
            hits.append(ok)
            in_topk.append(rank is not None)

    hit_rate = sum(hits) / len(hits) if hits else float("nan")
    topk_rate = sum(in_topk) / len(in_topk) if in_topk else float("nan")
    clean_rate = sum(noise_cases) / len(noise_cases) if noise_cases else float("nan")

    load = summarize_metrics(all_metrics)
    load["gpu_idle_pct_before"] = idle_gpu
    if args.json:
        print(json.dumps({"engine": args.engine, "gold": str(gold_path), "root": str(root),
                          "base": str(base), "collection": QMD_COLLECTION,
                          "load": load,
                          "hit_rate_hitcheck": hit_rate, "topk_rate_hitcheck": topk_rate,
                          "distinct_rate_noisecheck": clean_rate,
                          "skipped": len(skipped), "rows": rows}, ensure_ascii=False, indent=2))
    else:
        print("エンジン  : %s" % args.engine)
        print("評価セット: %s" % gold_path)
        print("root      : %s" % root)
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        print("-" * 60)
        print("正解ケース top-1 的中率      : %d/%d = %s" % (sum(hits), len(hits), fmt_rate(hit_rate)))
        print("正解ケース top-%d 内の到達率 : %d/%d = %s" % (TOP_K, sum(in_topk), len(in_topk), fmt_rate(topk_rate)))
        print("ノイズケースの自動識別率(フラットでない): %d/%d" % (
            sum(noise_cases), len(noise_cases)))
        for kind, rs in by_kind.items():
            print("  %s: top-1 %d/%d, top-%d 到達 %d/%d" % (
                kind, sum(r[0] for r in rs), len(rs), TOP_K, sum(r[1] for r in rs), len(rs)))
        if skipped:
            print("対象外（正解ページが base 配下にない）: %d 件" % len(skipped))
        print("負荷: " + json.dumps(load, ensure_ascii=False))
    sys.stdout.flush()
    if skipped and not hits:
        sys.stderr.write("警告: 正解ケースがすべて対象外です。評価セット %s は base %s に合っていません。%s\n"
                         % (gold_path, base, next_step_hint(gold_path, base)))
        return 1
    return 0


def next_step_hint(gold_path: Path, base: Path) -> str:
    local = base / GOLD_NAME
    if not local.is_file():
        return "%s を作ってください。" % local
    if gold_path.resolve() == local.resolve():
        return "expected のパスが base 相対で実在するページを指しているか見直してください。"
    return "この wiki 用の評価セット %s があります。--gold を外して実行してください。" % local


def fmt_rate(rate: float) -> str:
    return "n/a" if rate != rate else "%.1f%%" % (100 * rate)


if __name__ == "__main__":
    sys.exit(main())
