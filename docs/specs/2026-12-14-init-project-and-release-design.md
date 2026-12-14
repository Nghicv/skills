# init-project and release skills — design

Date: 2026-12-14. Status: draft for owner approval.

## 1. Intent

The owner builds many small products, each as a per-product monorepo (`android/`, `ios/`, `web/`, `api/`, `tools/`),
and most code in them is written by coding agents (Claude Code and Codex). A scan of the 21 largest repos on the
machine showed the same drift everywhere once agents had written for a while: god files of 1–3k lines, layers that
import upward (a `data/` layer importing `screen.*`), ViewModels holding DAOs and `Context`, CI that builds but
never tests, signing keys committed to git, narrating comments. The few repos that stayed clean had the same things in common: an explicit module/layer
graph enforced by tooling, short imperative agent rules, fast lint in hooks and CI, and one complete example to copy.

`init-project` makes every new platform start that way, and keeps it that way when agents add code later.
`release` makes the same repo ready to ship, and stays usable on its own for repos that already exist.

## 2. Goals, non-goals, anti-goals

Goals
- `init-project <android|ios|web|be|tool>` run inside a product monorepo produces a platform folder that builds,
  passes lint and tests, and contains one complete example feature through every layer.
- First run in a repo also creates the shared root: agent rules, hooks for both harnesses, lefthook, one CI workflow.
  Later runs add a platform and merge into the root files without overwriting owner edits.
- Each platform carries its own `AGENTS.md` and docs (`ARCHITECTURE.md`, `CODING_CONVENTION.md`, `TESTING.md`,
  `ADDING_A_FEATURE.md`) that an agent can follow without reading anything else.
- Objective rules (format, lint, size limits, layer/module boundaries, tests) are enforced mechanically at three
  layers: agent hooks, git hooks, CI.
- Comments follow pstack's model (section 8): judged by a fresh reviewer, not blocked by a regex.
- PR CI runs lint and unit tests only, on Ubuntu, and only for platforms the PR touched.
- `release` covers iOS, Android, web, backend and tool releases, and its setup step is what `init-project` calls.

Non-goals
- Retrofitting existing repos to the new structure. A later skill can reuse these docs.
- Kotlin Multiplatform, Flutter, React Native, Node servers other than Hono. One stack per platform type.
- A single shared monorepo for all products.

Anti-goals (failure even if it works)
- Generated repos that agents still drift in because the rules live only in prose.
- Hooks so slow or noisy that the owner turns them off.
- Templates that rot: a skill that generates code which no longer builds with current tools.
- Any secret, keystore or service-account file written into git.

## 3. Decisions taken with the owner

| Topic | Decision | Rejected and why |
|---|---|---|
| Repo shape | One monorepo per product; first `init-project` run creates the root, later runs add platforms | One monorepo for all products: CI and access get tangled, unlike every existing repo |
| What is generated | Runnable skeleton plus one complete example feature per platform | Docs and empty folders only: agents drift from the very first feature |
| Skill structure | One skill with `platforms/<type>/` subfolders, for both `init-project` and `release` | Nested `SKILL.md`: harnesses and `validate.sh` only discover `skills/<domain>/<name>/SKILL.md`; a Codex plugin would pick nested ones up as duplicate skills. Separate per-platform release skills: owner prefers one entry point |
| PR CI scope | Lint, typecheck, unit tests. No APK/IPA/production builds. Ubuntu only | Building on PR: slow, expensive, needs macOS for iOS |
| Comments | pstack model: soft rule, non-blocking hook hint, fresh-eyes reviewer before PR, constraints encoded as code | Hard regex/AST block: misfires, and removes the "comment = refactor signal" feedback |
| Comment review trigger | Required step before opening a PR, written in `AGENTS.md`; hook hints in the meantime | Auto-review in a Stop hook: token and time cost on every turn |

## 4. Skills to build in this repo

