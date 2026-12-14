from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent_bench as bench  # noqa: E402

RUN = Path("/work/runs/edit-ios")


class ClassifyTest(unittest.TestCase):
    def test_paths_by_platform(self) -> None:
        self.assertEqual(bench.classify(f"{RUN}/ios/App/App.swift", RUN, "ios"), "target")
        self.assertEqual(bench.classify(f"{RUN}/android/app/build.gradle.kts", RUN, "ios"), "other:android")
        self.assertEqual(bench.classify("api/src/index.ts", RUN, "web"), "other:be")
        self.assertEqual(bench.classify("packages/shared/src/notes.ts", RUN, "web"), "shared")
        self.assertEqual(bench.classify("packages/shared/src/notes.ts", RUN, "ios"), "root-file")
        self.assertEqual(bench.classify("AGENTS.md", RUN, "ios"), "root-file")
        self.assertEqual(bench.classify(str(RUN), RUN, "ios"), "root-wide")
        self.assertEqual(bench.classify("/etc/hosts", RUN, "ios"), "outside")


class BashClassTest(unittest.TestCase):
    def classes(self, *commands: str, platform: str = "ios") -> list[list[str]]:
        state = {"cwd": ""}
        return [bench.bash_class(c, platform, state, RUN) for c in commands]

    def test_cd_into_the_platform_scopes_later_commands(self) -> None:
        self.assertEqual(self.classes("cd ios && grep -rn sort .", "grep -rn list NotesUI"), [["target"], ["target"]])

    def test_search_from_the_root_without_a_folder_is_repo_wide(self) -> None:
        self.assertEqual(self.classes("git ls-files && grep -rn sort ."), [["root-wide-search"]])

    def test_absolute_cd_to_the_run_root_resets_the_folder(self) -> None:
        got = self.classes("cd web/src", f"cd {RUN} && grep -rn sort api/src", platform="web")
        self.assertEqual(got[1], ["other:be"])

    def test_mentions_of_other_platforms_from_the_root(self) -> None:
        self.assertEqual(self.classes("cat android/AGENTS.md ios/AGENTS.md"), [["other:android", "target"]])


class AnalyseTest(unittest.TestCase):
    def test_counts_tokens_and_violations_from_a_stream_log(self) -> None:
        events = [
            {"type": "system", "subtype": "init", "model": "m"},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Read", "input": {"file_path": f"{RUN}/ios/AGENTS.md"}},
                {"type": "tool_use", "name": "Grep", "input": {"pattern": "Note"}},
                {"type": "tool_use", "name": "Bash", "input": {"command": "cat web/src/app/page.tsx"}},
            ]}},
            {"type": "result", "num_turns": 3, "total_cost_usd": 0.1, "result": "ok",
             "usage": {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 100,
                       "output_tokens": 5}},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "run.jsonl"
            log.write_text("\n".join(json.dumps(e) for e in events) + "\n")
            report = bench.analyse(log, RUN, "ios")
        self.assertEqual((report["target"], report["other"], report["repo_wide"]), (1, 1, 1))
        self.assertEqual((report["context_tokens"], report["output_tokens"], report["turns"]), (111, 5, 3))
        self.assertEqual(len(report["violations"]), 2)


class TasksTest(unittest.TestCase):
    def test_one_task_per_kind_and_platform(self) -> None:
        got = bench.tasks(["ask", "edit"], ["ios", "be"])
        self.assertEqual([t["id"] for t in got], ["ask-ios", "edit-ios", "ask-be", "edit-be"])
        self.assertIn("API backend", got[2]["prompt"])


if __name__ == "__main__":
    unittest.main()
