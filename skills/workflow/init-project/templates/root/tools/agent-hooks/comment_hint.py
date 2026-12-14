from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

C_FAMILY = {".kt", ".kts", ".swift", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".java"}
HASH_FAMILY = {".py", ".sh", ".bash", ".yml", ".yaml", ".toml"}
SKIP_DIRS = {".git", "node_modules", ".build", "build", "DerivedData", ".gradle", ".next", "dist", "coverage"}
DIRECTIVE = re.compile(
    r"^(swiftlint:|swift-format-ignore|swift-tools-version:|go:|nolint|biome-ignore|eslint-disable|eslint-enable|@ts-expect-error|"
    r"MARK:|init-project:|>>> init-project:|<<< init-project:|noqa|type: ?ignore|shellcheck |prettier-ignore|"
    r"@formatter:|language=)"
)
LICENSE = re.compile(r"(?i)copyright|license|spdx")
LINK = re.compile(r"https?://")
HASH_STRING_PREFIX = set(" \t=([:,{")
STRING_PREFIX_LETTERS = set("fFrRbBuU")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


@dataclass
class Comment:
    line: int
    text: str
    end_line: int = 0

    def __post_init__(self) -> None:
        if not self.end_line:
            self.end_line = self.line


class Lexer:
    def __init__(self, source: str, hash_family: bool) -> None:
        self.src = source
        self.hash = hash_family
        self.i = 0
        self.line = 1
        self.comments: list[Comment] = []
        self.first_code_line = 0

    def run(self) -> list[Comment]:
        while self.i < len(self.src):
            self.step()
        return self.comments

    def step(self) -> None:
        ch = self.src[self.i]
        if ch == "\n":
            self.line += 1
            self.i += 1
            return
        if ch in " \t\r":
            self.i += 1
            return
        if self.comment_start():
            return
        if not self.first_code_line:
            self.first_code_line = self.line
        if not self.string_start(ch):
            self.i += 1

    def comment_start(self) -> bool:
        if self.hash:
            if self.src[self.i] == "#" and self.at_word_start():
                self.take_line_comment()
                return True
            return False
        if self.src.startswith("//", self.i):
            self.take_line_comment()
            return True
        if self.src.startswith("/*", self.i):
            self.take_block_comment()
            return True
        return False

    def at_word_start(self) -> bool:
        return self.i == 0 or self.src[self.i - 1] in " \t\n;"

    def take_line_comment(self) -> None:
        end = self.src.find("\n", self.i)
        end = len(self.src) if end < 0 else end
        self.comments.append(Comment(self.line, self.src[self.i : end].rstrip()))
        self.i = end

    def take_block_comment(self) -> None:
        end = self.src.find("*/", self.i + 2)
        end = len(self.src) if end < 0 else end + 2
        text = self.src[self.i : end]
        self.comments.append(Comment(self.line, text, self.line + text.count("\n")))
        self.line += text.count("\n")
        self.i = end

    def string_start(self, ch: str) -> bool:
        for triple in ('"""', "'''"):
            if self.src.startswith(triple, self.i) and (triple == '"""' or self.hash):
                self.skip_until(triple, self.i + 3, escapes=not self.hash)
                return True
        if ch == "`" and not self.hash:
            self.skip_until("`", self.i + 1, escapes=True)
            return True
        if ch in "\"'":
            if self.hash and not self.hash_string_allowed():
                return False
            self.skip_quoted(ch)
            return True
        return False

    def hash_string_allowed(self) -> bool:
        j = self.i
        while j > 0 and self.src[j - 1] in STRING_PREFIX_LETTERS and self.i - j < 2:
            j -= 1
        return j == 0 or self.src[j - 1] in HASH_STRING_PREFIX | {"\n", "$"}

    def skip_until(self, closer: str, start: int, escapes: bool) -> None:
        j = start
        while j < len(self.src) and not self.src.startswith(closer, j):
            j += 2 if escapes and self.src[j] == "\\" else 1
        end = min(len(self.src), j + len(closer))
        self.line += self.src.count("\n", self.i, end)
        self.i = end

    def skip_quoted(self, quote: str) -> None:
        j = self.i + 1
        while j < len(self.src) and self.src[j] not in (quote, "\n"):
            j += 2 if self.src[j] == "\\" and not (self.hash and quote == "'") else 1
        self.i = j + 1 if j < len(self.src) and self.src[j] == quote else j


def comment_body(text: str) -> str:
    return text.lstrip("/*# \t").strip()


def is_kept(comment: Comment) -> bool:
    if comment.line == 1 and comment.text.startswith("#!"):
        return True
    body = comment_body(comment.text)
    return bool(DIRECTIVE.match(body) or LINK.search(body))


def language(path: str) -> str | None:
    suffix = Path(path).suffix
    if suffix in C_FAMILY:
        return "c"
    if suffix in HASH_FAMILY:
        return "hash"
    return None


def find_comments(path: str, text: str) -> list[Comment]:
    family = language(path)
    if family is None:
        return []
    lexer = Lexer(text, family == "hash")
    found = lexer.run()
    header_end = lexer.first_code_line or 10**9
    header_is_license = any(c.end_line < header_end and LICENSE.search(c.text) for c in found)
    return [
        c
        for c in found
        if not (header_is_license and c.end_line < header_end) and not is_kept(c)
    ]


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def added_lines(path: str, repo: Path) -> set[int] | None:
    if _git(repo, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return None
    if _git(repo, "ls-files", "--error-unmatch", "--", path).returncode != 0:
        return None
    lines: set[int] = set()
    for row in _git(repo, "diff", "-U0", "HEAD", "--", path).stdout.splitlines():
        match = HUNK.match(row)
        if match:
            start, count = int(match.group(1)), int(match.group(2) or "1")
            lines.update(range(start, start + count))
    return lines


def added_comments(path: str, repo: Path) -> list[Comment]:
    full = repo / path
    if not full.is_file():
        return []
    comments = find_comments(path, full.read_text(encoding="utf-8", errors="replace"))
    lines = added_lines(path, repo)
    if lines is None:
        return comments
    return [c for c in comments if any(n in lines for n in range(c.line, c.end_line + 1))]


def iter_source_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if language(name):
                yield Path(dirpath) / name


def ignored_by_git(root: Path, paths: list[Path]) -> set[Path]:
    if not paths:
        return set()
    result = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "--stdin"],
        input="\n".join(str(p) for p in paths),
        capture_output=True,
        text=True,
    )
    return {Path(line) for line in result.stdout.splitlines()}


def scan_all(root: Path) -> int:
    found = 0
    paths = list(iter_source_files(root))
    ignored = ignored_by_git(root, paths)
    for path in (p for p in paths if p not in ignored):
        for comment in find_comments(str(path), path.read_text(encoding="utf-8", errors="replace")):
            print(f"{path}:{comment.line}: {comment.text.splitlines()[0]}")
            found += 1
    return 1 if found else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="comment_hint.py")
    parser.add_argument("--all", metavar="DIR", required=True)
    args = parser.parse_args(argv)
    return scan_all(Path(args.all))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
