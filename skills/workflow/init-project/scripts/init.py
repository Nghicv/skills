from __future__ import annotations

import argparse
import sys
from pathlib import Path

from adopt import adopt_root, check_adoptable, newly_ignored, write_merged
from merge import merge_json_hooks, upsert_block
from scaffold import apply_platform, check_targets_free, merged_root_texts, plan_platform, write_texts
from render import InitError, make_tokens, plan_tree, render_tree, validate_names, write_planned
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
    parser.add_argument("--adopt", action="store_true", help="add the platform next to code init-project did not create")
    parser.add_argument("--commit-msg", action="store_true", help="with --adopt: also enforce Conventional Commits")
    parser.add_argument("--templates", default=str(DEFAULT_TEMPLATES), help=argparse.SUPPRESS)
    return parser.parse_args(argv)


GITIGNORE = ".gitignore"


def plan_root(repo: Path, templates: Path, tokens: dict[str, str]):
    planned = plan_tree(templates / "root", repo, tokens)
    gitignore = repo / GITIGNORE
    for item in planned:
        if item.target == gitignore and gitignore.is_file() and item.text is not None:
            existing = gitignore.read_text(encoding="utf-8").rstrip("\n")
            item.text = f"{existing}\n\n# >>> init-project:root\n{item.text}# <<< init-project:root\n"
    check_targets_free(repo, [p for p in planned if p.target != gitignore])
    return planned


def initialise(args: argparse.Namespace) -> list[Path]:
    state = detect_repo(Path(args.repo))
    if state.kind == "not_git" or state.root is None:
        raise InitError(state.reason)
    if state.kind == "foreign" and not args.adopt:
        raise InitError(
            f"this repo was not created by init-project ({state.reason}); refusing to change it. To add the platform "
            f"next to the existing code without touching it, run again with --adopt (see references/adopt.md)"
        )
    repo = state.root
    templates = Path(args.templates)
    tokens = make_tokens(args.name, args.id, args.tool_name, args.go_module)
    tool_name = tokens["__TOOL_NAME__"] if args.type == "tool" else None
    app_id = tokens["__APP_ID__"] if args.id or args.type in ("android", "ios") else None
    validate_names(args.name, tool_name, app_id)
    merged_root = []
    if state.kind == "foreign":
        check_adoptable(repo, args.type)
        root_plan, merged_root = adopt_root(repo, plan_tree(templates / "root", repo, tokens), args.commit_msg)
        check_targets_free(repo, root_plan)
    else:
        root_plan = plan_root(repo, templates, tokens) if state.kind == "empty" else []
    files, blocks = plan_platform(repo, templates, args.type, tokens)
    overlay = {p.target: p.text for p in root_plan + merged_root if p.text is not None}
    texts = merged_root_texts(repo, args.type, tokens, blocks, overlay)
    merged_root = [p for p in merged_root if p.target not in texts]
    changed = write_planned(root_plan) + write_merged(merged_root) + write_planned(files) + write_texts(texts)
    if state.kind == "foreign":
        hidden = newly_ignored(repo)
        if hidden:
            print("warning: these tracked files now match .gitignore (they stay tracked; new files there are ignored):",
                  *hidden[:20], sep="\n  ", file=sys.stderr)
    return changed


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        changed = initialise(args)
    except InitError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for path in sorted(set(changed)):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
