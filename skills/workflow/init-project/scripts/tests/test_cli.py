from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import SCRIPTS, SKILL, commit_all, git_repo, write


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


class RealTemplatesTest(unittest.TestCase):
    def test_tool_on_empty_repo_with_real_templates(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, SKILL / "templates", "tool", "--name", "Notes", "--go-module", "example.com/notes")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((repo / "tools/notes/cmd/notes/main.go").is_file())
            self.assertTrue((repo / ".agents/skills/no-comments/SKILL.md").is_file())
            ci = (repo / ".github/workflows/ci.yml").read_text()
            self.assertIn("            tool-notes: ['tools/notes/**']", ci)
            self.assertIn("  tool-notes:\n    needs: changes", ci)
            self.assertIn("      - tool-notes\n", ci)
            conf = (repo / "tools/agent-hooks/platforms.conf").read_text()
            self.assertIn("tools/notes/**/*.go\t", conf)
            self.assertIn("init-project:tool:notes", (repo / "lefthook.yml").read_text())
            self.assertIn("`tools/notes/`", (repo / "AGENTS.md").read_text())
            self.assertTrue((repo / ".claude/rules/tool-notes.md").is_file())
            yaml = subprocess.run(["ruby", "-ryaml", "-e", "ARGV.each { |f| YAML.load_file(f) }", str(repo / ".github/workflows/ci.yml"), str(repo / "lefthook.yml")], capture_output=True, text=True)
            self.assertEqual(yaml.returncode, 0, yaml.stderr)


class ReviewFixesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.templates = SKILL / "templates"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_failed_merge_writes_nothing(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            self.assertEqual(run_cli(repo, self.templates, "tool", "--name", "Notes").returncode, 0)
            conf = repo / "tools/agent-hooks/platforms.conf"
            conf.write_text(conf.read_text().replace("# init-project:hook-platforms\n", ""))
            commit_all(repo)
            result = run_cli(repo, self.templates, "tool", "--name", "Notes", "--tool-name", "third")
            self.assertEqual(result.returncode, 1)
            self.assertIn("hook-platforms", result.stderr)
            self.assertEqual(status(repo), "")

    def test_bad_tool_names_rejected(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            for args in (["--tool-name", "../../escaped"], ["--name", "!!!"], ["--tool-name", "Big"], ["--tool-name", "ios"], ["--tool-name", "agent-hooks"]):
                argv = ["tool", "--name", "Notes", *args] if args[0] != "--name" else ["tool", *args]
                result = run_cli(repo, self.templates, *argv)
                self.assertEqual(result.returncode, 1, args)
                self.assertIn("tool name", result.stderr)
            self.assertEqual(status(repo), "")
            self.assertFalse((repo.parent / "escaped").exists())

    def test_name_with_quote_rejected(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, self.templates, "tool", "--name", 'Say "hi"', "--tool-name", "hi")
            self.assertEqual(result.returncode, 1)
            self.assertIn("name", result.stderr)

    def test_unsafe_name_rejected_for_every_type(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, self.templates, "ios", "--name", 'Say "hi"', "--id", "com.example.hi")
            self.assertEqual(result.returncode, 1)
            self.assertIn("invalid name", result.stderr)
            self.assertEqual(status(repo), "")

    def test_tool_ignores_derived_app_id(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            result = run_cli(repo, self.templates, "tool", "--name", "2048 Game", "--tool-name", "game")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_run_from_subfolder_writes_at_git_root(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            (repo / "sub").mkdir()
            result = run_cli(repo / "sub", self.templates, "tool", "--name", "Notes")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((repo / "AGENTS.md").is_file())
            self.assertTrue((repo / "tools/notes/go.mod").is_file())
            self.assertFalse((repo / "sub/AGENTS.md").exists())

    def test_existing_gitignore_is_extended(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, ".gitignore", "bin/\n")
            result = run_cli(repo, self.templates, "tool", "--name", "Notes")
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = (repo / ".gitignore").read_text().splitlines()
            self.assertEqual(lines[0], "bin/")
            self.assertIn("*.jks", lines)

    def test_lefthook_go_glob_crosses_directories(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            run_cli(repo, self.templates, "tool", "--name", "Notes")
            self.assertIn('glob: "**/*.go"', (repo / "lefthook.yml").read_text())


class IfMissingTest(unittest.TestCase):
    def test_if_missing_files_created_once_and_kept(self) -> None:
        base = tempfile.TemporaryDirectory()
        with base:
            tpl = make_templates(Path(base.name))
            write(tpl, "web/package.json", "{}")
            write(tpl, "web/_root/_if_missing/pnpm-workspace.yaml", "packages: [web, api]\n")
            write(tpl, "be/package.json", "{}")
            write(tpl, "be/_root/_if_missing/pnpm-workspace.yaml", "packages: [web, api]\n")
            tmp, repo = git_repo()
            with tmp:
                self.assertEqual(run_cli(repo, tpl, "web", "--name", "Notes").returncode, 0)
                (repo / "pnpm-workspace.yaml").write_text("packages: [web, api, owner]\n")
                result = run_cli(repo, tpl, "be", "--name", "Notes")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((repo / "pnpm-workspace.yaml").read_text(), "packages: [web, api, owner]\n")
                self.assertFalse((repo / "_if_missing").exists())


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
