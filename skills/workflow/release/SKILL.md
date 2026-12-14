---
name: release
description: Use when shipping or setting up the release of an app, website, backend or CLI tool - iOS TestFlight / App Store (fastlane match/gym/pilot, Xcode Cloud, tester groups, dSYMs, What's New, submit for review, manual/phased/automatic release, pausing a rollout), Android Google Play (fastlane supply, AAB, creating or reusing an upload keystore, internal/closed/production track, staged rollout, halt), web production deploy on Vercel or Cloudflare, wrangler deploy and D1 migrations, rollback, a Go CLI release with goreleaser or a Homebrew tap, or setting up fastlane or a CI/CD release workflow in a new or existing repo, or a build missing from TestFlight. Triggers on "release", "/release ios", "/release android", "/release web", "/release be", "/release tool", "phát hành", "đẩy TestFlight", "lên store", "submit review", "nộp duyệt", "What's New", "dSYM", "phased release", "staged rollout", "deploy production", "rollback", "setup ci/cd release", "setup fastlane", "tạo keystore", "dùng lại key có sẵn".
---

# release

Ship a platform of a repo from a clean, pushed commit to users, with every store or production write approved by
the owner first. Works in init-project monorepos and in existing single-platform repos.

Argument: the platform type, one of `ios`, `android`, `web`, `be`, `tool`. If it is missing, infer it from the
request or the repo (one platform folder, or fastlane `platform :ios` / `:android`), otherwise ask.

## Platforms

| Type | Monorepo root | Default tag prefix | Read |
| --- | --- | --- | --- |
| `ios` | `ios/` | `ios` | `platforms/ios/README.md` |
| `android` | `android/` | `android` | `platforms/android/README.md` |
| `web` | `web/` | `web` | `platforms/web/README.md` |
| `be` | `api/` | `api` | `platforms/be/README.md` |
| `tool` | `tools/<name>/` | `<name>` | `platforms/tool/README.md` |

Read only the README of the platform you are on; it routes to the file for each step.

## Step 0: find the platform

1. Look for `<platform root>/docs/release-runbook.md` (in a single-platform repo the root is `.`). When it exists, its
   platform root, tag prefix, release mode and ids win over anything here.
2. When it does not, run the platform's `setup.md`. Setup detects:
   - **Platform root.** An init-project monorepo (root `AGENTS.md` contains `init-project:root`, or the platform
     folders above exist) uses the folder from the table. Otherwise the root is where the platform's build lives:
     the folder holding `fastlane/` (iOS/Android), `next.config.*` or `vercel.json` (web), `wrangler.toml` /
     `wrangler.jsonc` (be), `.goreleaser.yaml` (tool); usually `.`.
   - **Tag prefix.** The default from the table. Keep an existing convention when the repo already has release tags
     (`git tag --list`), and say which you picked.
   - It writes both into the runbook from `templates/release-runbook.md`.

## Two ways to release

| | Local (default) | CI (optional) |
| --- | --- | --- |
| Who runs it | the agent, on the owner's machine | `.github/workflows/release-<prefix>.yml` |
| Started by | the owner asking for a release | pushing tag `<prefix>/v<version>` |
| Secrets | gitignored `.env` in the platform root; keystores and `.p8` outside the repo, path in `.env` | GitHub Actions secrets |
| Tag afterwards | `<prefix>/local/v<version>` (`-b<build>` for ios/android), pushed | the tag that started it |

Setup asks whether to install the CI workflow; the default answer is no. PR CI never builds release artifacts: the
release workflow runs on tags only and is never added to `ci.yml`.

A GitHub Actions tag filter `*` does not match `/`, so `<prefix>/local/v1.2.3` never matches `<prefix>/v*`: a local
release can never start a CI release. Never push a `<prefix>/v*` tag after a local release of the same version.

## Gates (every platform)

- **Clean, pushed commit.** Before building, from the repo root:
  ```sh
  <this-skill-dir>/scripts/tag_local_release.sh --check --env-file <platform root>/<env file> <prefix> <version> [build]
  ```
  It refuses a dirty tree, a commit that is on no remote branch, and a version whose local tag already points at
  another commit.
- **Every store/console/production write prints a plan first.** Lanes and commands that write take `apply:true`
  (fastlane) or are run only after the plan was shown. Show the plan, get an explicit yes from the owner, then run
  the write. Uploading a test build (TestFlight, Play internal track, a preview deployment, a snapshot) is the
  release itself: run it only when the owner asked for a release.
- **Rollout is chosen explicitly every time.** iOS `release:manual|phased|auto`; Play track and rollout fraction;
  web/be production now or staged. Never rely on what the store kept from the previous release. If the owner did not
  say, ask.
- **Report state from the source** (App Store Connect, Play, Vercel, Cloudflare, GitHub release), not from what a
  command logged.

## After a successful local release

```sh
<this-skill-dir>/scripts/tag_local_release.sh --env-file <platform root>/<env file> <prefix> <version> [build]
```

It tags `HEAD` as `<prefix>/local/v<version>[-b<build>]` and pushes the tag. It does nothing when `RELEASE_TAG=false`
is set in the environment or in the env file. Run it once the build is on the store (TestFlight, Play internal) or
production deploy succeeded, not before. Exception: a tool's GitHub release needs its tag on the remote, so there the
tag comes right before publishing (`platforms/tool/README.md`).

## Secrets

- Never committed: `*.jks`, `*.keystore`, `*.p8`, `*.p12`, service-account JSON, `.env`, `.dev.vars`. init-project's
  root `.gitignore` already lists them; in another repo check `.gitignore` before writing any of them and add what is
  missing.
- Setup writes a `.env.example` with every variable name and no values.
- Values never go into chat, commits, workflow files or the runbook. The runbook lists secret names only.

## Credentials already on this machine

Before asking the owner to create an API key, keystore, service account or login, look for one they already have:
`python3 <this-skill-dir>/scripts/find_credentials.py scan --kind <android|ios|cloud>`. It prints paths and ids,
never secret values. `references/credentials.md` says what may be reused across apps and how to copy a password
into a new env file without reading it. New Android apps get a new upload keystore
(`platforms/android/scripts/create_upload_keystore.sh`).

## Boundary with the `aso` skill (unchanged)

| `release` owns | `aso` owns |
| --- | --- |
| version, build number / version code, binary, signing | title, subtitle, keywords, descriptions, promo text |
| TestFlight, Play testing tracks, dSYMs, mapping files | screenshots, store listing experiments, PPO |
| What's New / Play release notes | metadata validation, rank measurement, `push_metadata` |
| submit, release type, rollout, halt | prices per country |

A release never uploads store metadata or screenshots. When the version ships new metadata, `aso`'s checks are a
preflight gate; once the version is live, hand over to `aso`.

## Common mistakes

- Releasing from a dirty or unpushed tree → the shipped build matches no commit. Run the `--check` first.
- Pushing `<prefix>/v<version>` by hand after a local release → CI ships the same version a second time.
- Relying on the store's last rollout setting → a build reaches everyone without QC.
- Putting a keystore, `.p8` or service-account JSON under the repo "just for now" → it ends up in git.
- Adding a release build to PR CI → slow PRs and secrets exposed to pull requests.
