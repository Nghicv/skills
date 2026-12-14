from __future__ import annotations

import json
from pathlib import Path

from render import InitError


def markers(key: str, markdown: bool) -> tuple[str, str]:
    if markdown:
        return f"<!-- >>> init-project:{key} -->", f"<!-- <<< init-project:{key} -->"
    return f"# >>> init-project:{key}", f"# <<< init-project:{key}"


def _is_anchor(line: str, anchor: str) -> bool:
    return anchor in line and ">>>" not in line and "<<<" not in line


def _find_anchor(lines: list[str], anchor: str, name: str) -> int:
    hits = [i for i, line in enumerate(lines) if _is_anchor(line, anchor)]
    if len(hits) != 1:
        raise InitError(f"{name}: expected one anchor {anchor!r}, found {len(hits)}")
    return hits[0]


def _block(key: str, body: str, indent: str, markdown: bool) -> list[str]:
    start, end = markers(key, markdown)
    inner = [f"{indent}{line}" if line else "" for line in body.rstrip("\n").split("\n")]
    return [indent + start, *inner, indent + end]


def upsert_text(text: str, key: str, body: str, anchor: str, markdown: bool, name: str = "file") -> str:
    lines = text.split("\n")
    at = _find_anchor(lines, anchor, name)
    anchor_line = lines[at]
    indent = anchor_line[: len(anchor_line) - len(anchor_line.lstrip())]
    block = _block(key, body, indent, markdown)
    start, end = markers(key, markdown)
    stripped = [line.strip() for line in lines]
    if start in stripped:
        first = stripped.index(start)
        last = stripped.index(end, first)
        return "\n".join(lines[:first] + block + lines[last + 1 :])
    return "\n".join(lines[: at + 1] + block + lines[at + 1 :])


def upsert_block(path: Path, key: str, body: str, anchor: str) -> bool:
    old = path.read_text(encoding="utf-8")
    new = upsert_text(old, key, body, anchor, path.suffix == ".md", str(path))
    if new == old:
        return False
    path.write_text(new, encoding="utf-8")
    return True


def merge_hooks_data(data: dict, fragment: dict) -> bool:
    changed = False
    hooks = data.setdefault("hooks", {})
    for event, entries in fragment.get("hooks", {}).items():
        current = hooks.setdefault(event, [])
        for entry in entries:
            if entry not in current:
                current.append(entry)
                changed = True
    return changed


def merge_json_hooks(path: Path, fragment: dict) -> bool:
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not merge_hooks_data(data, fragment):
        return False
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True