```
skills/workflow/init-project/
  SKILL.md                      router: flow, gates, "for platform X read platforms/X/"
  references/root.md            what the repo root gets, merge rules for existing root files
  references/comments.md        the comment policy (section 8), source for generated docs
  scripts/init.py               deterministic copier: template tree + token substitution + root merge
  scripts/smoke.sh              generate every platform into a temp dir and run its lint+test (template CI)
  templates/root/               AGENTS.md, CLAUDE.md, .claude/, .codex/, .agents/, lefthook.yml, ci.yml, tools/agent-hooks/
  templates/android/  templates/ios/  templates/web/  templates/be/  templates/tool/
  platforms/<type>/README.md    per-platform steps the agent follows (ids to ask, post-generation checks)

skills/workflow/release/
  SKILL.md                      router: shared gates, tag conventions, "for platform X read platforms/X/"
  platforms/ios/                today's ios-release, moved: references/*.md, templates/Releasefile, Matchfile, scripts/asc.py
  platforms/android/            setup.md, build.md, tracks-rollout.md, troubleshooting.md, templates/Fastfile, release.yml
  platforms/web/                setup.md, deploy.md (Vercel or Cloudflare), templates/release.yml
  platforms/be/                 setup.md, deploy.md (wrangler, D1 migrations, rollback), templates/release.yml
  platforms/tool/               setup.md, templates/.goreleaser.yaml, release.yml
```

- `skills/ios/ios-release` moves to `deprecated/ios-release` (repo rule). `aso` and any README/skill that names
  `ios-release` are updated to `release`.
- Both skills are harness-neutral (no `.claude-only`).
- `init-project`'s last step for a platform is "read `release/platforms/<type>/setup.md` and do it", so CD setup has a
  single source.
- Templates are files on disk copied by `init.py`, never inlined in Markdown, so `smoke.sh` can test exactly what
  gets generated.

## 5. Generated monorepo

```
<product>/
  AGENTS.md                     repo map, global rules, commands, PR checklist (< 150 lines)
  CLAUDE.md                     "@AGENTS.md" plus Claude-only notes
  .claude/settings.json         hooks (section 9)
  .claude/rules/<type>.md       one per platform, `paths: ["<type-dir>/**"]`, points at that platform's docs
  .claude/agents/comment-reviewer.md
  .claude/skills/no-comments -> ../../.agents/skills/no-comments
  .codex/hooks.json             same scripts as Claude's hooks
  .codex/agents/comment-reviewer.toml
  .agents/skills/no-comments/SKILL.md
  tools/agent-hooks/            post-edit.sh, stop.sh, comment-hint.py, lib (shared by Claude, Codex, lefthook)
  lefthook.yml
  .github/workflows/ci.yml      one workflow, changes job + per-platform jobs + ci-ok
  .github/workflows/release-<type>.yml   written by release setup
  docs/adr/0001-record-architecture-decisions.md
  .gitignore                    root ignores incl. *.jks, *.keystore, *.p8, *.p12, service-account*.json, .env
  android/ ios/ web/ api/ tools/<name>/   each with AGENTS.md and docs/
```

Platform folder names: `android`, `ios`, `web`, `api` (type `be`), `tools/<name>` (type `tool`, several allowed).
JS workspaces (`web`, `api`, `packages/shared`) share a root `pnpm-workspace.yaml` created when the first JS
platform is added.

## 6. Platform architectures

Versions below were checked on 2026-12-14. Each template pins them in one place (catalog, `package.json`,
`go.mod`, `Package.swift`), and `smoke.sh` is what proves a pin set works. Upgrading pins is a skill edit, not an
`init-project` option.

Common to all platforms
- Organised by feature. A feature never imports another feature's internals; shared code lives in core/shared.
- Dependencies point one way: UI → state holder → domain/use case → repository → data source.
- Constructor injection, one composition root, no service locators or `shared` singletons.
- Size limits enforced by lint: file 400 lines, function 60 lines, 7 parameters. (god files of several thousand
  lines are the failure this prevents.)
