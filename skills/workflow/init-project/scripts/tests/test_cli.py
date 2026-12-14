from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import SCRIPTS, commit_all, git_repo, write


def make_templates(base: Path) -> Path:
    tpl = base / "templates"
    write(tpl, "root/AGENTS.md", "# Repo\n<!-- >>> init-project:root -->\n<!-- <<< init-project:root -->\n<!-- init-project:agents-platforms -->\n")
    write(tpl, "root/.github/workflows/ci.yml", "jobs:\n  # init-project:jobs\n")
    write(tpl, "tool/go.mod", "module __GO_MODULE__\n")
    write(tpl, "tool/_root/agents-platforms.md", "- `tools/__TOOL_NAME__/`\n")
    write(tpl, "tool/_root/jobs.yml", "tool-__TOOL_NAME__:\n  runs-on: ubuntu-latest\n")
    write(tpl, "tool/_root/.claude/rules/tool-__TOOL_NAME__.md", "rules\n")
    return tpl


def run_cli(repo: Path, templates: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "init.py"), *args, "--repo", str(repo), "--templates", str(templates)],
        capture_output=True,
        text=True,
    )


def status(repo: Path) -> str:
    return subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.templates = make_templates(Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_cli_tool_on_empty_repo(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, self.templates, "tool", "--name", "Notes", "--go-module", "example.com/notes")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((repo / "tools/notes/go.mod").read_text(), "module example.com/notes\n")
            self.assertIn("<!-- >>> init-project:tool:notes -->", (repo / "AGENTS.md").read_text())
            self.assertIn("  tool-notes:\n    runs-on: ubuntu-latest", (repo / ".github/workflows/ci.yml").read_text())
            self.assertTrue((repo / ".claude/rules/tool-notes.md").is_file())

    def test_cli_tool_twice_refuses(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            self.assertEqual(run_cli(repo, self.templates, "tool", "--name", "Notes").returncode, 0)
            commit_all(repo)
            before = status(repo)
            second = run_cli(repo, self.templates, "tool", "--name", "Notes")
            self.assertEqual(second.returncode, 1)
            self.assertIn("tools/notes already exists", second.stderr)
            self.assertEqual(status(repo), before)

    def test_cli_second_tool_added(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            run_cli(repo, self.templates, "tool", "--name", "Notes")
            result = run_cli(repo, self.templates, "tool", "--name", "Notes", "--tool-name", "sync")
            self.assertEqual(result.returncode, 0, result.stderr)
            text = (repo / "AGENTS.md").read_text()
            self.assertIn("init-project:tool:notes", text)
            self.assertIn("init-project:tool:sync", text)

    def test_cli_foreign_repo_refuses(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "AGENTS.md", "# mine\n")
            result = run_cli(repo, self.templates, "tool", "--name", "Notes")
            self.assertEqual(result.returncode, 1)
            self.assertIn("not created by init-project", result.stderr)
            self.assertFalse((repo / "tools").exists())

    def test_cli_unknown_type_rejected(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, self.templates, "desktop", "--name", "Notes")
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
