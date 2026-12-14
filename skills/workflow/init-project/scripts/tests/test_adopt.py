from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from helpers import SCRIPTS, SKILL, commit_all, git_repo, write

from repo_state import detect_repo

TEMPLATES = SKILL / "templates"
NEXT_FILES = {
    "package.json": '{"name": "shop", "scripts": {"dev": "next dev", "lint": "next lint", "test": "vitest"}}\n',
    "pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
    "next.config.ts": "export default {}\n",
    "src/app/page.tsx": "// the home page\nexport default function Page() { return null }\n",
    ".gitignore": "node_modules/\n",
    ".github/workflows/deploy.yml": "on: push\n",
}


def run_init(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "init.py"), *args, "--repo", str(repo), "--templates", str(TEMPLATES)],
        capture_output=True,
        text=True,
    )


def snapshot(repo: Path, rels) -> dict[str, bytes]:
    return {rel: (repo / rel).read_bytes() for rel in rels}


def status(repo: Path) -> str:
    return subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout


class AdoptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.repo = git_repo()
        for rel, text in NEXT_FILES.items():
            write(self.repo, rel, text)
        commit_all(self.repo)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def android(self, *extra: str) -> subprocess.CompletedProcess:
        return run_init(self.repo, "android", "--name", "Shop", "--id", "com.acme.shop", *extra)

    def test_without_adopt_it_refuses_and_names_the_flag(self) -> None:
        result = self.android()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--adopt", result.stderr)
        self.assertEqual(status(self.repo), "")

    def test_adopt_adds_the_platform_and_leaves_existing_code_untouched(self) -> None:
        before = snapshot(self.repo, ["package.json", "pnpm-lock.yaml", "next.config.ts", "src/app/page.tsx",
                                      ".github/workflows/deploy.yml"])
        result = self.android("--adopt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(snapshot(self.repo, before), before)
        self.assertTrue((self.repo / "android/settings.gradle.kts").is_file())
        self.assertTrue((self.repo / ".github/workflows/ci.yml").is_file())
        self.assertTrue((self.repo / ".gitignore").read_text().startswith("node_modules/\n"))
        self.assertEqual(detect_repo(self.repo).kind, "owned")

    def test_existing_code_is_listed_as_unmanaged_in_agents_md(self) -> None:
        self.assertEqual(self.android("--adopt").returncode, 0)
        agents = (self.repo / "AGENTS.md").read_text()
        self.assertIn("## Code init-project does not manage", agents)
        self.assertIn("- `./` (`package.json`): `pnpm run lint`, `pnpm run test`", agents)
        self.assertIn("`android/`", agents)
        self.assertNotIn("android", (self.repo / "AGENTS.md").read_text().split("## Code init-project")[1].split("\n\n")[1])

    def test_hooks_and_lint_never_cover_the_existing_code(self) -> None:
        self.assertEqual(self.android("--adopt").returncode, 0)
        conf = (self.repo / "tools/agent-hooks/platforms.conf").read_text()
        rows = [line for line in conf.splitlines() if line and not line.startswith("#")]
        self.assertTrue(rows)
        self.assertTrue(all(row.startswith("android/") for row in rows), rows)

    def test_commit_msg_hook_is_off_unless_asked(self) -> None:
        self.assertEqual(self.android("--adopt").returncode, 0)
        self.assertNotIn("commit-msg", (self.repo / "lefthook.yml").read_text())

    def test_commit_msg_hook_on_request(self) -> None:
        self.assertEqual(self.android("--adopt", "--commit-msg").returncode, 0)
        self.assertIn("conventional-commit", (self.repo / "lefthook.yml").read_text())

    def test_existing_agent_files_keep_their_content(self) -> None:
        write(self.repo, "AGENTS.md", "# Shop\n\nUse pnpm.\n")
        write(self.repo, "CLAUDE.md", "Be brief.\n")
        write(self.repo, ".claude/settings.json", '{"permissions": {"allow": ["Bash(pnpm test)"]}}\n')
        commit_all(self.repo)
        self.assertEqual(self.android("--adopt").returncode, 0)
        agents = (self.repo / "AGENTS.md").read_text()
        self.assertTrue(agents.startswith("# Shop\n\nUse pnpm.\n"))
        self.assertIn("init-project:root", agents)
        claude = (self.repo / "CLAUDE.md").read_text()
        self.assertTrue(claude.startswith("Be brief.\n"))
        self.assertIn("@AGENTS.md", claude)
        settings = (self.repo / ".claude/settings.json").read_text()
        self.assertIn("Bash(pnpm test)", settings)
        self.assertIn("post-edit.sh", settings)

    def test_claude_md_that_already_imports_agents_md_is_left_alone(self) -> None:
        write(self.repo, "AGENTS.md", "# Shop\n")
        write(self.repo, "CLAUDE.md", "@AGENTS.md\n")
        commit_all(self.repo)
        self.assertEqual(self.android("--adopt").returncode, 0)
        self.assertEqual((self.repo / "CLAUDE.md").read_text(), "@AGENTS.md\n")

    def test_refuses_an_existing_lefthook_or_ci_workflow(self) -> None:
        for rel in ("lefthook.yml", ".github/workflows/ci.yml"):
            with self.subTest(rel=rel):
                write(self.repo, rel, "x: 1\n")
                commit_all(self.repo)
                result = self.android("--adopt")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(rel, result.stderr)
                self.assertEqual(status(self.repo), "")
                (self.repo / rel).unlink()
                commit_all(self.repo)

    def test_web_and_be_need_a_root_without_a_javascript_workspace(self) -> None:
        result = run_init(self.repo, "web", "--name", "Shop", "--adopt")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("package.json", result.stderr)
        self.assertEqual(status(self.repo), "")

    def test_web_can_be_adopted_next_to_code_without_a_javascript_root(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "App/Package.swift", "// swift-tools-version: 6.0\n")
            commit_all(repo)
            result = run_init(repo, "web", "--name", "Shop", "--adopt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("- `App/` (`Package.swift`)", (repo / "AGENTS.md").read_text())

    def test_warns_about_tracked_files_the_new_gitignore_would_hide(self) -> None:
        write(self.repo, "build/keep.txt", "x")
        commit_all(self.repo)
        result = self.android("--adopt")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("build/keep.txt", result.stderr)

    def test_a_second_platform_after_adoption_needs_no_flag(self) -> None:
        self.assertEqual(self.android("--adopt").returncode, 0)
        commit_all(self.repo)
        result = run_init(self.repo, "ios", "--name", "Shop", "--id", "com.acme.shop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(status(self.repo).count("src/app"), 0)
        self.assertTrue((self.repo / "ios").is_dir())


if __name__ == "__main__":
    unittest.main()
