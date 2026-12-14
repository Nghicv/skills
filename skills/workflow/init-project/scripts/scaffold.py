from __future__ import annotations

from pathlib import Path

from merge import upsert_text
from render import InitError, plan_tree, substitute, write_planned
from repo_state import PLATFORM_DIRS

ANCHOR_FILES = {
    "filters": ".github/workflows/ci.yml",
    "jobs": ".github/workflows/ci.yml",
    "needs": ".github/workflows/ci.yml",
    "lefthook-pre-commit": "lefthook.yml",
    "lefthook-pre-push": "lefthook.yml",
    "agents-platforms": "AGENTS.md",
    "hook-platforms": "tools/agent-hooks/platforms.conf",
}


IF_MISSING = "_if_missing"


def platform_dir(kind: str, tokens: dict[str, str]) -> str:
    if kind == "tool":
        return f"tools/{tokens['__TOOL_NAME__']}"
    return PLATFORM_DIRS[kind]


def platform_key(kind: str, tokens: dict[str, str]) -> str:
    return f"tool:{tokens['__TOOL_NAME__']}" if kind == "tool" else kind


def _anchor_target(repo: Path, anchor: str) -> Path:
    return repo / ANCHOR_FILES[anchor]


def _root_blocks(root_src: Path) -> list[Path]:
    if not root_src.is_dir():
        return []
    return [p for p in sorted(root_src.iterdir()) if p.is_file() and p.stem in ANCHOR_FILES]


def check_targets_free(repo: Path, planned) -> None:
    for item in planned:
        if item.target.exists() or item.target.is_symlink():
            raise InitError(f"{item.target.relative_to(repo)} already exists")


def plan_platform(repo: Path, templates: Path, kind: str, tokens: dict[str, str]):
    src = templates / kind
    if not src.is_dir():
        raise InitError(f"no template for {kind!r} yet")
    rel_dir = platform_dir(kind, tokens)
    if (repo / rel_dir).exists():
        raise InitError(f"{rel_dir} already exists")
    files = plan_tree(src, repo / rel_dir, tokens, skip=("_root",))
    root_src = src / "_root"
    blocks = _root_blocks(root_src)
    extra = []
    if root_src.is_dir():
        extra = [p for p in plan_tree(root_src, repo, tokens, skip=(IF_MISSING,)) if p.source not in blocks]
    check_targets_free(repo, extra)
    optional = []
    if (root_src / IF_MISSING).is_dir():
        planned = plan_tree(root_src / IF_MISSING, repo, tokens)
        optional = [p for p in planned if not (p.target.exists() or p.target.is_symlink())]
    return files + extra + optional, blocks


def merged_root_texts(
    repo: Path, kind: str, tokens: dict[str, str], blocks: list[Path], overlay: dict[Path, str]
) -> dict[Path, str]:
    key = platform_key(kind, tokens)
    pending: dict[Path, str] = {}
    for block in blocks:
        target = _anchor_target(repo, block.stem)
        text = pending.get(target, overlay.get(target))
        if text is None:
            if not target.is_file():
                raise InitError(f"{target.relative_to(repo)} is missing; cannot add the {block.stem} block")
            text = target.read_text(encoding="utf-8")
        body = substitute(block.read_text(encoding="utf-8"), tokens)
        pending[target] = upsert_text(text, key, body, f"init-project:{block.stem}", target.suffix == ".md", str(target))
    return pending


def write_texts(texts: dict[Path, str]) -> list[Path]:
    for target, text in texts.items():
        target.write_text(text, encoding="utf-8")
    return list(texts)


def apply_platform(repo: Path, kind: str, tokens: dict[str, str], templates: Path) -> list[Path]:
    planned, blocks = plan_platform(repo, templates, kind, tokens)
    texts = merged_root_texts(repo, kind, tokens, blocks, {})
    return write_planned(planned) + write_texts(texts)
