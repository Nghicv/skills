from __future__ import annotations

import sys
from pathlib import Path


def fenced_block(markdown: str, info: str) -> str | None:
    lines = markdown.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == f"```{info}":
            body = []
            for row in lines[i + 1 :]:
                if row.strip() == "```":
                    return "\n".join(body) + "\n"
                body.append(row)
    return None


def main(argv: list[str]) -> int:
    block = fenced_block(Path(argv[0]).read_text(encoding="utf-8"), argv[1])
    if block is None:
        print(f"no ```{argv[1]} block in {argv[0]}", file=sys.stderr)
        return 1
    sys.stdout.write(block)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
