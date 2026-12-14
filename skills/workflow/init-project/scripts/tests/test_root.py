from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import SKILL

from init import make_tokens, render_tree

ROOT_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    ".gitignore",
    "lefthook.yml",
    ".github/workflows/ci.yml",
    ".claude/settings.json",
    ".codex/hooks.json",
    "docs/adr/0001-record-architecture-decisions.md",
    "tools/agent-hooks/platforms.conf",
]
ANCHORS = {
    ".github/workflows/ci.yml": ["init-project:filters", "init-project:jobs", "init-project:needs"],
    "lefthook.yml": ["init-project:lefthook-pre-commit", "init-project:lefthook-pre-push"],
    "AGENTS.md": ["init-project:agents-platforms", "init-project:root"],
    "tools/agent-hooks/platforms.conf": ["init-project:hook-platforms"],
}
SECRET_PATTERNS = ["*.jks", "*.keystore", "*.p8", "*.p12", "service-account*.json", ".env", ".env.*", "!.env.example", ".dev.vars"]


class RootTemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "repo"
        render_tree(SKILL / "templates/root", cls.repo, make_tokens("Notes", None, None, None))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_root_files_rendered(self) -> None:
        for rel in ROOT_FILES:
            self.assertTrue((self.repo / rel).is_file(), rel)

    def test_anchors_present_once(self) -> None:
        for rel, anchors in ANCHORS.items():
            text = (self.repo / rel).read_text()
            for anchor in anchors:
                self.assertGreaterEqual(text.count(anchor), 1, f"{anchor} in {rel}")

    def test_root_markdown_limits(self) -> None:
        self.assertLessEqual(len((self.repo / "AGENTS.md").read_text().splitlines()), 150)

    def test_claude_md_imports_agents(self) -> None:
        self.assertEqual((self.repo / "CLAUDE.md").read_text().splitlines()[0], "@AGENTS.md")

    def test_yaml_parses(self) -> None:
        for rel in (".github/workflows/ci.yml", "lefthook.yml"):
            result = subprocess.run(
                ["ruby", "-ryaml", "-e", "YAML.load_file(ARGV[0])", str(self.repo / rel)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, f"{rel}: {result.stderr}")

    def test_settings_json_valid(self) -> None:
        claude = json.loads((self.repo / ".claude/settings.json").read_text())
        post = claude["hooks"]["PostToolUse"][0]
        self.assertEqual(post["matcher"], "Edit|Write")
        self.assertIn("post-edit.sh", post["hooks"][0]["command"])
        self.assertIn("stop.sh", claude["hooks"]["Stop"][0]["hooks"][0]["command"])
        codex = json.loads((self.repo / ".codex/hooks.json").read_text())
        self.assertIn("apply_patch", codex["hooks"]["PostToolUse"][0]["matcher"])

    def test_gitignore_patterns(self) -> None:
        lines = (self.repo / ".gitignore").read_text().splitlines()
        for pattern in SECRET_PATTERNS:
            self.assertIn(pattern, lines)

    def test_ci_ok_gate(self) -> None:
        text = (self.repo / ".github/workflows/ci.yml").read_text()
        self.assertIn("dorny/paths-filter@v4", text)
        self.assertIn("contains(needs.*.result, 'failure')", text)
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", text)


if __name__ == "__main__":
    unittest.main()


class GitHookScriptsTest(unittest.TestCase):
    hooks = SKILL / "templates/root/tools/agent-hooks"

    def run_script(self, name: str, *args: str) -> int:
        return subprocess.run([str(self.hooks / name), *args], capture_output=True).returncode

    def test_secret_guard_blocks_secret_files(self) -> None:
        for path in ("android/app/release.jks", "api/.dev.vars", ".env", ".env.production", "AuthKey_X.p8", "service-account-play.json"):
            self.assertEqual(self.run_script("secret-guard.sh", "src/a.kt", path), 1, path)

    def test_secret_guard_allows_normal_files(self) -> None:
        self.assertEqual(self.run_script("secret-guard.sh", ".env.example", "src/env.ts", "README.md"), 0)
        self.assertEqual(self.run_script("secret-guard.sh"), 0)

    def test_commit_msg_accepts_conventional(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            msg = Path(tmp) / "MSG"
            for subject in ("feat(tool:notes): add rm", "fix: crash", "refactor!: drop v1", "Merge branch 'x'", 'Revert "feat: x"', "squash! fix: crash", "amend! fix: crash", "fixup! fix: crash"):
                msg.write_text(subject + "\n\nbody\n")
                self.assertEqual(self.run_script("commit-msg.sh", str(msg)), 0, subject)

    def test_commit_msg_rejects_other(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            msg = Path(tmp) / "MSG"
            for subject in ("update stuff", "Feat: x", "feat:missing space"):
                msg.write_text(subject + "\n")
                self.assertEqual(self.run_script("commit-msg.sh", str(msg)), 1, subject)


CREDIT = "Adapted from pstack `no-comments` and `comment-sicko` (MIT, © 2026 Lauren Tan, https://github.com/cursor/plugins/tree/main/pstack)"


class CommentPolicyFilesTest(unittest.TestCase):
    root = SKILL / "templates/root"

    def test_no_comments_skill_frontmatter(self) -> None:
        lines = (self.root / ".agents/skills/no-comments/SKILL.md.tmpl").read_text().splitlines()
        self.assertEqual(lines[0], "---")
        self.assertIn("name: no-comments", lines)
        description = next(line for line in lines if line.startswith("description: "))
        value = description[len("description: "):].strip('"')
        self.assertTrue(value.startswith("Use when"))
        self.assertLessEqual(len(value), 1024)

    def test_reviewer_present_for_both_harnesses(self) -> None:
        claude = (self.root / ".claude/agents/comment-reviewer.md").read_text().splitlines()
        self.assertIn("name: comment-reviewer", claude)
        codex = (self.root / ".codex/agents/comment-reviewer.toml").read_text().splitlines()
        self.assertIn('name = "comment-reviewer"', codex)
        self.assertTrue(any(line.startswith("description = ") for line in codex))
        self.assertIn('developer_instructions = """', codex)

    def test_claude_skill_symlink_resolves(self) -> None:
        link = self.root / ".claude/skills/no-comments"
        self.assertTrue(link.is_symlink())
        self.assertTrue((link / "SKILL.md.tmpl").is_file())

    def test_credit_line_present(self) -> None:
        for rel in (".agents/skills/no-comments/SKILL.md.tmpl", ".claude/agents/comment-reviewer.md", ".codex/agents/comment-reviewer.toml"):
            self.assertIn(CREDIT, (self.root / rel).read_text(), rel)

    def test_rendered_repo_keeps_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "r"
            render_tree(self.root, repo, make_tokens("Notes", None, None, None))
            self.assertTrue((repo / ".claude/skills/no-comments/SKILL.md").is_file())
