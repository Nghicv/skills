# Android release

Ship an AAB from a commit to Google Play: internal track for QC, then closed testing and production with a staged
rollout that can be halted. Play App Signing is assumed: the repo signs with the upload key, Google re-signs.

## Where each step lives

Lanes are in `<platform root>/fastlane/Fastfile` (template `templates/Fastfile`). Run `bundle exec fastlane android
<lane>` from the platform root (`android/` in an init-project monorepo, usually `.` in an app repo).

| Situation | Read |
| --- | --- |
| No `fastlane/` yet, no runbook, or CI wanted | `setup.md` |
| Create an upload keystore, or reuse keys from another project | `setup.md` → "Secrets and signing" |
| Build, internal track, promote, staged rollout, halt, release notes | `release.md` |
| Something failed | `release.md` → "Troubleshooting" |

An existing Fastfile that already ships to Play keeps its own lanes: map them to the steps in `release.md` and record
the mapping in the runbook instead of replacing them.

## Flow

```
status → internal version_name:x.y.z → local tag → QC (internal testers) → promote to:beta|production rollout:… → rollout … → rollout:1
```

## Lanes

| Lane | Writes to Play | Gate |
| --- | --- | --- |
| `status` | no | – |
| `build_aab version_name:x.y.z` | no | clean tree |
| `internal version_name:x.y.z [draft:true] [upload:false]` | uploads to internal | run only when asked to release |
| `promote from: to: version_code: rollout:` | yes | plan, then `apply:true` |
| `rollout track: rollout:` | yes | plan, then `apply:true` |
| `halt track:` / `resume track: rollout:` | yes | plan, then `apply:true` |

`rollout` is a fraction: `0.1` is 10%, `1` is everyone. Promotion to production has no default rollout; ask the owner.

## After a successful internal upload

```sh
<release-skill-dir>/scripts/tag_local_release.sh --env-file <platform root>/fastlane/.env android <version> <version code>
```

The `internal` lane prints the version code it uploaded. Use the tag prefix from the runbook if it is not `android`.

## Boundary with `aso`

Release notes per version (`fastlane/metadata/android/<locale>/changelogs/<versionCode>.txt` or `default.txt`) belong
to the release. Title, short and full description, graphics and screenshots belong to `aso`; every lane here skips
them.
