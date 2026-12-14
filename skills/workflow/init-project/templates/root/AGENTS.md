# __APP_NAME__

<!-- >>> init-project:root -->
<!-- <<< init-project:root -->

One product, one repo. Each platform folder is self-contained, has its own `AGENTS.md` and `docs/`, and is
checked by its own CI job. Read the platform's `AGENTS.md` before touching a file in it.

## Repo map

Each entry: folder, what it is, how it ships, its lint and test commands.

<!-- init-project:agents-platforms -->

Shared, at the root:

- `tools/agent-hooks/` scripts run by Claude Code, Codex and lefthook after edits and before commits.
- `docs/adr/` architecture decision records. One file per decision, numbered.
- `.github/workflows/ci.yml` one workflow; a job per platform runs only when that platform changed; `ci-ok` is the
  required check.

## Rules

1. **Feature first.** Code for a feature lives in that feature's folder or module. A feature never imports another
   feature's internals; it uses the other feature's public interface or shared code.
2. **Shared code is earned.** Move code to the shared/core layer only when a second feature needs it.
3. **One composition root per app.** Dependencies are passed in through constructors. No service locators, no
   global `shared` singletons.
4. **Size limits.** A file stays under 400 lines, a function under 60 lines, at most 7 parameters. Lint enforces
   them; split the code instead of raising the limit.
5. **No secrets in git.** Keys, keystores, `.env` files and service accounts stay out of the repo (`.gitignore`
   and the `secret-guard` pre-commit hook enforce it). Use GitHub Secrets in CI and a local `.env` for releases.
6. **Comments.** See below. Code should say what it does through names, types and tests.
7. **Architecture changes get an ADR.** Adding a module, a layer, a dependency direction or a third-party framework
   means a new `docs/adr/NNNN-title.md` and an update to the platform's `docs/ARCHITECTURE.md`.
8. **Follow the platform docs.** `docs/ARCHITECTURE.md` says where code goes, `docs/CODING_CONVENTION.md` how to
   write it, `docs/ADDING_A_FEATURE.md` the recipe for a new feature. Copy the example feature `notes`.

## Comments

Write no comments by default. A comment is allowed only when it is one of these:

- a license header;
- a doc comment on a public API that other packages or apps consume;
- behaviour forced by something outside this code (a vendor API, platform bug, protocol, store rule), ideally with
  a link to the issue, RFC or doc;
- a tool directive: `swiftlint:`, `@Suppress`, `//go:`, `//nolint:` with a reason, `biome-ignore` with a reason,
  `eslint-disable` with a reason, `@ts-expect-error` with a reason, `MARK:`.

Anything else is deleted. If the code needs a comment to be understood, rename, extract or restructure it. A
comment stating a rule ("must be called after X") becomes a type, a test or a lint rule instead.

The post-edit hook points out new comments without blocking. Before a PR, run the `/no-comments` skill on the
diff: it asks the `comment-reviewer` agent for a fresh read and then applies the result.

## Commands

| What | Command |
| --- | --- |
| Install git hooks after clone | `lefthook install` |
| Run every pre-commit check | `lefthook run pre-commit --all-files` |
| Check comments in a folder | `python3 tools/agent-hooks/comment_hint.py --all <dir>` |

Platform commands are listed with each platform in the repo map and in its `AGENTS.md`.

## Before opening a PR

- [ ] Lint and tests of every changed platform pass locally.
- [ ] `/no-comments` was run on the diff and its result applied.
- [ ] New code follows the example feature's layout; nothing reaches into another feature's internals.
- [ ] `docs/ARCHITECTURE.md` and an ADR were updated if the structure changed.
- [ ] Commit messages follow Conventional Commits (`feat(scope): …`, `fix: …`); the commit-msg hook checks it.

## Hooks

- Claude Code runs `tools/agent-hooks/post-edit.sh` after every edit and `stop.sh` when a turn ends. A lint error
  is sent back to the agent to fix; comment notes are hints only.
- Codex runs the same scripts once each person trusts the repo's hooks in `/hooks`.
- lefthook (pre-commit, commit-msg, pre-push) and CI are the gates that do not depend on any agent. Run
  `lefthook install` once after cloning.
- A missing lint tool never blocks a hook; it prints a note. Install the tool instead of ignoring the note.
