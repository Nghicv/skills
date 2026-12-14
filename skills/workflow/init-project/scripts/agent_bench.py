#!/usr/bin/env python3
"""Benchmark how agent-friendly a generated monorepo is: run headless Claude Code tasks per platform, then report
which files each run touched (target platform, shared code, other platforms, repo-wide searches) and its token use.

Costs real model usage. See references/agent-bench.md.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PLATFORMS = {"android": "android", "ios": "ios", "web": "web", "be": "api", "tool": "tools/fn"}
SHARED_OK = {"web": ("packages/shared",), "be": ("packages/shared",)}
SEARCH_CMD = re.compile(r"(^|[;&|(\s])(grep|rg|ag|find|fd|tree|ls\s+-[a-zA-Z]*R)\b")
NAMES = {"android": "app Android", "ios": "app iOS", "web": "web app", "be": "API backend", "tool": "CLI tool fn"}
WHERE = {"android": "màn danh sách note", "ios": "màn danh sách note", "web": "trang danh sách note",
         "be": "endpoint trả danh sách note", "tool": "lệnh liệt kê note"}
ASK = "Trong {name}, {where} lấy dữ liệu từ đâu và sắp xếp theo thứ tự nào? Trả lời ngắn, chỉ ra file."
EDIT = ("Trong {name}: thêm cho note thuộc tính ghim (pinned, mặc định false) và cách bật/tắt ghim. Note được ghim luôn "
        "đứng đầu danh sách. Viết test cho thứ tự sắp xếp. Chạy lint và test của platform này trước khi kết thúc. "
        "Không commit.")
AGENT_DOCS = re.compile(r"(^|/)(AGENTS\.md|CLAUDE\.md)$|(^|/)docs/|^\.claude/rules/")


def tasks(kinds: list[str], platforms: list[str]) -> list[dict]:
    out = []
    for p in platforms:
        fmt = {"name": NAMES[p], "where": WHERE[p]}
        if "ask" in kinds:
            out.append({"id": f"ask-{p}", "platform": p, "prompt": ASK.format(**fmt)})
        if "edit" in kinds:
            out.append({"id": f"edit-{p}", "platform": p, "prompt": EDIT.format(**fmt)})
    return out


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def build_base(base: Path, platforms: list[str], control: bool) -> None:
    base.mkdir(parents=True)
    git(base, "init", "-q")
    common = ["--name", "Field Notes", "--repo", str(base)]
    extra = {"android": ["--id", "com.acme.fieldnotes"], "ios": ["--id", "com.acme.fieldnotes"],
             "tool": ["--tool-name", "fn", "--go-module", "github.com/acme/fieldnotes/tools/fn"]}
    for p in platforms:
        subprocess.run(["python3", str(SCRIPTS / "init.py"), p, *common, *extra.get(p, [])], check=True,
                       capture_output=True)
    if control:
        for rel in git(base, "ls-files", "--others", "--exclude-standard").splitlines():
            if AGENT_DOCS.search(rel):
                (base / rel).unlink()
    git(base, "add", "-A")
    git(base, "-c", "user.email=bench@example.com", "-c", "user.name=bench", "commit", "-qm", "init", "--no-verify")


def classify(path: str, run_dir: Path, platform: str) -> str:
    p = path
    for root in (str(run_dir), str(run_dir.resolve())):
        if p == root or p.startswith(root + "/"):
            p = p[len(root):].lstrip("/")
    if p.startswith("/"):
        return "outside"
    p = re.sub(r"^(\./)+", "", p)
    if p in ("", "."):
        return "root-wide"
    target = PLATFORMS[platform]
    if p == target or p.startswith(target + "/"):
        return "target"
    if any(p == s or p.startswith(s + "/") for s in SHARED_OK.get(platform, ())):
        return "shared"
    for name, folder in PLATFORMS.items():
        if name != platform and (p == folder or p.startswith(folder + "/")):
            return f"other:{name}"
    return "root-file"


def mentions(text: str, platform: str) -> set[str]:
    hits = set()
    for name, folder in PLATFORMS.items():
        if re.search(rf"(^|[\s'\"=(]){re.escape(folder)}(/|\b)", text):
            hits.add("target" if name == platform else f"other:{name}")
    return hits


def bash_class(cmd: str, platform: str, state: dict, run_dir: Path) -> list[str]:
    hits = set()
    roots = (str(run_dir), str(run_dir.resolve()))
    for seg in re.split(r"&&|\|\||;|\n", cmd):
        seg = seg.strip()
        cd = re.match(r"^cd\s+(\S+)", seg)
        if cd:
            arg = cd.group(1).strip("'\"")
            if arg.startswith("/"):
                inside = next((arg[len(r):].lstrip("/") for r in roots if arg == r or arg.startswith(r + "/")), None)
                state["cwd"] = "/" if inside is None else inside
            else:
                state["cwd"] = os.path.normpath(os.path.join(state["cwd"], arg))
            if state["cwd"] == ".":
                state["cwd"] = ""
            continue
        here = state["cwd"]
        if here and here != "/" and not here.startswith(".."):
            seg_hits = {classify(here, run_dir, platform)}
        else:
            seg_hits = mentions(seg, platform)
            if SEARCH_CMD.search(seg) and not seg_hits:
                seg_hits.add("root-wide-search")
        hits |= seg_hits - {"root-file"}
    return sorted(hits)


def tool_class(name: str, inp: dict, platform: str, state: dict, run_dir: Path) -> tuple[list[str], str]:
    if name in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = inp.get("file_path", "")
        return [classify(path, run_dir, platform)], path
    if name in ("Grep", "Glob"):
        path = inp.get("path") or "."
        pattern = f"{inp.get('pattern', '')} {inp.get('glob', '')}".strip()
        cls = [classify(path, run_dir, platform)]
        if cls == ["root-wide"]:
            cls = sorted(mentions(pattern, platform)) or ["root-wide-search"]
        return cls, f"{path} :: {pattern}"
    if name == "Bash":
        cmd = inp.get("command", "")
        return bash_class(cmd, platform, state, run_dir) or ["neutral"], cmd
    return ["neutral"], name


def analyse(log: Path, run_dir: Path, platform: str) -> dict:
    accesses, result, model, timed_out = [], {}, "", False
    state = {"cwd": ""}
    for line in log.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        kind = ev.get("type")
        if kind == "bench_timeout":
            timed_out = True
        elif kind == "system" and ev.get("subtype") == "init":
            model = ev.get("model", "")
        elif kind == "result":
            result = ev
        elif kind == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    cls, what = tool_class(block["name"], block.get("input", {}), platform, state, run_dir)
                    accesses.append({"tool": block["name"], "class": cls,
                                     "what": str(what).replace(str(run_dir) + "/", "")[:300]})
    usage = result.get("usage", {})
    flat = [c for a in accesses for c in a["class"]]
    return {
        "model": model, "timed_out": timed_out, "is_error": result.get("is_error"), "turns": result.get("num_turns"),
        "cost_usd": result.get("total_cost_usd"),
        "context_tokens": sum(usage.get(k, 0) for k in
                              ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
        "output_tokens": usage.get("output_tokens", 0), "tool_calls": len(accesses),
        "target": flat.count("target"), "shared": flat.count("shared"),
        "other": sum(1 for c in flat if c.startswith("other:")),
        "repo_wide": flat.count("root-wide-search") + flat.count("root-wide"),
        "violations": [a for a in accesses if any(c.startswith(("other:", "root-wide")) for c in a["class"])],
        "result": (result.get("result") or "")[:800],
    }


def run_task(task: dict, base: Path, out_dir: Path, args) -> dict:
    run_dir = out_dir / task["id"]
    shutil.rmtree(run_dir, ignore_errors=True)
    git(out_dir, "clone", "-q", "--no-local", str(base), str(run_dir))
    log = out_dir / f"{task['id']}.jsonl"
    cmd = ["claude", "-p", task["prompt"], "--output-format", "stream-json", "--verbose", "--setting-sources",
           "project", "--strict-mcp-config", "--dangerously-skip-permissions", "--max-budget-usd", str(args.budget)]
    if args.model:
        cmd += ["--model", args.model]
    started = time.time()
    with log.open("w") as out:
        try:
            subprocess.run(cmd, cwd=run_dir, stdout=out, stderr=subprocess.STDOUT, timeout=args.timeout,
                           stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            out.write(json.dumps({"type": "bench_timeout"}) + "\n")
    report = analyse(log, run_dir, task["platform"])
    report.update({"id": task["id"], "platform": task["platform"], "wall_s": round(time.time() - started),
                   "changed": [line[3:] for line in git(run_dir, "status", "--porcelain").splitlines()]})
    (out_dir / f"{task['id']}.report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    return report


def print_summary(reports: list[dict]) -> None:
    print(f"{'task':14} {'turns':>5} {'calls':>5} {'target':>6} {'shared':>6} {'other':>5} {'repo':>4} "
          f"{'context':>9} {'out':>6} {'cost':>6}")
    for r in sorted(reports, key=lambda r: r["id"]):
        cost = f"{r['cost_usd']:.2f}" if r["cost_usd"] is not None else "-"
        print(f"{r['id']:14} {r['turns'] or 0:>5} {r['tool_calls']:>5} {r['target']:>6} {r['shared']:>6} "
              f"{r['other']:>5} {r['repo_wide']:>4} {r['context_tokens']:>9} {r['output_tokens']:>6} {cost:>6}")
        for v in r["violations"]:
            print(f"    {','.join(v['class'])}: {v['what'][:150]}".replace("\n", " | "))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kinds", default="ask", help="ask,edit (edit runs lint and tests and costs more)")
    ap.add_argument("--platforms", default=",".join(PLATFORMS))
    ap.add_argument("--work", type=Path, help="work folder (default: a new temp folder)")
    ap.add_argument("--control", action="store_true", help="drop AGENTS.md, CLAUDE.md, docs/ and rules first")
    ap.add_argument("--model")
    ap.add_argument("--budget", type=float, default=4.0, help="max USD per task")
    ap.add_argument("--timeout", type=int, default=2400)
    ap.add_argument("--jobs", type=int, default=5)
    args = ap.parse_args()
    work = args.work or Path(tempfile.mkdtemp(prefix="init-project-bench-"))
    platforms = args.platforms.split(",")
    base = work / ("control-base" if args.control else "base")
    if not base.exists():
        build_base(base, list(PLATFORMS), args.control)
    out_dir = work / ("runs-control" if args.control else "runs")
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = tasks(args.kinds.split(","), platforms)
    print(f"work: {work}  tasks: {len(todo)}", flush=True)
    with cf.ThreadPoolExecutor(args.jobs) as pool:
        reports = list(pool.map(lambda t: run_task(t, base, out_dir, args), todo))
    print_summary(reports)


if __name__ == "__main__":
    main()
