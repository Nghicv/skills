from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import SCRIPTS, write


def binary_installed(binary: str, repo: Path, cwd: Path) -> int:
    script = f'source "{SCRIPTS / "smoke.sh"}" && binary_installed "$1" "$2"'
    return subprocess.run(["bash", "-c", script, "smoke", binary, str(repo)], cwd=cwd, capture_output=True).returncode


class SmokeBinaryTest(unittest.TestCase):
    def test_repo_relative_binary_counts_as_installed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            write(repo, "web/node_modules/.bin/biome", "")
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            self.assertEqual(binary_installed("web/node_modules/.bin/biome", repo, elsewhere), 0)

    def test_missing_binary_is_not_installed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotEqual(binary_installed("web/node_modules/.bin/biome", Path(tmp), Path(tmp)), 0)
            self.assertNotEqual(binary_installed("no-such-linter-xyz", Path(tmp), Path(tmp)), 0)

    def test_binary_on_path_is_installed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(binary_installed("sh", Path(tmp), Path(tmp)), 0)


if __name__ == "__main__":
    unittest.main()
