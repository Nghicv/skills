from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import git_repo, write

from init import detect_repo


class DetectRepoTest(unittest.TestCase):
    def test_not_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(detect_repo(Path(tmp)).kind, "not_git")

    def test_empty_repo(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "README.md", "# x\n")
            self.assertEqual(detect_repo(root).kind, "empty")

    def test_owned_repo(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "AGENTS.md", "# x\n<!-- >>> init-project:root -->\n")
            write(root, "tools/cli/go.mod", "module x\n")
            state = detect_repo(root)
            self.assertEqual(state.kind, "owned")
            self.assertEqual(state.platforms, ["tool:cli"])

    def test_foreign_agents_md(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "AGENTS.md", "# hand written\n")
            state = detect_repo(root)
            self.assertEqual(state.kind, "foreign")
            self.assertIn("AGENTS.md", state.reason)

    def test_foreign_platform_dir(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "android/build.gradle.kts", "")
            state = detect_repo(root)
            self.assertEqual(state.kind, "foreign")
            self.assertIn("android/", state.reason)

    def test_foreign_ci(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, ".github/workflows/ci.yml", "on: push\n")
            self.assertEqual(detect_repo(root).kind, "foreign")


if __name__ == "__main__":
    unittest.main()
