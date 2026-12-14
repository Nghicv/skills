from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from helpers import write

from init import merge_json_hooks, upsert_block

CI = "jobs:\n  ci-ok:\n    needs:\n      - changes\n      # init-project:needs\n    runs-on: x\n"


class UpsertBlockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_upsert_inserts_after_anchor_with_indent(self) -> None:
        ci = write(self.root, "ci.yml", CI)
        self.assertTrue(upsert_block(ci, "tool:notes", "- tool-notes\n", "init-project:needs"))
        expected = (
            "      # init-project:needs\n"
            "      # >>> init-project:tool:notes\n"
            "      - tool-notes\n"
            "      # <<< init-project:tool:notes\n"
        )
        self.assertIn(expected, ci.read_text())

    def test_upsert_idempotent(self) -> None:
        ci = write(self.root, "ci.yml", CI)
        upsert_block(ci, "tool:notes", "- tool-notes\n", "init-project:needs")
        before = ci.read_bytes()
        self.assertFalse(upsert_block(ci, "tool:notes", "- tool-notes\n", "init-project:needs"))
        self.assertEqual(ci.read_bytes(), before)

    def test_upsert_replaces_changed_body(self) -> None:
        ci = write(self.root, "ci.yml", CI)
        upsert_block(ci, "tool:notes", "- tool-notes\n", "init-project:needs")
        ci.write_text(ci.read_text().replace("runs-on: x", "runs-on: owner-edit"))
        self.assertTrue(upsert_block(ci, "tool:notes", "- tool-notes-v2\n", "init-project:needs"))
        text = ci.read_text()
        self.assertIn("      - tool-notes-v2\n", text)
        self.assertNotIn("- tool-notes\n", text)
        self.assertIn("runs-on: owner-edit", text)
        self.assertEqual(text.count(">>> init-project:tool:notes"), 1)

    def test_markdown_markers(self) -> None:
        md = write(self.root, "AGENTS.md", "## Repo map\n<!-- init-project:agents-platforms -->\n")
        upsert_block(md, "tool:notes", "- `tools/notes/`\n", "init-project:agents-platforms")
        text = md.read_text()
        self.assertIn("<!-- >>> init-project:tool:notes -->\n- `tools/notes/`\n<!-- <<< init-project:tool:notes -->", text)

    def test_same_key_at_two_anchors_in_one_file(self) -> None:
        ci = write(self.root, "ci.yml", "a:\n  # init-project:jobs\nb:\n  # init-project:needs\n")
        upsert_block(ci, "tool:notes", "job: 1\n", "init-project:jobs")
        upsert_block(ci, "tool:notes", "- need\n", "init-project:needs")
        self.assertFalse(upsert_block(ci, "tool:notes", "job: 1\n", "init-project:jobs"))
        text = ci.read_text()
        self.assertIn("  # init-project:jobs\n  # >>> init-project:tool:notes\n  job: 1\n", text)
        self.assertIn("  # init-project:needs\n  # >>> init-project:tool:notes\n  - need\n", text)
        self.assertEqual(text.count(">>> init-project:tool:notes"), 2)

    def test_second_key_at_same_anchor_kept_apart(self) -> None:
        ci = write(self.root, "ci.yml", "  # init-project:needs\n")
        upsert_block(ci, "tool:a", "- a\n", "init-project:needs")
        upsert_block(ci, "tool:b", "- b\n", "init-project:needs")
        self.assertTrue(upsert_block(ci, "tool:a", "- a2\n", "init-project:needs"))
        text = ci.read_text()
        self.assertIn("- a2", text)
        self.assertIn("- b", text)
        self.assertNotIn("- a\n", text)

    def test_missing_anchor_raises(self) -> None:
        ci = write(self.root, "ci.yml", "jobs: {}\n")
        with self.assertRaises(Exception):
            upsert_block(ci, "tool:notes", "x\n", "init-project:needs")


class MergeJsonHooksTest(unittest.TestCase):
    def test_merge_json_hooks_no_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            entry = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "x.sh"}]}
            path.write_text(json.dumps({"permissions": {"allow": []}}))
            self.assertTrue(merge_json_hooks(path, {"hooks": {"PostToolUse": [entry]}}))
            self.assertFalse(merge_json_hooks(path, {"hooks": {"PostToolUse": [entry]}}))
            data = json.loads(path.read_text())
            self.assertEqual(data["hooks"]["PostToolUse"], [entry])
            self.assertEqual(data["permissions"], {"allow": []})


if __name__ == "__main__":
    unittest.main()
