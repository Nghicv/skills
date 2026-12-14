from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from helpers import SKILL, commit_all, git_repo, write

HOOKS = SKILL / "templates/root/tools/agent-hooks"
sys.path.insert(0, str(HOOKS))

from hooklib import edited_files, run_post_edit, run_stop

FAKE_LINT = '#!/bin/sh\nif grep -q BAD "$1"; then echo "$1:1: BAD is not allowed"; exit 1; fi\n'


def setup_repo(conf_binary: str = "tools/fake-lint.sh"):
    tmp, repo = git_repo()
    lint = write(repo, "tools/fake-lint.sh", FAKE_LINT)
    os.chmod(lint, 0o755)
    write(repo, "tools/agent-hooks/platforms.conf", f"# init-project:hook-platforms\ntools/cli/**/*.go\ttools/fake-lint.sh {{file}}\t{conf_binary}\n")
    write(repo, "README.md", "x\n")
    commit_all(repo)
    return tmp, repo


def claude_payload(path: Path) -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": "Write", "tool_input": {"file_path": str(path)}}


class EditedFilesTest(unittest.TestCase):
    def test_claude_write_payload(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\n")
            self.assertEqual(edited_files(claude_payload(path), repo), [path])

    def test_codex_patch_multiple_files(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            added = write(repo, "tools/cli/new.go", "package a\n")
            updated = write(repo, "tools/cli/old.go", "package a\n")
            patch = "\n".join([
                "*** Begin Patch",
                "*** Add File: tools/cli/new.go",
                "+package a",
                "*** Update File: tools/cli/old.go",
                "@@",
                "*** Delete File: tools/cli/gone.go",
                "*** Update File: README.md",
                "*** End Patch",
            ])
            payload = {"tool_name": "apply_patch", "cwd": str(repo), "tool_input": {"command": patch}}
            self.assertEqual(edited_files(payload, repo), [added, updated, repo / "README.md"])
            code, out, err = run_post_edit(payload, repo)
            self.assertEqual(code, 0, err)


class CodexMoveTest(unittest.TestCase):
    def test_codex_move_lints_new_path(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            moved = write(repo, "tools/cli/new_name.go", "package a\n")
            patch = "*** Begin Patch\n*** Update File: tools/cli/old_name.go\n*** Move to: tools/cli/new_name.go\n@@\n*** End Patch"
            payload = {"tool_name": "apply_patch", "cwd": str(repo), "tool_input": {"command": patch}}
            self.assertEqual(edited_files(payload, repo), [moved])


class PostEditTest(unittest.TestCase):
    def test_lint_failure_exits_2_with_locations(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\nBAD\n")
            code, _, err = run_post_edit(claude_payload(path), repo)
            self.assertEqual(code, 2)
            self.assertIn("a.go:1: BAD is not allowed", err)

    def test_comment_hint_is_additional_context_not_block(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\n// explain\n")
            code, out, _ = run_post_edit(claude_payload(path), repo)
            self.assertEqual(code, 0)
            context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
            self.assertTrue(context.startswith("New comments in tools/cli/a.go: keep only keep-list comments"))
            self.assertIn("  L2: // explain", context)

    def test_lint_failure_also_carries_comment_hint(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\nBAD\n// explain\n")
            code, _, err = run_post_edit(claude_payload(path), repo)
            self.assertEqual(code, 2)
            self.assertIn("L3: // explain", err)

    def test_missing_binary_does_not_block(self) -> None:
        tmp, repo = setup_repo(conf_binary="definitely-not-installed-lint")
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\nBAD\n")
            code, out, err = run_post_edit(claude_payload(path), repo)
            self.assertEqual(code, 0)
            self.assertIn("note: definitely-not-installed-lint not installed, skipped", out + err)

    def test_file_outside_platforms_noop(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "docs/x.md", "BAD\n")
            self.assertEqual(run_post_edit(claude_payload(path), repo), (0, "", ""))

    def test_clean_file_is_silent(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            path = write(repo, "tools/cli/a.go", "package a\n")
            self.assertEqual(run_post_edit(claude_payload(path), repo), (0, "", ""))


class SilentLintTest(unittest.TestCase):
    def test_silent_lint_failure_still_blocks(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "tools/agent-hooks/platforms.conf", "tools/cli/**/*.go\tgrep -q BAD {file} && exit 1 || exit 0\tgrep\n")
            path = write(repo, "tools/cli/a.go", "BAD\n")
            code, _, err = run_post_edit(claude_payload(path), repo)
            self.assertEqual(code, 2)
            self.assertIn("tools/cli/a.go: lint exited 1", err)


class StopTest(unittest.TestCase):
    def test_stop_respects_stop_hook_active(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            write(repo, "tools/cli/a.go", "BAD\n")
            self.assertEqual(run_stop({"stop_hook_active": True}, repo)[0], 0)

    def test_stop_lints_changed_files(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            write(repo, "tools/cli/a.go", "BAD\n")
            code, _, err = run_stop({"stop_hook_active": False}, repo)
            self.assertEqual(code, 2)
            self.assertIn("BAD is not allowed", err)

    def test_stop_reminds_about_comments(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            write(repo, "tools/cli/a.go", "package a // why\n")
            code, out, _ = run_stop({}, repo)
            self.assertEqual(code, 0)
            self.assertIn("/no-comments", json.loads(out)["systemMessage"])


class WrapperTest(unittest.TestCase):
    def test_post_edit_wrapper_reads_stdin(self) -> None:
        tmp, repo = setup_repo()
        with tmp:
            hooks = repo / "tools/agent-hooks"
            for name in ("hooklib.py", "comment_hint.py", "post-edit.sh", "stop.sh"):
                (hooks / name).write_bytes((HOOKS / name).read_bytes())
                os.chmod(hooks / name, 0o755)
            path = write(repo, "tools/cli/a.go", "BAD\n")
            result = subprocess.run([str(hooks / "post-edit.sh")], input=json.dumps(claude_payload(path)), capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stderr)


if __name__ == "__main__":
    unittest.main()
