# iOS release setup

Run once per app, from an init-project monorepo (`ios/`) or an existing app repo. An app that already has
`fastlane/Releasefile` from `ios-release` needs only steps 1 and 4 (runbook); its lanes stay as they are.

```bash
S="$(ls -d ~/.claude/skills/release ~/.agents/skills/release 2>/dev/null | head -1)"
```

## 1. Find the platform root and tag prefix

- Monorepo (root `AGENTS.md` contains `init-project:root`, or an `ios/` folder holds the Xcode project): root `ios`.
- Otherwise the folder that holds the `.xcodeproj` / `.xcworkspace` and `fastlane/` (usually `.`).
- Tag prefix `ios` unless the repo already tags iOS releases another way (`git tag --list`); ask before changing it.

## 2. fastlane and signing

Follow `references/setup-new-app.md` inside the platform root (`$S/platforms/ios/templates/...`). In a monorepo:

- `Gemfile`, `fastlane/` and `build/` live under `ios/`; `RELEASE_ROOT` in the Releasefile is the folder above
  `fastlane/`, so the paths in `RELEASE` stay relative to `ios/`.
- The init-project iOS template uses XcodeGen. If `project.pbxproj` is generated and not tracked, `new_version`
  cannot bump it: set `MARKETING_VERSION` in `project.yml`, regenerate, commit, and use `new_version` only for its
  App Store Connect half. Tell the owner when this applies.
- Xcode Cloud looks for `ci_scripts/` next to the project; in `ci_post_xcodebuild.sh` the Pods path becomes
  `$CI_PRIMARY_REPOSITORY_PATH/ios/Pods/...`.

## 3. Secrets

Before asking the owner for a new API key or match repo, run `python3 $S/scripts/find_credentials.py scan --kind ios`
and follow `$S/references/credentials.md`: an API key and a match repo of the same team serve every app of that team.

`<platform root>/fastlane/.env` (gitignored), listed without values in `fastlane/.env.example`:

| Variable | What |
| --- | --- |
| `<KEY_ENV>_KEY_ID`, `<KEY_ENV>_ISSUER_ID` | App Store Connect API key (`RELEASE[:key_env]` is the prefix) |
| `<KEY_ENV>_KEY_PATH` | path of the `.p8`, outside the repo (e.g. `~/.appstoreconnect/AuthKey_<id>.p8`) |
| `MATCH_PASSWORD` | passphrase of the match repo |
| `RELEASE_TAG` | optional; `false` turns off the local release tag |

Check that `.gitignore` covers `fastlane/.env`, `*.p8`, `*.p12`, `build/`, `**/fastlane/report.xml`,
`**/fastlane/README.md`, `vendor/bundle/`, `.bundle/`.

## 4. Runbook

Write `<platform root>/docs/release-runbook.md` from `$S/templates/release-runbook.md`: platform root, tag prefix,
env file `fastlane/.env`, CI workflow (or "none"), internal group names and ids, Xcode Cloud workflow name, quirks.
Point the repo's `AGENTS.md` (or the platform `AGENTS.md`) at it.

## 5. CI release (optional, ask the owner; default no)

Only for a self-hosted macOS runner with Xcode, Ruby + Bundler and SSH access to the match repo (GitHub-hosted macOS
runners work too, but are not what this template targets). Local release stays the default either way.

1. Copy `$S/platforms/ios/templates/release-ios.yml` to `.github/workflows/release-<prefix>.yml` and replace
   `__TAG_PREFIX__`, `__PLATFORM_ROOT__` (`ios` or `.`), `__XCODEPROJ__` (`RELEASE[:project]`), `__ASC_KEY_ENV__`
   (`RELEASE[:key_env]`).
2. GitHub secrets: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` (the `.p8` content), `MATCH_PASSWORD`,
   `MATCH_KEYCHAIN_PASSWORD` (login keychain password of the runner user, so match can import the certificate).
3. The runner needs labels `self-hosted` and `macOS`. Never use a self-hosted runner on a public repo.
4. Release: commit, bump `MARKETING_VERSION`, push, then `git tag ios/v<version> && git push origin ios/v<version>`.
   The workflow checks the tag against `MARKETING_VERSION` and runs `fastlane ios beta`. Everything after TestFlight
   (`whats_new`, `submit`, `release_version`) stays local and approval-gated.

## 6. Verify

- `bundle exec fastlane lanes` loads, `bundle exec fastlane ios release_status` prints the app.
- `bundle exec fastlane ios beta upload:false` builds and signs.
- A CI workflow file parses: `ruby -ryaml -e 'YAML.load_file(ARGV[0])' .github/workflows/release-<prefix>.yml`.
