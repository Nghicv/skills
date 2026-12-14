# Android release setup

Run once per app. In a repo that already has a Play Fastfile, do steps 1, 4 and 6 and map its lanes in the runbook.

```bash
S="$(ls -d ~/.claude/skills/release ~/.agents/skills/release 2>/dev/null | head -1)"
```

## 1. Find the platform root and tag prefix

- Monorepo (root `AGENTS.md` contains `init-project:root`, or `android/` holds `settings.gradle(.kts)`): root
  `android`.
- Otherwise the folder holding `settings.gradle(.kts)` and `gradlew` (usually `.`).
- Tag prefix `android` unless the repo already tags Android releases another way; ask before changing it.

## 2. fastlane

From the platform root:

1. `cp $S/platforms/android/templates/Gemfile .` (skip if a Gemfile exists; add `gem "fastlane"`), `bundle install`,
   commit `Gemfile.lock`.
2. `mkdir -p fastlane && cp $S/platforms/android/templates/{Fastfile,Appfile,.env.example} fastlane/`.
3. Fill `ANDROID` in the Fastfile and `package_name` in the Appfile:
   - `package_name`: the release `applicationId`.
   - `gradle_dir`: the Gradle root relative to the platform root (`.` normally).
   - `module`, `flavor`: the app module and the flavor that ships (`""` when there are none).
   - `version_code_property` / `version_name_property`: see step 3, or `nil` to keep versions in the build file.
4. `.gitignore` covers `fastlane/.env`, `*.jks`, `*.keystore`, `service-account*.json`, `**/fastlane/report.xml`,
   `**/fastlane/README.md`, `vendor/bundle/`, `.bundle/` (fastlane and `bundler-cache` write them; the release refuses an
   untracked file).

## 3. Versions

Recommended (and what a new app gets): the lane computes `versionCode` as the highest on any Play track + 1 and takes
`versionName` from `version_name:`. The app module reads both from Gradle properties:

```kotlin
defaultConfig {
    versionCode = providers.gradleProperty("releaseVersionCode").map(String::toInt).getOrElse(1)
    versionName = providers.gradleProperty("releaseVersionName").getOrElse("0.0.0-dev")
}
```

For an existing app that bumps versions in the build file, set both properties to `nil` in `ANDROID`; the lane then
builds whatever the commit says, and Play rejects a version code it already has.

## 4. Secrets and signing

Play App Signing must be on (Play Console → Test and release → App integrity). The repo only has the upload key.

`fastlane/.env` (gitignored):

| Variable | What |
| --- | --- |
| `PLAY_JSON_KEY_PATH` | service-account JSON, stored outside the repo |
| `ANDROID_KEYSTORE_PATH` | upload keystore (`.jks`), outside the repo |
| `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` | upload key credentials |
| `RELEASE_TAG` | optional; `false` turns off the local release tag |

Look for credentials the owner already has first (`$S/references/credentials.md`):
`python3 $S/scripts/find_credentials.py scan --kind android`.

### Upload keystore

- **App already on Play:** use its current upload keystore. Find it with the scan (`keystore` and `signing-config`
  items) and check its fingerprint against Play Console → App integrity → Upload key certificate. Copy the passwords
  with `find_credentials.py copy`, never by reading them.
- **New app:** create a keystore for it:

  ```sh
  $S/platforms/android/scripts/create_upload_keystore.sh <applicationId> --env-file fastlane/.env
  ```

  It writes `~/.keystores/<applicationId>/upload.jks` (PKCS12, RSA 4096, alias `upload`, valid 10000 days) with a
  random 32-character password, plus `credentials.env` (mode 600) and `upload_certificate.pem` in the same folder,
  and fills the four `ANDROID_KEY*` variables in the env file. It refuses to overwrite a keystore, to write an env
  file that git would track, and to replace signing values an env file already has. It prints the SHA-1 and SHA-256
  fingerprints (Firebase, Google Sign-In and API key restrictions need them) and never the password. `--dir`,
  `--alias` and `--dname` override the defaults.

  Tell the owner to back up `upload.jks` and `credentials.env` together (password manager or encrypted backup). With
  Play App Signing, a lost upload key can be replaced: Play Console → App integrity → request upload key reset, with
  the new key's `upload_certificate.pem`.

When `ANDROID_KEYSTORE_PATH` is set, the lane signs through the `android.injected.signing.*` Gradle properties (the
ones Android Studio uses), so the build file needs no signing config. If the app already has a release
`signingConfig` that reads its own variables, leave `ANDROID_KEYSTORE_PATH` empty and keep it.

Service account: reuse one the scan found when its email is already invited in this Play developer account; the
owner then only grants it access to the new app. Otherwise: Google Cloud project → service account → JSON key; Play Console → Users and permissions → invite
the service account email with release permissions for this app. These are owner steps; list them, do not do them.

## 5. First upload

A new app's first AAB must be uploaded once in Play Console (or with `internal draft:true`) before the API accepts
completed releases; until the app is published, releases stay drafts.

## 6. Runbook

Write `<platform root>/docs/release-runbook.md` from `$S/templates/release-runbook.md`: platform root, tag prefix,
env file `fastlane/.env`, CI workflow (or "none"), package name, closed-testing track names (`alpha` is "Closed
testing" by default; custom closed tracks use their own name), version scheme, quirks.

## 7. CI release (optional, ask the owner; default no)

1. `cp $S/platforms/android/templates/release-android.yml .github/workflows/release-<prefix>.yml`, replace
   `__TAG_PREFIX__` and `__PLATFORM_ROOT__`.
2. GitHub secrets: `PLAY_SERVICE_ACCOUNT_JSON` (JSON content), `ANDROID_KEYSTORE_BASE64` (`base64 -i upload.jks`),
   `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`.
3. Pushing `android/v1.2.3` builds with `version_name:1.2.3` and uploads to internal. Promotion and rollout stay local
   and approval-gated.

## 8. Verify

- `bundle exec fastlane lanes` lists the android lanes; `bundle exec fastlane android status` reads the tracks.
- `bundle exec fastlane android internal version_name:<x.y.z> upload:false` builds a signed AAB
  (`jarsigner -verify -verbose <aab> | tail -3` or `keytool -printcert -jarfile <aab>` shows the upload certificate).
