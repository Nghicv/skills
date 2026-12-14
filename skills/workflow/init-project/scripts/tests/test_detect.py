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

    def test_code_at_the_root_is_foreign(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "package.json", "{}")
            write(root, "src/app/page.tsx", "")
            state = detect_repo(root)
            self.assertEqual(state.kind, "foreign")
            self.assertIn("package.json", state.reason)

    def test_untracked_code_is_foreign_too(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, "main.go", "package main\n")
            self.assertEqual(detect_repo(root).kind, "foreign")

    def test_other_workflows_are_foreign(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, ".github/workflows/deploy.yml", "on: push\n")
            self.assertEqual(detect_repo(root).kind, "foreign")

    def test_repo_housekeeping_files_still_count_as_empty(self) -> None:
        tmp, root = git_repo()
        with tmp:
            for rel in ("README.md", "LICENSE", ".gitignore", ".gitattributes", ".editorconfig",
                        ".github/CODEOWNERS", ".github/ISSUE_TEMPLATE/bug.md", ".github/dependabot.yml",
                        "docs/idea.md", ".DS_Store"):
                write(root, rel, "x\n")
            self.assertEqual(detect_repo(root).kind, "empty")

    def test_ignored_files_do_not_count(self) -> None:
        tmp, root = git_repo()
        with tmp:
            write(root, ".gitignore", "node_modules/\n")
            write(root, "node_modules/x/index.js", "")
            self.assertEqual(detect_repo(root).kind, "empty")


if __name__ == "__main__":
    unittest.main()
