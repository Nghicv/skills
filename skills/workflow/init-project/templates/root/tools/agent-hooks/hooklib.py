from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from comment_hint import Comment, added_comments

CONF = "tools/agent-hooks/platforms.conf"
PATCH_FILE = re.compile(r"^\*\*\* (?:Add File|Update File|Move to): (.+)$", re.MULTILINE)
MAX_LINT_LINES = 40
MAX_HINT_LINES = 10
POST_EDIT_TIMEOUT = 15
STOP_BUDGET = 50
HINT_HEAD = 'New comments in {file}: keep only keep-list comments (see AGENTS.md "Comments"); otherwise delete and make the code say it.'


@dataclass
class Platform:
    pattern: re.Pattern
    command: str
    binary: str


@dataclass
class Outcome:
    failures: list[str]
    notes: list[str]
    hints: list[str]


def glob_regex(glob: str) -> re.Pattern:
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def load_platforms(repo: Path) -> list[Platform]:
    conf = repo / CONF
    if not conf.is_file():
        return []
    platforms = []
    for row in conf.read_text(encoding="utf-8").splitlines():
        parts = row.split("\t")
        if row.lstrip().startswith("#") or len(parts) != 3:
            continue
        platforms.append(Platform(glob_regex(parts[0].strip()), parts[1].strip(), parts[2].strip()))
    return platforms


def _patch_text(tool_input: dict) -> str:
    command = tool_input.get("command") or tool_input.get("patch") or ""
    return "\n".join(command) if isinstance(command, list) else str(command)


def edited_files(payload: dict, repo: Path) -> list[Path]:
    tool_input = payload.get("tool_input") or {}
    base = Path(payload.get("cwd") or repo)
    if tool_input.get("file_path"):
        names = [tool_input["file_path"]]
    else:
        names = PATCH_FILE.findall(_patch_text(tool_input))
    files = []
    for name in names:
        path = (base / name.strip()).resolve()
        if path.is_file() and repo in path.parents and path not in files:
            files.append(path)
    return files


def platform_for(rel: str, platforms: list[Platform]) -> Platform | None:
    return next((p for p in platforms if p.pattern.match(rel)), None)


def binary_available(binary: str, repo: Path) -> bool:
    return shutil.which(binary) is not None or (repo / binary).is_file()


def lint_file(path: Path, platform: Platform, repo: Path, timeout: float) -> tuple[str | None, str | None]:
    if not binary_available(platform.binary, repo):
        return None, f"note: {platform.binary} not installed, skipped"
    command = platform.command.replace("{file}", shlex.quote(str(path)))
    rel = path.relative_to(repo).as_posix()
    process = subprocess.Popen(
        command, shell=True, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True
    )
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        return None, f"note: lint of {rel} timed out after {timeout:.0f}s, skipped"
    if process.returncode == 0:
        return None, None
    lines = output.strip().splitlines() or [f"{rel}: lint exited {process.returncode}"]
    return "\n".join(lines[:MAX_LINT_LINES]), None


def comment_hint(rel: str, comments: list[Comment]) -> str:
    rows = [f"  L{c.line}: {c.text.splitlines()[0]}" for c in comments[:MAX_HINT_LINES]]
    return "\n".join([HINT_HEAD.format(file=rel), *rows])


def check_files(files: list[Path], repo: Path, deadline: float) -> Outcome:
    outcome = Outcome([], [], [])
    platforms = load_platforms(repo)
    for path in files:
        rel = path.relative_to(repo).as_posix()
        platform = platform_for(rel, platforms)
        if platform is None:
            continue
        remaining = deadline - time.monotonic()
        if remaining <= 1:
            outcome.notes.append(f"note: time budget used up, {rel} not linted")
            continue
        failure, note = lint_file(path, platform, repo, min(remaining, POST_EDIT_TIMEOUT))
        outcome.failures += [failure] if failure else []
        outcome.notes += [note] if note else []
        comments = added_comments(rel, repo)
        if comments:
            outcome.hints.append(comment_hint(rel, comments))
    return outcome


def run_post_edit(payload: dict, repo: Path) -> tuple[int, str, str]:
    outcome = check_files(edited_files(payload, repo), repo, time.monotonic() + POST_EDIT_TIMEOUT)
    notes = "\n".join(outcome.notes)
    if outcome.failures:
        return 2, "", "\n\n".join(outcome.failures + outcome.hints + outcome.notes)
    if outcome.hints:
        context = "\n\n".join(outcome.hints + outcome.notes)
        output = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}
        return 0, json.dumps(output), ""
    return 0, "", notes


def changed_files(repo: Path) -> list[Path]:
    def git(*args: str) -> list[str]:
        result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
        return result.stdout.splitlines() if result.returncode == 0 else []

    names = git("diff", "--name-only", "HEAD") + git("ls-files", "--others", "--exclude-standard")
    if not git("rev-parse", "--verify", "-q", "HEAD"):
        names += git("ls-files", "--cached")
    files = []
    for name in dict.fromkeys(names):
        path = repo / name
        if path.is_file():
            files.append(path.resolve())
    return files


def run_stop(payload: dict, repo: Path) -> tuple[int, str, str]:
    if payload.get("stop_hook_active"):
        return 0, "", ""
    outcome = check_files(changed_files(repo), repo, time.monotonic() + STOP_BUDGET)
    if outcome.failures:
        return 2, "", "\n\n".join(["Lint fails on files changed in this session:", *outcome.failures])
    if outcome.hints:
        message = "Changed files add comments. Run /no-comments on the diff before opening a PR."
        return 0, json.dumps({"systemMessage": message}), "\n".join(outcome.notes)
    return 0, "", "\n".join(outcome.notes)


def main(argv: list[str]) -> int:
    repo = Path(__file__).resolve().parents[2]
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        payload = {}
    handler = run_post_edit if argv[:1] == ["post-edit"] else run_stop
    code, out, err = handler(payload, repo)
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
