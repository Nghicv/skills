from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from merge import merge_hooks_data
from render import InitError, Planned

MUST_BE_FREE = ("lefthook.yml", ".github/workflows/ci.yml", "tools/agent-hooks")
JS_ROOT = ("package.json", "pnpm-workspace.yaml", "pnpm-lock.yaml", "package-lock.json", "yarn.lock", "bun.lockb",
           "biome.json", "packages/shared")
MANIFESTS = ("package.json", "settings.gradle.kts", "settings.gradle", "build.gradle.kts", "build.gradle",
             "Package.swift", "project.yml", "go.mod", "pyproject.toml", "Cargo.toml", "pubspec.yaml", "Gemfile")
PRUNE = {"node_modules", "build", "dist", "vendor", "Pods", "DerivedData", "out", "target", "__pycache__"}
SCRIPTS = ("lint", "typecheck", "test", "build")
LOCKFILES = (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"))
JSON_HOOK_FILES = (".claude/settings.json", ".codex/hooks.json")
UNMANAGED_NOTE = (
    "That code keeps its own layout and conventions. The rules in this file (feature folders, size limits, no\n"
    "comments) and the lint hooks apply to the platform folders in the repo map only. Do not restructure it or move it\n"
    "into a platform folder unless the owner asks; the `migrate-to-init-project` skill does that step by step."
)


def check_adoptable(repo: Path, kind: str) -> None:
    for rel in MUST_BE_FREE:
        if (repo / rel).exists():
            raise InitError(
                f"{rel} exists; adopting needs it free. Rename a CI workflow (for example to web.yml) or merge "
                f"lefthook by hand, then run again"
            )
    for rel in ("AGENTS.md", "CLAUDE.md"):
        if (repo / rel).is_symlink():
            raise InitError(f"{rel} is a symlink; make it a regular file before adopting")
    if kind in ("web", "be"):
        taken = [rel for rel in JS_ROOT if (repo / rel).exists()]
        if taken:
            raise InitError(
                f"{kind} needs the repo root for its JavaScript workspace, but {', '.join(taken)} already exists there"
            )


def find_units(repo: Path) -> list[tuple[str, str]]:
    units: list[tuple[str, str]] = []

    def visit(folder: Path, depth: int) -> None:
        names = {p.name for p in folder.iterdir()}
        manifest = next((m for m in MANIFESTS if m in names), None)
        if manifest is None and any(n.endswith(".xcodeproj") for n in names):
            manifest = next(n for n in sorted(names) if n.endswith(".xcodeproj"))
        if manifest:
            rel = folder.relative_to(repo).as_posix()
            units.append(("./" if rel == "." else f"{rel}/", manifest))
            return
        if depth >= 2:
            return
        for child in sorted(folder.iterdir()):
            if child.is_dir() and not child.is_symlink() and not child.name.startswith(".") and child.name not in PRUNE:
                visit(child, depth + 1)

    visit(repo, 0)
    return units


def _package_manager(folder: Path, repo: Path) -> str:
    for base in (folder, repo):
        for lockfile, manager in LOCKFILES:
            if (base / lockfile).exists():
                return manager
    return "npm"


def unit_line(repo: Path, rel: str, manifest: str) -> str:
    line = f"- `{rel}` (`{manifest}`)"
    if manifest != "package.json":
        return line
    folder = repo / rel
    try:
        scripts = json.loads((folder / manifest).read_text(encoding="utf-8")).get("scripts", {})
    except (OSError, ValueError):
        return line
    manager = _package_manager(folder, repo)
    commands = [f"`{manager} run {name}`" for name in SCRIPTS if name in scripts]
    return f"{line}: {', '.join(commands)}" if commands else line


def existing_section(repo: Path) -> str:
    units = find_units(repo)
    lines = [unit_line(repo, rel, manifest) for rel, manifest in units] or ["- everything outside the platform folders"]
    body = "\n".join(lines)
    return (
        "## Code init-project does not manage\n\n"
        f"<!-- >>> init-project:existing -->\n{body}\n<!-- <<< init-project:existing -->\n\n{UNMANAGED_NOTE}\n\n"
    )


def adopted_agents(template: str, existing: str | None, section: str) -> str:
    body = template.replace("\n## Rules\n", f"\n{section}## Rules\n", 1)
    if existing is None:
        return body
    without_title = body.split("\n", 1)[1].lstrip("\n")
    return f"{existing.rstrip()}\n\n# Monorepo rules (init-project)\n\n{without_title}"


def adopted_claude(template: str, existing: str) -> str | None:
    if "@AGENTS.md" in existing:
        return None
    return f"{existing.rstrip()}\n\n<!-- >>> init-project:claude -->\n{template.rstrip()}\n<!-- <<< init-project:claude -->\n"


def adopted_json(template: str, existing: str) -> str:
    data = json.loads(existing)
    merge_hooks_data(data, json.loads(template))
    return json.dumps(data, indent=2) + "\n"


def without_commit_msg(lefthook: str) -> str:
    return re.sub(r"\ncommit-msg:\n(?:[ \t]+.*\n|\n(?=[ \t]))*", "\n", lefthook)


def adopt_root(repo: Path, planned: list[Planned], commit_msg: bool) -> tuple[list[Planned], list[Planned]]:
    """Return (new files, existing files rewritten with their old content kept)."""
    section = existing_section(repo)
    new, merged = [], []
    for item in planned:
        rel = item.target.relative_to(repo).as_posix()
        exists = item.target.exists() or item.target.is_symlink()
        if rel == "lefthook.yml" and not commit_msg and item.text is not None:
            item.text = without_commit_msg(item.text)
        if rel == "AGENTS.md":
            item.text = adopted_agents(item.text, item.target.read_text(encoding="utf-8") if exists else None, section)
        elif not exists:
            pass
        elif rel == "CLAUDE.md":
            text = adopted_claude(item.text, item.target.read_text(encoding="utf-8"))
            if text is None:
                continue
            item.text = text
        elif rel == ".gitignore":
            old = item.target.read_text(encoding="utf-8").rstrip("\n")
            item.text = f"{old}\n\n# >>> init-project:root\n{item.text}# <<< init-project:root\n"
        elif rel in JSON_HOOK_FILES:
            item.text = adopted_json(item.text, item.target.read_text(encoding="utf-8"))
        else:
            continue
        (merged if exists else new).append(item)
    return new, merged


def write_merged(items: list[Planned]) -> list[Path]:
    for item in items:
        mode = item.target.stat().st_mode
        item.target.write_text(item.text, encoding="utf-8")
        os.chmod(item.target, mode)
    return [item.target for item in items]


def newly_ignored(repo: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--ignored", "--exclude-standard"],
        capture_output=True,
        text=True,
    )
    return [f for f in result.stdout.split("\0") if f]
