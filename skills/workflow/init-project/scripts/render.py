from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

TOKEN = re.compile(r"__[A-Z][A-Z0-9_]*__")
IGNORED = {".DS_Store", "__pycache__"}
TEMPLATE_SUFFIX = ".tmpl"


class InitError(Exception):
    pass


@dataclass
class Planned:
    source: Path
    target: Path
    text: str | None


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


TOOL_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
UNSAFE_NAME = re.compile(r'["\\`\n]')


RESERVED_TOOL_NAMES = {"android", "ios", "web", "api", "be", "agent-hooks"}
APP_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def validate_names(app_name: str, tool_name: str | None, app_id: str | None = None) -> None:
    if not app_name.strip() or UNSAFE_NAME.search(app_name):
        raise InitError(f"invalid name {app_name!r}: use letters, digits, spaces and simple punctuation")
    if tool_name in RESERVED_TOOL_NAMES:
        raise InitError(f"invalid tool name {tool_name!r}: it would share the release tag prefix of a platform")
    if tool_name is not None and not TOOL_NAME.match(tool_name):
        raise InitError(f"invalid tool name {tool_name!r}: use lowercase letters, digits and dashes, starting with a letter")
    if app_id is not None and not APP_ID.match(app_id):
        raise InitError(f"invalid id {app_id!r}: use reverse-DNS segments of letters, digits and underscores")


def make_tokens(
    app_name: str,
    app_id: str | None,
    tool_name: str | None,
    go_module: str | None,
) -> dict[str, str]:
    slug = slugify(app_name)
    resolved_id = app_id or "com.example." + slug.replace("-", "")
    tool = tool_name or slug
    return {
        "__APP_NAME__": app_name,
        "__APP_SLUG__": slug,
        "__APP_ID__": resolved_id,
        "__APP_ID_PATH__": resolved_id.replace(".", "/"),
        "__TOOL_NAME__": tool,
        "__GO_MODULE__": go_module or f"example.com/{tool}",
    }


def substitute(text: str, tokens: dict[str, str]) -> str:
    return TOKEN.sub(lambda m: tokens.get(m.group(0), m.group(0)), text)


def _walk(src: Path, skip: tuple[str, ...]):
    for dirpath, dirnames, filenames in os.walk(src):
        here = Path(dirpath)
        kept = []
        for name in sorted(dirnames):
            rel = (here / name).relative_to(src).as_posix()
            if name in IGNORED or rel in skip:
                continue
            if (here / name).is_symlink():
                yield here / name
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in sorted(filenames):
            if name not in IGNORED:
                yield here / name


def _read_text(path: Path) -> str | None:
    if path.is_symlink():
        return None
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return None


def plan_tree(src: Path, dst: Path, tokens: dict[str, str], skip: tuple[str, ...] = ()) -> list[Planned]:
    planned = []
    for source in _walk(src, skip):
        rel = substitute(source.relative_to(src).as_posix(), tokens)
        if rel.endswith(TEMPLATE_SUFFIX):
            rel = rel[: -len(TEMPLATE_SUFFIX)]
        text = _read_text(source)
        if text is not None:
            text = substitute(text, tokens)
            leftover = TOKEN.search(text) or TOKEN.search(rel)
            if leftover:
                raise InitError(f"unknown token {leftover.group(0)} in template file {source}")
        planned.append(Planned(source, dst / rel, text))
    return planned


def write_planned(planned: list[Planned]) -> list[Path]:
    for item in planned:
        item.target.parent.mkdir(parents=True, exist_ok=True)
        if item.source.is_symlink():
            os.symlink(os.readlink(item.source), item.target)
        elif item.text is None:
            shutil.copyfile(item.source, item.target)
            shutil.copymode(item.source, item.target)
        else:
            item.target.write_text(item.text, encoding="utf-8")
            shutil.copymode(item.source, item.target)
    return [item.target for item in planned]


def render_tree(src: Path, dst: Path, tokens: dict[str, str], skip: tuple[str, ...] = ()) -> list[Path]:
    if dst.exists() and any(dst.iterdir()):
        raise InitError(f"{dst} already exists")
    return write_planned(plan_tree(src, dst, tokens, skip))