- Tests named for behaviour, fakes over mocks, shared test fixtures in a testing module.
- Example feature: **notes** (list, create, delete; local persistence; remote sync stub). Same domain on every
  platform so cross-platform docs read the same.

### android
- Kotlin 2.5, AGP 9.5, Compose BOM (latest stable at build time), Hilt (androidx.hilt 1.4), Navigation 3,
  Room, Ktor or Retrofit for network (builder's call; one of them), kotlinx.serialization.
- Modules: `app`, `core:{model,common,data,database,network,designsystem,ui,testing}`,
  `feature:notes:{api,impl}` (NiA's api/impl split: `api` holds navigation keys only).
- `build-logic/convention` plugins (application, library, compose, feature, hilt, room, test), version catalog.
- Enforcement: `com.jraska.module.graph.assertion` rules (feature impl → other features' api only; api → nothing <!-- skill-review: allow: public Gradle plugin id -->
  feature; core → never feature/app; `maxHeight`) wired into `check`. Konsist architecture tests for class rules
  (ViewModel only in `feature/*/impl`, no `android.content.Context` in data/domain, no DAO outside `core:data`);
  Konsist is 1.0-beta, drop it if it fails on Kotlin 2.5.
- Lint: ktlint 2.x via Spotless; detekt CLI without type resolution (size and complexity rules). AGP Android Lint runs
  in lefthook pre-push only.
- Tests: JVM unit tests, Turbine, Roborazzi screenshot tests on the example screen.
- PR CI: ktlint, detekt, `assertModuleGraph`, `testDebugUnitTest` with `gradle/actions/setup-gradle`.

### ios
- Swift 6.4, strict concurrency, SwiftUI with `@Observable`, iOS 18 minimum (builder may raise), XcodeGen
  `project.yml` (Xcode's new JSON project format is not yet supported by fastlane; revisit later).
- Organised by feature (owner decision 2026-12-14, replacing a role-based split). Local SPM packages:
  - `ios/Packages/Core`: `AppError`, `Loadable`, the `ViewModel` protocol, `DateProvider`, `IdentifierProvider`;
    target `CoreTesting` for shared fakes. Foundation and Observation only.
  - `ios/Packages/DesignSystem`: theme and shared SwiftUI views (`LoadableView`, `ErrorStateView`).
  - `ios/Packages/Features/<Feature>/` one package per feature with targets `<Feature>Interface` (models, repository
    protocol, route), `<Feature>` (view model + data implementation, no SwiftUI), `<Feature>UI` (Apple only),
    `<Feature>Testing` (in-memory fakes), tests `<Feature>Tests` (Linux) and `<Feature>UITests` (Apple).
    `<Feature>UI` and its tests are added to the manifest inside `#if canImport(SwiftUI)`; if that does not hold on
    Linux CI, switch to an env var as isowords does (`TEST_SERVER`). Unverified on real Linux as of 2026-12-14.
  - App target: composition root (`AppComposition.swift`), root view and navigation only; the only place that wires
    features together.
- Rules: a feature depends only on Core, DesignSystem and other features' `*Interface`; SwiftLint bans
  SwiftUI/UIKit/SwiftData/Combine imports in Core, Interface and logic targets; `static let shared` banned.
- View models: `@MainActor @Observable final class` conforming to the `ViewModel` protocol (`state`, `send(_:)`), no
  base class. No separate use-case layer; add a use case only when logic spans repositories or two view models
  (owner accepted 2026-12-14, same as Android).
- Persistence in the example: `NotesRepository` protocol in `NotesInterface`, `FileNotesRepository` actor (JSON file)
  in `Notes`.
- Lint: SwiftLint (Linux binary/Docker) with size rules; swift-format.
- Tests: Swift Testing. PR CI runs `swift test` for the Linux-safe targets in the `swift:6.4-noble` container.
  App/UI tests run in lefthook pre-push on the owner's Mac.

### web
- Next.js 16.5, React 19.3, TypeScript strict + `noUncheckedIndexedAccess` (pin TS 6.0.x: typescript-eslint does not
  support 7 yet), TanStack Query for client state only, Zod.
- `src/app/` routes are thin; `src/features/<x>/{api,components,hooks,model,index.ts}`; `src/shared/{ui,lib}`.
  Server components by default; server actions only for writes, validating with Zod.
- Biome for format and general lint. A small ESLint config only for `eslint-plugin-boundaries` (features import
  each other only via `index.ts`, shared never imports features), `max-lines`, `ban-ts-comment`
  (`ts-expect-error` with description only) and `eslint-comments/require-description`.
- Tests: Vitest + Testing Library next to the code; Playwright e2e exists but is not in PR CI.
- PR CI: Biome, ESLint, `tsc --noEmit`, Vitest.

### be (`api/`)
- Hono 4.13 on Cloudflare Workers (Hono 5 shipped 2026-12-08 with experimental `defineHandler`; revisit when it is
  stable), D1 + Drizzle 0.45 stable, drizzle-kit migrations applied with wrangler, Zod 4 schemas in
  `packages/shared`, created by whichever of web/be is added first (so adding the other later moves nothing).
- `src/modules/<x>/{routes.ts,service.ts,repository.ts,schema.ts,<x>.test.ts}`; `src/app.ts` composes routes and
  exports `AppType` for Hono RPC; middleware for request id, errors, auth stub.
- Rules: routes do validation and HTTP only; services are pure functions over a repository interface; Drizzle only in
  `repository.ts` (ESLint boundaries rule).
- Tests: `@cloudflare/vitest-plugin` (renamed from vitest-pool-workers) with D1 migrations applied per test file.
- PR CI: Biome, ESLint, `tsc`, Vitest. Secrets via `wrangler secret`, `.dev.vars` gitignored.

### tool (`tools/<name>/`)
- Go 1.27, cobra, `cmd/<name>/main.go` thin, `internal/cli` holds only the root command, each feature is one package
  `internal/<feature>` with its model, store, service and cobra command; testify, goreleaser v2.
- golangci-lint v2 with `funlen`, `gocognit`, `cyclop`, `nestif`, `gocritic` (incl. `commentedOutCode`); revive
  `exported` and stylecheck doc-comment checks disabled (they demand comments).
- PR CI: `golangci-lint run`, `go test ./...`.

## 7. Agent guidance files

Written for agents: short, imperative, checkable, linking out instead of inlining.

- Root `AGENTS.md`: what each folder is, where it deploys, the global rules (feature isolation, size limits, no
  secrets, comment policy summary), the commands table per platform, and the PR checklist (lint, tests,
  `/no-comments` review, docs updated if architecture changed).
- `CLAUDE.md`: first line `@AGENTS.md`. Codex reads `AGENTS.md` natively.
- Platform `AGENTS.md` (< 100 lines): the layer diagram in one line, the "where does new code go" table, commands,
  and links to its docs.
- Platform `docs/`:
  - `ARCHITECTURE.md` — layers/modules, allowed dependencies, composition root, data flow, with the example feature
    as the walkthrough.
  - `CODING_CONVENTION.md` — naming, file layout, error handling, state, concurrency, size limits, comments.
  - `TESTING.md` — what to test where, fakes, fixtures, commands.
  - `ADDING_A_FEATURE.md` — the numbered recipe that reproduces the example feature for a new name.
- `.claude/rules/<type>.md` with `paths:` so Claude loads platform rules only when touching that platform.
- Every rule in the docs that a tool enforces names the tool ("enforced by detekt LongMethod"). A rule nobody
  enforces is phrased as a reviewer check in the PR checklist.

## 8. Comment policy (adapted from pstack `no-comments`, MIT, credited)

- Rule in every `AGENTS.md`: write code that needs no comments. Keep a comment only when it is on the keep list:
  license header; public API doc comment on a library boundary; behaviour forced by an external dependency, platform,
  vendor or protocol we cannot change; link to an issue/RFC explaining such a constraint; tool directives
  (`// swiftlint:`, `@Suppress`, `//go:`, `biome-ignore`, `// MARK:`).
- A comment explaining a surprise in our own code is not a keep: remove it and fix the code (rename, extract,
  type). A "do not remove / IMPORTANT" comment becomes a type, test or lint rule, then goes.
- Hook hint (section 9): non-blocking, lists comments added in the edited file so the agent reconsiders them now.
- `no-comments` project skill + `comment-reviewer` subagent (Claude `.claude/agents`, Codex `.codex/agents`),
  forked from pstack's `no-comments` + `comment-sicko` with poteto-mode references removed: reviewer reads the diff
  against `main`, deletes non-keep comments, flags `MUST KILL` refactor targets; the main agent audits the report,
  fixes accepted flags, offers encodings for constraint comments. Required before opening a PR (root checklist).
- CI blocks only what is objective: `@ts-ignore`, suppression directives without a reason, commented-out code
  (`gocritic commentedOutCode`, detekt `CommentedOutCode`-style rule or Biome equivalent; builder picks per stack).

## 9. Enforcement layers

Shared scripts in `tools/agent-hooks/` so Claude, Codex and lefthook run the same checks.

| Layer | When | What | Blocks |
|---|---|---|---|
| Agent PostToolUse (`Edit\|Write`; Codex `apply_patch`) | after each file edit | format + lint that one file with the platform's fast tool (ktlint, swiftlint, biome+eslint, gofmt+golangci on the package); comment hint | lint errors: exit 2 with `file:line` list (agent must fix). Comment hint: `additionalContext`, never blocks |
| Agent Stop | end of agent turn | lint + typecheck/compile-free checks on changed files of touched platforms; if the diff adds comments, remind to run `/no-comments` before PR | exit 2 on lint failure, respects `stop_hook_active` |
| lefthook pre-commit | `git commit` | format (stage fixed), lint staged files, secret-file guard (refuse `*.jks`, `*.p8`, `.env`…), commit-msg Conventional Commits | yes |
| lefthook pre-push | `git push` | unit tests of touched platforms; Android Lint; iOS app build + tests when `ios/` changed and on macOS | yes |
| CI `ci.yml` on PR | PR and push to main | `changes` job (`dorny/paths-filter`, `packages/shared/**` counts for web and api), per-platform lint+test jobs, `ci-ok` aggregate as the one required check; concurrency cancels stale PR runs | yes |

Hook budget: PostToolUse under ~3 s per edit (single-file tools only; no Gradle in this hook — Kotlin uses ktlint CLI
and detekt CLI on the file); Stop under ~30 s. Hook scripts locate the repo root with `git rev-parse` (Codex may run
from a subfolder) and no-op for files outside platform folders. Codex runs repo hooks only after each developer trusts
them in `/hooks`; `AGENTS.md` says so, and lefthook/CI are the real gates.

## 10. release skill

Shared rules (from today's ios-release, generalised):
- Every write to a store/console/production prints a plan and needs `apply:true` after the owner says yes.
- Choose the rollout type explicitly every time (manual/phased/auto; Play track and rollout %).
- Two ways to release, both supported on every platform; **local is the default** (how the owner releases today):
  - Local: the agent runs the release on the owner's machine from a clean, pushed commit (fastlane for iOS/Android,
    `wrangler deploy` / `vercel deploy --prod` for be/web, `goreleaser release` for tool). Secrets come from the
    local gitignored `.env` and keystores stored outside the repo (path in `.env`). No tag is needed to start it.
  - CI: optional `release-<type>.yml`, started by pushing a tag `ios/v1.2.3`, `android/v1.2.3`, `web/v…`, `api/v…`,
    `<tool>/v…`. Setup asks whether to install it.
  - After a successful local release the skill tags the commit `<type>/local/v<version>` (iOS/Android add
    `-b<build>`) and pushes the tag, so every shipped build is traceable. `RELEASE_TAG=false` in `.env` turns this
    off. These tags never match the CI trigger `<type>/v*` (a GitHub Actions `*` does not cross `/`), so a local
    release can never start a second CI release.
- Repo layouts: `release` works both in init-project monorepos (platform under `ios/`, `android/`…) and in existing
  single-platform repos (fastlane at the repo root). Each `setup.md` detects the platform root and tag prefix and
  records them in the app's `docs/release-runbook.md`; templates read both from config. Apps already using
  `ios-release` keep working unchanged.
- Secrets live in GitHub Actions secrets or local `.env` (gitignored); keystores and `.p8` files are never committed.
  Setup writes `.env.example` listing every variable.
- Release notes and versioning per platform; hand-off boundary with `aso` unchanged.

Per platform:
- ios: today's ios-release content moved unchanged (fastlane match/gym/pilot, Xcode Cloud, submit, phased), plus an
  optional `release-ios.yml` for a self-hosted macOS runner on `ios/v*` tags.
- android: fastlane `supply` with a Play service account from secrets; AAB built locally (keystore path from `.env`)
  or in `release-android.yml` on `android/v*` tags with the upload keystore decoded from a base64 secret; internal → closed → production promotion,
  staged rollout %, halt; Play App Signing assumed; mapping file upload; Crashlytics if present.
- web: Vercel (git integration, preview per PR, production on `web/v*` or main — setup asks) or Cloudflare via
  wrangler; rollback steps.
- be: `wrangler deploy` on `api/v*` tags with D1 migrations applied first; staging environment; `wrangler rollback`.
- tool: goreleaser on `<tool>/v*` tags; Homebrew tap optional.

## 11. init-project flow (what the agent does)

1. Detect repo state: git root, existing platforms, existing root files. Refuse to run outside a git repo.
   Run only in an empty repo or one whose root `AGENTS.md` carries the `init-project` marker. In a repo it did not
   create (root `AGENTS.md`/`CLAUDE.md`/CI without markers, or existing platform folders), stop and say so: adding
   platforms to foreign repos is out of scope (owner decision 2026-12-14, chosen for safety and simplicity).
2. Ask only what cannot be derived: product display name, ids (Android applicationId, iOS bundle id, Go module
   path), and for be/web the deploy target. Defaults derive from the repo name.
3. Run `scripts/init.py <type> --name … --id …`: copy template, rename packages/paths, substitute tokens, merge root
   (append CI job and changes filter, lefthook jobs, `.claude/rules/<type>.md`, root `AGENTS.md` table row).
   Merging is marker-based (`# >>> init-project:<type>` blocks) so reruns are idempotent and owner edits outside
   markers survive.
4. Install toolchain deps the platform needs (only with approval), run the platform's lint + tests, `lefthook install`.
5. Hand over to `release/platforms/<type>/setup.md`.
6. Report what was created, the commands, and the manual steps left (store accounts, secrets to add in GitHub).

## 12. Template upkeep

- `scripts/smoke.sh [type…]` in the skill generates each platform into a temp dir and runs its PR-CI commands.
  Run it before committing any template change; the skill's SKILL.md says so.
- Version pins are bumped deliberately in the templates, followed by `smoke.sh`.
- iOS template lint/test of Linux packages runs anywhere; the app build needs macOS and is part of `smoke.sh` only
  when run on a Mac.

## 13. Deliverables

1. This design doc.
2. An HTML architecture overview for the owner (published privately as an artifact), same content, visual.
3. `skills/workflow/init-project` with five platform templates and root template.
4. `skills/workflow/release` with ios moved, android/web/be/tool added; `ios-release` deprecated.
5. README index, THIRD-PARTY credit note for the pstack fork, `validate.sh` passing.

## 14. Left to the builder

- Ktor vs Retrofit; exact detekt/SwiftLint/golangci rule values beyond the stated limits.
- Exact wording of generated docs, as long as section 7's structure holds.
- How `init.py` renames Kotlin packages and Swift module names.
- Which commented-out-code detector per stack.
- Whether Konsist stays, based on whether it works with the pinned Kotlin.
