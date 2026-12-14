from __future__ import annotations

import argparse
import sys
from pathlib import Path

from merge import merge_json_hooks, upsert_block
from scaffold import apply_platform, check_targets_free, plan_platform, write_platform
from render import InitError, make_tokens, plan_tree, render_tree, write_planned
from repo_state import PLATFORM_DIRS, RepoState, detect_repo

__all__ = [
    "PLATFORM_DIRS",
    "InitError",
    "RepoState",
    "apply_platform",
    "detect_repo",
    "main",
    "make_tokens",
    "merge_json_hooks",
    "render_tree",
    "upsert_block",
]

TYPES = ("android", "ios", "web", "be", "tool")
DEFAULT_TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="init.py")
    parser.add_argument("type", choices=TYPES)
    parser.add_argument("--name", required=True)
    parser.add_argument("--id")
    parser.add_argument("--tool-name")
    parser.add_argument("--go-module")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--templates", default=str(DEFAULT_TEMPLATES), help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def initialise(args: argparse.Namespace) -> list[Path]:
    state = detect_repo(Path(args.repo))
    if state.kind == "not_git":
        raise InitError(state.reason)
    if state.kind == "foreign":
        raise InitError(f"this repo was not created by init-project ({state.reason}); refusing to change it")
    repo = Path(args.repo).resolve()
    templates = Path(args.templates)
    tokens = make_tokens(args.name, args.id, args.tool_name, args.go_module)
    root_plan = []
    if state.kind == "empty":
        root_plan = plan_tree(templates / "root", repo, tokens)
        check_targets_free(repo, root_plan)
    files, blocks = plan_platform(repo, templates, args.type, tokens)
    created = write_planned(root_plan)
    return created + write_platform(repo, args.type, tokens, files, blocks)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        changed = initialise(args)
    except InitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    repo = Path(args.repo).resolve()
    for path in sorted(set(changed)):
        print(path.relative_to(repo))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
