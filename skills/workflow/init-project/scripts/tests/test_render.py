from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from helpers import write

from init import InitError, make_tokens, render_tree

TOKENS = {
    "__TOOL_NAME__": "notes",
    "__GO_MODULE__": "github.com/acme/notes",
}


class RenderTreeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.src = base / "tpl"
        self.dst = base / "repo" / "tools" / "notes"
        self.src.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_tokens_in_content_and_paths(self) -> None:
        write(self.src, "cmd/__TOOL_NAME__/main.go", "module __GO_MODULE__\n")
        created = render_tree(self.src, self.dst, TOKENS)
        out = self.dst / "cmd/notes/main.go"
        self.assertEqual(out.read_text(), "module github.com/acme/notes\n")
        self.assertEqual(created, [out])

    def test_binary_files_copied_verbatim(self) -> None:
        data = bytes(range(256))
        (self.src / "icon.png").write_bytes(data)
        render_tree(self.src, self.dst, TOKENS)
        self.assertEqual((self.dst / "icon.png").read_bytes(), data)

    def test_executable_bit_preserved(self) -> None:
        script = write(self.src, "run.sh", "#!/bin/sh\n")
        os.chmod(script, 0o755)
        render_tree(self.src, self.dst, TOKENS)
        self.assertEqual((self.dst / "run.sh").stat().st_mode & 0o777, 0o755)

    def test_refuses_non_empty_dst(self) -> None:
        write(self.src, "a.txt", "a")
        write(self.dst, "keep.txt", "mine")
        with self.assertRaises(InitError) as ctx:
            render_tree(self.src, self.dst, TOKENS)
        self.assertIn("tools/notes already exists", str(ctx.exception))
        self.assertEqual(sorted(p.name for p in self.dst.iterdir()), ["keep.txt"])

    def test_unknown_token_left_fails(self) -> None:
        write(self.src, "ok.txt", "fine")
        write(self.src, "bad.txt", "__NOPE__")
        with self.assertRaises(InitError) as ctx:
            render_tree(self.src, self.dst, TOKENS)
        self.assertIn("bad.txt", str(ctx.exception))
        self.assertFalse(self.dst.exists())

    def test_symlink_preserved(self) -> None:
        write(self.src, "real/x.md", "x")
        (self.src / "link").symlink_to("real")
        render_tree(self.src, self.dst, TOKENS)
        self.assertTrue((self.dst / "link").is_symlink())
        self.assertEqual(os.readlink(self.dst / "link"), "real")

    def test_tmpl_suffix_stripped(self) -> None:
        write(self.src, "skills/x/SKILL.md.tmpl", "name: x")
        render_tree(self.src, self.dst, TOKENS)
        self.assertTrue((self.dst / "skills/x/SKILL.md").is_file())
        self.assertFalse((self.dst / "skills/x/SKILL.md.tmpl").exists())

    def test_make_tokens(self) -> None:
        tokens = make_tokens("Field Notes", "com.acme.fieldnotes", None, None)
        self.assertEqual(tokens["__APP_SLUG__"], "field-notes")
        self.assertEqual(tokens["__APP_ID_PATH__"], "com/acme/fieldnotes")
        self.assertEqual(tokens["__APP_NAME__"], "Field Notes")


if __name__ == "__main__":
    unittest.main()
