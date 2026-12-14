from __future__ import annotations

import subprocess
import sys
import unittest

from helpers import SKILL, commit_all, git_repo, write

sys.path.insert(0, str(SKILL / "templates/root/tools/agent-hooks"))

from comment_hint import added_comments, find_comments


def texts(path: str, source: str) -> list[str]:
    return [c.text for c in find_comments(path, source)]


class FindCommentsTest(unittest.TestCase):
    def test_line_comment_kotlin(self) -> None:
        found = find_comments("A.kt", "val a = 1\nval b = 2 // two\n")
        self.assertEqual([(c.line, c.text) for c in found], [(2, "// two")])

    def test_block_comment_ts(self) -> None:
        found = find_comments("a.ts", "const a = 1\n/* first\n   second */\nconst b = 2\n")
        self.assertEqual(found[0].line, 2)
        self.assertIn("second", found[0].text)
        self.assertEqual(found[0].end_line, 3)

    def test_url_in_string_ignored(self) -> None:
        self.assertEqual(texts("A.kt", 'val u = "https://x.y//z"\nval c = \'/\'\n'), [])

    def test_slashes_in_template_literal_ignored(self) -> None:
        self.assertEqual(texts("a.ts", "const u = `${base}//api/${id}`\n"), [])

    def test_swift_multiline_string_ignored(self) -> None:
        source = 'let s = """\n  // not a comment\n  """\nlet x = 1 // real\n'
        self.assertEqual(texts("A.swift", source), ["// real"])

    def test_go_raw_string_ignored(self) -> None:
        self.assertEqual(texts("a.go", "var s = `// raw\n# raw`\n"), [])

    def test_escaped_quote_in_string(self) -> None:
        self.assertEqual(texts("a.go", 'var s = "a\\"//b"\n'), [])

    def test_directives_kept(self) -> None:
        source = "\n".join([
            "// swiftlint:disable:next force_unwrapping",
            "//go:build linux",
            "//nolint:funlen // generated table",
            "// biome-ignore lint/suspicious/noExplicitAny: vendor type",
            "// MARK: - Section",
            "// eslint-disable-next-line no-console -- cli output",
            "// @ts-expect-error vendor types are wrong",
            "",
        ])
        self.assertEqual(texts("a.ts", source), [])

    def test_swift_tools_version_kept(self) -> None:
        self.assertEqual(texts("Package.swift", "// swift-tools-version: 6.4\nimport PackageDescription\n"), [])

    def test_link_comment_kept(self) -> None:
        self.assertEqual(texts("a.go", "x := 1 // works around https://github.com/x/y/issues/1\n"), [])

    def test_license_header_kept(self) -> None:
        source = "// Copyright 2026 Acme\n// SPDX-License-Identifier: MIT\npackage a\n// later\n"
        self.assertEqual(texts("a.go", source), ["// later"])

    def test_shebang_kept(self) -> None:
        self.assertEqual(texts("a.sh", "#!/usr/bin/env bash\necho hi # greet\n"), ["# greet"])

    def test_hash_inside_shell_words_ignored(self) -> None:
        source = 'n=${#items[@]}\necho "$#" \'#x\'\nurl: http://a/b#frag\n'
        self.assertEqual(texts("a.sh", source), [])

    def test_yaml_comment_and_apostrophe(self) -> None:
        source = "name: don't stop\n# explain\nkey: v # trailing\n"
        self.assertEqual(texts("a.yml", source), ["# explain", "# trailing"])

    def test_python_docstring_is_not_a_comment(self) -> None:
        self.assertEqual(texts("a.py", 'def f():\n    """# no"""\n    return 1  # yes\n'), ["# yes"])

    def test_python_prefixed_strings_ignored(self) -> None:
        self.assertEqual(texts("a.py", 'x = f"value #1"\ny = r"a #b"\nz = b"c #d"\nw = rb"e #f"\n'), [])

    def test_init_project_markers_kept(self) -> None:
        source = "  # init-project:jobs\n  # >>> init-project:tool:x\n  # <<< init-project:tool:x\n"
        self.assertEqual(texts("ci.yml", source), [])

    def test_unknown_extension_ignored(self) -> None:
        self.assertEqual(texts("a.md", "# Title\n"), [])


class AddedCommentsTest(unittest.TestCase):
    def test_added_only(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            path = write(repo, "a.go", "package a\n// old\n")
            commit_all(repo)
            path.write_text("package a\n// old\nvar x = 1\n// new\n")
            found = added_comments("a.go", repo)
            self.assertEqual([(c.line, c.text) for c in found], [(4, "// new")])

    def test_untracked_file_reports_all(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "seed.txt", "x")
            commit_all(repo)
            write(repo, "b.go", "// one\npackage b\n")
            self.assertEqual([c.line for c in added_comments("b.go", repo)], [1])

    def test_repo_without_commits_reports_all(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "b.go", "// one\n")
            self.assertEqual(len(added_comments("b.go", repo)), 1)


class CliTest(unittest.TestCase):
    def test_all_mode_exit_codes(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, "clean/a.go", "package a\n")
            write(repo, "dirty/a.go", "package a // why\n")
            script = SKILL / "templates/root/tools/agent-hooks/comment_hint.py"
            clean = subprocess.run([sys.executable, str(script), "--all", str(repo / "clean")], capture_output=True, text=True)
            dirty = subprocess.run([sys.executable, str(script), "--all", str(repo / "dirty")], capture_output=True, text=True)
            self.assertEqual(clean.returncode, 0)
            self.assertEqual(dirty.returncode, 1)
            self.assertIn("a.go:1: // why", dirty.stdout)

    def test_all_mode_skips_gitignored_files(self) -> None:
        tmp, repo = git_repo()
        with tmp:
            write(repo, ".gitignore", "gen.d.ts\n")
            write(repo, "web/gen.d.ts", "// generated\n")
            write(repo, "web/a.ts", "export const a = 1\n")
            script = SKILL / "templates/root/tools/agent-hooks/comment_hint.py"
            result = subprocess.run([sys.executable, str(script), "--all", str(repo / "web")], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
