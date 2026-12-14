# Android: build, tracks, rollout

## Preflight

- `bundle exec fastlane android status`: every track's releases, statuses, rollout, and the next version code.
- Version name decided with the owner; release notes in `fastlane/metadata/android/<locale>/changelogs/default.txt`
  (or `<versionCode>.txt`), max 500 characters per locale, shown to the owner before upload.
- Clean, pushed commit: the router's `tag_local_release.sh --check`.
- If the version ships new store text or graphics, `aso`'s checks are a gate (router).

## Build and internal track

```bash
bundle exec fastlane android internal version_name:1.4.0               # build, upload to internal
bundle exec fastlane android internal version_name:1.4.0 upload:false  # build and sign only
```

1. Refuses a dirty tree.
2. Version code = highest on any Play track + 1 (unless `version_code:` or the build file sets it).
3. `gradle :<module>:bundle<Flavor>Release`, signed with the upload key from `.env`.
4. Uploads the AAB with its R8 `mapping.txt` (Play deobfuscates crashes in Android vitals) and the release notes,
   never listing text or graphics.
5. Prints the internal track's releases from the API.

Crashlytics: when the Firebase Crashlytics Gradle plugin is applied, the release build itself uploads the mapping
file (task `uploadCrashlyticsMappingFile<Variant>` in the build log). If the log does not show it, check
`mappingFileUploadEnabled` in the app's `firebaseCrashlytics` block. NDK symbols need
`uploadCrashlyticsSymbolFile<Variant>` run after the build.

Internal testers get the build within minutes, without review. Tell the owner the version code and wait for QC.

## Promote

```bash
bundle exec fastlane android promote from:internal to:beta version_code:57                         # plan
bundle exec fastlane android promote from:internal to:production version_code:57 rollout:0.1 apply:true
```

- `to:production` needs an explicit `rollout:`. Recommend a staged start (`0.05`–`0.2`); `rollout:1` sends it to
  everyone once Google approves it.
- Promote the exact version code QC tested, never a rebuild.
- Production and closed-testing releases go through Google review (hours to days); `status` shows them as
  `inProgress`/`completed` once committed, while review state is visible only in Play Console.

## Staged rollout

```bash
bundle exec fastlane android rollout track:production rollout:0.5 apply:true   # widen
bundle exec fastlane android rollout track:production rollout:1 apply:true     # complete
bundle exec fastlane android halt track:production apply:true                  # stop new installs
bundle exec fastlane android resume track:production rollout:0.2 apply:true
```

Halting stops new users from getting the update; users who already have it keep it. A shipped version code cannot be
pulled back: fix forward with a higher version code through the same flow.

## What to watch (first 48 h)

Android vitals (crash and ANR rate against the previous release), Crashlytics crash-free users, reviews. Widen the
rollout only on the owner's word.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Version code N has already been used` | code taken on some track, or the build file is behind | let the lane compute it, or bump the build file |
| `Only releases with status draft may be created on draft app` | app never published | `internal draft:true`, publish the first release in Play Console |
| `The caller does not have permission` | service account not invited, or lacks release rights for this app | Play Console → Users and permissions |
| `APK signed with the wrong key` / upload key mismatch | built with another keystore | use the registered upload key; key reset is a Play Console request |
| `Unable to find the requested release on track` | `rollout` on a track whose release is completed or halted | `status`; `resume` for halted |
| `More than one release found in this track` | several releases on the track | pass `version_code:` |
| Build unsigned or debug-signed | `ANDROID_KEYSTORE_PATH` empty and no release `signingConfig` | set it in `fastlane/.env` |
| Crashes obfuscated in Play | no `mapping.txt` reached Play | check minify is on and the build produced `mapping.txt`; upload it for that version code in Play Console → App bundle explorer |
