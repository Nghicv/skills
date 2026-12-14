from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "platforms/android/scripts/create_upload_keystore.sh"
VARS = ("ANDROID_KEYSTORE_PATH", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS", "ANDROID_KEY_PASSWORD")


def read_env(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        match = re.match(r"^([A-Z_]+)=(.*)$", line)
        if match:
            out[match.group(1)] = match.group(2)
    return out


@unittest.skipUnless(shutil.which("keytool") and shutil.which("openssl"), "keytool and openssl needed")
class CreateUploadKeystoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        (self.repo / ".gitignore").write_text(".env\n")
        self.env_file = self.repo / "android/fastlane/.env"
        self.dir = self.root / "keys/com.acme.app"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def create(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        env = {**os.environ, "HOME": str(self.root)}
        return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=cwd)

    def test_creates_keystore_and_writes_env_without_printing_the_password(self) -> None:
        self.env_file.parent.mkdir(parents=True)
        self.env_file.write_text("PLAY_JSON_KEY_PATH=/k.json\nANDROID_KEYSTORE_PATH=\n")
        result = self.create("com.acme.app", "--dir", str(self.dir), "--env-file", str(self.env_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        values = read_env(self.env_file)
        self.assertEqual(values["PLAY_JSON_KEY_PATH"], "/k.json")
        self.assertEqual(values["ANDROID_KEYSTORE_PATH"], str(self.dir / "upload.jks"))
        self.assertEqual(values["ANDROID_KEY_ALIAS"], "upload")
        password = values["ANDROID_KEYSTORE_PASSWORD"]  # skill-review: allow: fake test fixture
        self.assertGreaterEqual(len(password), 24)
        self.assertEqual(values["ANDROID_KEY_PASSWORD"], password)
        self.assertNotIn(password, result.stdout + result.stderr)
        self.assertIn("SHA-256", result.stdout)
        keystore = self.dir / "upload.jks"
        self.assertEqual(keystore.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.dir.stat().st_mode & 0o777, 0o700)
        self.assertEqual(read_env(self.dir / "credentials.env"), {k: values[k] for k in VARS})
        self.assertTrue((self.dir / "upload_certificate.pem").read_text().startswith("-----BEGIN CERTIFICATE-----"))
        listing = subprocess.run(
            ["keytool", "-list", "-keystore", str(keystore), "-storepass", password, "-alias", "upload"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(listing.returncode, 0, listing.stdout + listing.stderr)

    def test_relative_paths_are_taken_from_the_current_folder(self) -> None:
        result = self.create("com.acme.app", "--dir", "../keys/rel", "--env-file", "android/fastlane/.env", cwd=self.repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(read_env(self.env_file)["ANDROID_KEYSTORE_PATH"], str(self.root / "keys/rel/upload.jks"))

    def test_default_directory_is_under_home(self) -> None:
        result = self.create("com.acme.app")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / ".keystores/com.acme.app/upload.jks").is_file())

    def test_refuses_to_overwrite_an_existing_keystore(self) -> None:
        self.dir.mkdir(parents=True)
        (self.dir / "upload.jks").write_text("old")
        result = self.create("com.acme.app", "--dir", str(self.dir))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.dir / "upload.jks").read_text(), "old")

    def test_refuses_an_env_file_git_would_track(self) -> None:
        tracked = self.repo / "android/keystore.properties"
        result = self.create("com.acme.app", "--dir", str(self.dir), "--env-file", str(tracked))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not git-ignored", result.stderr)
        self.assertFalse((self.dir / "upload.jks").exists())

    def test_refuses_an_env_file_that_already_has_signing_values(self) -> None:
        self.env_file.parent.mkdir(parents=True)
        self.env_file.write_text("ANDROID_KEYSTORE_PATH=/old/upload.jks\n")
        result = self.create("com.acme.app", "--dir", str(self.dir), "--env-file", str(self.env_file))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already", result.stderr)
        self.assertFalse((self.dir / "upload.jks").exists())

    def test_rejects_an_invalid_application_id(self) -> None:
        result = self.create("not an id", "--dir", str(self.dir))
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.dir.exists())


if __name__ == "__main__":
    unittest.main()
