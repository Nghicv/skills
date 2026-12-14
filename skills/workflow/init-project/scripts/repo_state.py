from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

PLATFORM_DIRS = {"android": "android", "ios": "ios", "web": "web", "be": "api"}
ROOT_MARKER = "init-project:root"
MARKED_ROOT_FILES = ("AGENTS.md", "CLAUDE.md", ".github/workflows/ci.yml", "lefthook.yml")
HOUSEKEEPING = re.compile(
    r"^(README|LICENSE|LICENCE|COPYING|CHANGELOG|CONTRIBUTING|CODE_OF_CONDUCT|SECURITY)([.-][^/]*)?$"
    r"|^\.(gitignore|gitattributes|editorconfig)$|(^|/)\.DS_Store$|^docs/"
    r"|^\.github/(?!workflows/)"
)


@dataclass
class RepoState:
    kind: str
    platforms: list[str] = field(default_factory=list)
    reason: str = ""
    root: Path | None = None


def git_root(path: Path) -> Path | None:
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip()).resolve()


def existing_platforms(root: Path) -> list[str]:
    found = [kind for kind, folder in PLATFORM_DIRS.items() if (root / folder).exists()]
    tools = root / "tools"
    if tools.is_dir():
        found += [f"tool:{d.name}" for d in sorted(tools.iterdir()) if (d / "go.mod").is_file()]
    return found


def _owns(root: Path) -> bool:
    agents = root / "AGENTS.md"
    return agents.is_file() and ROOT_MARKER in agents.read_text(errors="replace")


def _foreign_reason(root: Path) -> str:
    for rel in MARKED_ROOT_FILES:
        if (root / rel).exists():
            return f"{rel} exists and was not created by init-project"
    for folder in PLATFORM_DIRS.values():
        if (root / folder).exists():
            return f"{folder}/ exists and was not created by init-project"
    tools = root / "tools"
    if tools.is_dir() and any(tools.iterdir()):
        return "tools/ exists and was not created by init-project"
    code = next((rel for rel in repo_files(root) if not HOUSEKEEPING.search(rel)), None)
    if code:
        return f"{code} exists: the repo already has code that init-project did not create"
    return ""


def repo_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    )
    return sorted(f for f in result.stdout.split("\0") if f)


def detect_repo(path: Path) -> RepoState:
    root = git_root(path)
    if root is None:
        return RepoState("not_git", reason=f"{path} is not inside a git repository")
    if _owns(root):
        return RepoState("owned", existing_platforms(root), root=root)
    reason = _foreign_reason(root)
    if reason:
        return RepoState("foreign", existing_platforms(root), reason, root)
    return RepoState("empty", root=root)
