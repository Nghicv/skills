from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "find_credentials.py"
SECRET = "s3cr3t-value-never-shown"  # skill-review: allow: fake test fixture


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class ScanTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_script(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        full_env = {"PATH": os.environ["PATH"], "HOME": str(self.home)}
        full_env.update(env or {})
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=full_env
        )

    def scan(self, *args: str, env: dict | None = None) -> dict:
        result = self.run_script("scan", "--root", str(self.home), "--json", *args, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(SECRET, result.stdout)
        return json.loads(result.stdout)

    def of_kind(self, report: dict, kind: str) -> list:
        return [item for item in report["items"] if item["kind"] == kind]

    def test_keystore_is_linked_to_the_env_file_that_uses_it(self) -> None:
        keystore = write(self.home / ".keystores/com.acme.app/upload.jks", "binary")
        write(
            self.home / "Workspace/app/android/fastlane/.env",
            f"ANDROID_KEYSTORE_PATH={keystore}\nANDROID_KEYSTORE_PASSWORD={SECRET}\nANDROID_KEY_ALIAS=upload\n",
        )
        report = self.scan()
        keystores = self.of_kind(report, "keystore")
        self.assertEqual([k["path"] for k in keystores], [str(keystore)])
        self.assertFalse(keystores[0]["debug"])
        self.assertEqual(
            keystores[0]["referenced_by"],
            [f"{self.home}/Workspace/app/android/fastlane/.env:ANDROID_KEYSTORE_PATH"],
        )
        env_vars = self.of_kind(report, "env-file")[0]["vars"]
        self.assertEqual(env_vars["ANDROID_KEYSTORE_PASSWORD"], "<set>")
        self.assertEqual(env_vars["ANDROID_KEY_ALIAS"], "upload")

    def test_tilde_paths_in_env_files_count_as_references(self) -> None:
        keystore = write(self.home / ".keystores/a/upload.jks", "binary")
        write(self.home / "w/x/fastlane/.env", "ANDROID_KEYSTORE_PATH=~/.keystores/a/upload.jks\n")
        report = self.scan()
        self.assertEqual(len(self.of_kind(report, "keystore")[0]["referenced_by"]), 1, keystore)

    def test_debug_keystores_and_pruned_folders_are_skipped(self) -> None:
        write(self.home / ".android/debug.keystore", "x")
        write(self.home / "w/app/node_modules/pkg/test.keystore", "x")
        write(self.home / "w/app/build/outputs/release.jks", "x")
        write(self.home / "Library/Keys/release.jks", "x")
        self.assertEqual(self.of_kind(self.scan(), "keystore"), [])

    def test_play_service_account_shows_identity_but_not_the_private_key(self) -> None:
        sa = write(
            self.home / "Downloads/pc-api-123-abc.json",
            json.dumps(
                {
                    "type": "service_account",
                    "project_id": "pc-api-123",
                    "client_email": "release@pc-api-123.iam.gserviceaccount.com",  # skill-review: allow: fake test fixture
                    "private_key": SECRET,
                }
            ),
        )
        write(self.home / "Downloads/api-config.json", json.dumps({"type": "other"}))
        accounts = self.of_kind(self.scan(), "service-account")
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0]["path"], str(sa))
        self.assertEqual(accounts[0]["client_email"], "release@pc-api-123.iam.gserviceaccount.com")  # skill-review: allow: fake test fixture
        self.assertEqual(accounts[0]["project_id"], "pc-api-123")

    def test_service_account_found_through_an_env_reference_with_any_name(self) -> None:
        sa = write(self.home / "secrets/x.json", json.dumps({"type": "service_account", "client_email": "a@b"}))
        write(self.home / "w/a/fastlane/.env", f"PLAY_JSON_KEY_PATH={sa}\n")
        self.assertEqual(len(self.of_kind(self.scan(), "service-account")), 1)

    def test_app_store_connect_key_gets_key_id_and_issuer(self) -> None:
        key = write(self.home / ".appstoreconnect/private_keys/AuthKey_ABC123XYZ9.p8", SECRET)  # skill-review: allow: fake test fixture
        write(
            self.home / "w/ios-app/ios/fastlane/.env",
            f"APP_ASC_KEY_ID=ABC123XYZ9\nAPP_ASC_ISSUER_ID=11111111-2222-3333-4444-555555555555\nAPP_ASC_KEY_PATH={key}\nMATCH_PASSWORD={SECRET}\n",  # skill-review: allow: fake test fixture
        )
        keys = self.of_kind(self.scan(), "asc-key")
        self.assertEqual(len(keys), 1)
        self.assertEqual(keys[0]["key_id"], "ABC123XYZ9")
        self.assertEqual(keys[0]["issuer_ids"], ["11111111-2222-3333-4444-555555555555"])  # skill-review: allow: fake test fixture

    def test_env_example_is_ignored_and_unrelated_vars_are_dropped(self) -> None:
        write(self.home / "w/a/.env.example", "ANDROID_KEY_ALIAS=\n")
        write(self.home / "w/b/.env", "DATABASE_URL=postgres://x\n")
        self.assertEqual(self.of_kind(self.scan(), "env-file"), [])

    def test_matchfile_url_credentials_are_redacted(self) -> None:
        write(
            self.home / "w/ios-app/fastlane/Matchfile",
            f'git_url("https://user:{SECRET}@github.com/acme/certs.git")\nstorage_mode("git")\n',  # skill-review: allow: fake test fixture
        )
        matches = self.of_kind(self.scan(), "matchfile")
        self.assertEqual(matches[0]["git_url"], "https://<redacted>@github.com/acme/certs.git")

    def test_gradle_signing_properties_link_their_keystore(self) -> None:
        keystore = write(self.home / "w/shop/android/app/keys/release.jks", "x")
        props = write(
            self.home / "w/shop/android/keystore.properties",
            f"storeFile=keys/release.jks\nstorePassword={SECRET}\nkeyAlias=release\nkeyPassword={SECRET}\n",
        )
        write(self.home / "w/shop/android/local.properties", "sdk.dir=/sdk\n")
        report = self.scan()
        configs = self.of_kind(report, "signing-config")
        self.assertEqual([c["path"] for c in configs], [str(props)])
        self.assertEqual(
            configs[0]["vars"],
            {"storeFile": "keys/release.jks", "storePassword": "<set>", "keyAlias": "release", "keyPassword": "<set>"},
        )
        self.assertEqual(self.of_kind(report, "keystore")[0]["referenced_by"], [f"{props}:storeFile"])
        self.assertTrue(keystore.exists())

    def test_appfile_json_key_file_references_the_service_account(self) -> None:
        sa = write(self.home / "w/shop/android/fastlane/play.json", json.dumps({"type": "service_account"}))
        appfile = write(
            self.home / "w/shop/android/fastlane/Appfile",
            'json_key_file("fastlane/play.json")\npackage_name("com.acme.shop")\n',
        )
        accounts = self.of_kind(self.scan(), "service-account")
        self.assertEqual(accounts[0]["path"], str(sa))
        self.assertEqual(accounts[0]["referenced_by"], [f"{appfile}:json_key_file (com.acme.shop)"])

    def test_referenced_files_outside_the_walk_are_still_reported(self) -> None:
        key = write(self.home / ".hidden-store/AuthKey_HID123.p8", "x")
        keystore = write(self.home / "Library/Keys/release.jks", "x")
        write(
            self.home / "w/a/fastlane/.env",
            f"A_ASC_KEY_PATH={key}\nA_ASC_ISSUER_ID=iss-1\nANDROID_KEYSTORE_PATH={keystore}\n",
        )
        report = self.scan()
        self.assertEqual([k["issuer_ids"] for k in self.of_kind(report, "asc-key")], [["iss-1"]])
        self.assertEqual(len(self.of_kind(report, "keystore")[0]["referenced_by"]), 1)

    def test_relative_env_paths_resolve_from_the_project_folder_too(self) -> None:
        key = write(self.home / "w/a/keys/AuthKey_REL123.p8", "x")
        write(self.home / "w/a/fastlane/.env", "A_ASC_KEY_PATH=keys/AuthKey_REL123.p8\nA_ASC_ISSUER_ID=iss-2\n")
        keys = self.of_kind(self.scan(), "asc-key")
        self.assertEqual([(k["path"], k["issuer_ids"]) for k in keys], [(str(key), ["iss-2"])])

    def test_debug_named_keystores_are_marked(self) -> None:
        write(self.home / "w/a/app-debug.jks", "x")
        self.assertTrue(self.of_kind(self.scan(), "keystore")[0]["debug"])

    def test_generic_cloud_key_ids_are_not_release_variables(self) -> None:
        write(self.home / "w/a/.env", "R2_ACCESS_KEY_ID=abc\nAWS_ACCESS_KEY_ID=abc\nSHOP_ASC_KEY_ID=K1\n")
        env = self.of_kind(self.scan(), "env-file")
        self.assertEqual(env[0]["vars"], {"SHOP_ASC_KEY_ID": "K1"})

    def test_process_environment_shows_names_not_secret_values(self) -> None:
        report = self.scan(env={"ANDROID_KEYSTORE_PASSWORD": SECRET, "CLOUDFLARE_ACCOUNT_ID": "acc1"})
        env = self.of_kind(report, "process-env")[0]["vars"]
        self.assertEqual(env, {"ANDROID_KEYSTORE_PASSWORD": "<set>", "CLOUDFLARE_ACCOUNT_ID": "acc1"})

    def test_cli_logins_come_from_config_files(self) -> None:
        write(self.home / ".config/gh/hosts.yml", "github.com:\n")
        logins = {item["tool"]: item["logged_in"] for item in self.of_kind(self.scan(), "cli-login")}
        self.assertEqual(logins, {"gh": True, "wrangler": False, "vercel": False})

    def test_kind_filter_limits_the_report(self) -> None:
        write(self.home / ".keystores/a/upload.jks", "x")
        write(self.home / "k/AuthKey_ZZZ.p8", "x")
        kinds = {item["kind"] for item in self.scan("--kind", "ios")["items"]}
        self.assertNotIn("keystore", kinds)
        self.assertIn("asc-key", kinds)

    def test_text_report_never_prints_secret_values(self) -> None:
        write(self.home / "w/a/fastlane/.env", f"ANDROID_KEYSTORE_PASSWORD={SECRET}\n")
        result = self.run_script("scan", "--root", str(self.home), env={"MATCH_PASSWORD": SECRET})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(SECRET, result.stdout)
        self.assertIn("ANDROID_KEYSTORE_PASSWORD=<set>", result.stdout)


class CopyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.src = write(
            self.root / "old/fastlane/.env",
            f'ANDROID_KEYSTORE_PASSWORD="{SECRET} x"\nexport PLAY_JSON_KEY_PATH=/k/sa.json\nEMPTY=\n',
        )
        self.repo = self.root / "new"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        write(self.repo / ".gitignore", ".env\n")
        self.dest = self.repo / "android/fastlane/.env"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def copy(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "copy", "--from", str(self.src), "--to", str(self.dest), *args],
            capture_output=True,
            text=True,
        )

    def test_copies_raw_values_without_printing_them(self) -> None:
        result = self.copy("ANDROID_KEYSTORE_PASSWORD", "PLAY_JSON_KEY_PATH")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        text = self.dest.read_text()
        self.assertIn(f'ANDROID_KEYSTORE_PASSWORD="{SECRET} x"\n', text)
        self.assertIn("PLAY_JSON_KEY_PATH=/k/sa.json\n", text)
        self.assertEqual(self.dest.stat().st_mode & 0o777, 0o600)

    def test_renames_with_source_equals_dest(self) -> None:
        result = self.copy("ANDROID_KEYSTORE_PASSWORD=ANDROID_KEY_PASSWORD")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ANDROID_KEY_PASSWORD=", self.dest.read_text())

    def test_refuses_a_destination_git_would_track(self) -> None:
        self.dest = self.repo / "android/fastlane/secrets.txt"
        result = self.copy("PLAY_JSON_KEY_PATH")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not git-ignored", result.stderr)
        self.assertFalse(self.dest.exists())

    def test_refuses_to_overwrite_a_value_without_force(self) -> None:
        write(self.dest, "KEEP=1\nPLAY_JSON_KEY_PATH=/other.json\n")
        self.assertNotEqual(self.copy("PLAY_JSON_KEY_PATH").returncode, 0)
        self.assertIn("/other.json", self.dest.read_text())
        self.assertEqual(self.copy("PLAY_JSON_KEY_PATH", "--force").returncode, 0)
        self.assertEqual(self.dest.read_text(), "KEEP=1\nPLAY_JSON_KEY_PATH=/k/sa.json\n")

    def test_fills_an_empty_placeholder_in_place(self) -> None:
        write(self.dest, "A=1\nPLAY_JSON_KEY_PATH=\nB=2\n")
        self.assertEqual(self.copy("PLAY_JSON_KEY_PATH").returncode, 0)
        self.assertEqual(self.dest.read_text(), "A=1\nPLAY_JSON_KEY_PATH=/k/sa.json\nB=2\n")

    def test_missing_or_empty_source_variable_fails(self) -> None:
        self.assertNotEqual(self.copy("NOPE").returncode, 0)
        self.assertNotEqual(self.copy("EMPTY").returncode, 0)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
