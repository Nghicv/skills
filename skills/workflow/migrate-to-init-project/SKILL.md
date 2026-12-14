---
name: migrate-to-init-project
description: Use when the user wants an existing app, website, backend or CLI restructured to the init-project architecture (feature folders or modules, layer boundaries, agent rules, hooks, CI), or asks to refactor a legacy codebase so agents generate consistent code in it. Triggers on "refactor theo init-project", "refactor project cũ", "chuyển project có sẵn sang kiến trúc chuẩn", "chuẩn hoá codebase", "migrate kiến trúc", "đưa repo cũ về dạng init-project", "restructure legacy app".
---

# migrate-to-init-project

Moves an existing codebase to the architecture `init-project` generates, in small steps that never change what the
software does. The `init-project` templates are the target; this skill decides the order and the safety net.

```bash
IP="$(ls -d ~/.claude/skills/init-project ~/.agents/skills/init-project 2>/dev/null | head -1)"
MS="$(ls -d ~/.claude/skills/migrate-to-init-project ~/.agents/skills/migrate-to-init-project 2>/dev/null | head -1)"
```

Target per platform: `$IP/templates/<type>/AGENTS.md` and `$IP/templates/<type>/docs/` (`ARCHITECTURE.md`,
`CODING_CONVENTION.md`, `ADDING_A_FEATURE.md`), with `$IP/templates/<type>/` as the worked example.

## Hard rules

- **Behaviour never changes in a migration step.** A step that would change behaviour (a bug found on the way, an API
  shape) is written down as a separate item and left for the owner.
- **One step at a time, each one a commit or PR the owner can review**, with the platform's lint and tests green
  before and after. Do not start the next step before the owner accepted the previous one.
- **Nothing is executed before the owner approved the plan.** Moving a platform to another folder, changing a deploy
  setting or a CI workflow that ships something needs its own explicit yes.
- **Tests before moves.** Code without tests gets characterization tests first (what it does today, bugs included).
- **Moves and edits in separate commits.** A commit that only `git mv`s keeps history readable (`git log --follow`).
- Code that is not part of the current step is not touched, not reformatted, not linted into shape.

## Phases

### 1. Inventory (read only)

Fill `docs/migration/INVENTORY.md` from `$MS/templates/INVENTORY.md`: platforms and where they live, build, lint
and test commands and whether they pass today (run them; record failures, do not fix them; installing dependencies
to run them is fine as long as no tracked file changes, so no new lockfile), test locations, CI
workflows, everything that depends on paths (deploy config such as `vercel.json` or a Vercel root directory, Xcode
Cloud, fastlane, Dockerfiles, workflow `paths:`), the current module or folder structure, the files over 400 lines and
functions over 60, and how features reach into each other.

For comment density in a platform folder: `python3 $IP/templates/root/tools/agent-hooks/comment_hint.py --all <dir>`.

### 2. Target and plan

1. For each platform, map every existing feature to its target place, using `references/targets.md` for the usual
   starting layouts. Keep the platform where it is; moving it into a monorepo folder (`web/`, `ios/` …) is an optional
   last step.
2. Write `docs/migration/PLAN.md` from `$MS/templates/PLAN.md`: ordered steps, each with goal, files, safety net,
   verification commands, risk and how to undo it. Use the step order below.
3. Show the owner the plan and the first three steps in detail. Start after a yes.

### 3. Step order

1. **Agent layer, no code change.** A platform `AGENTS.md` that describes the code as it is today and the target,
   `docs/ARCHITECTURE.md` with both, `CLAUDE.md` (`@AGENTS.md`). New code written during the migration follows the
   target. If the repo also gets a new platform, `init.py <type> --adopt` (`$IP/references/adopt.md`) creates the root
   files; list the migrating platform in its "Code init-project does not manage" block until it is done.
2. **Tooling that reports without blocking.** The target's formatter and lint config, with the existing findings
   recorded in the tool's baseline where it has one (detekt baseline, `golangci-lint --new-from-rev`) or the rules at
   warning level. A CI job for lint and tests, green from day one.
3. **Characterization tests** for the first features to move.
4. **One feature per step**, smallest and least depended-on first: create the target folder or module, move the code
   (move-only commit), fix imports and wiring at the composition root (second commit), run lint and tests. Shared or
   core code is extracted only when a second feature needs it.
5. **Tighten.** When the baseline is empty for a platform, turn warnings into errors, add the platform to
   `tools/agent-hooks/platforms.conf` and lefthook if the repo has them, enforce the size limits.
6. **Optional: move the platform folder** (`git mv . web/`-style moves), with the deploy settings, CI `paths:` and
   docs updated in the same step and the owner's explicit yes.

### 4. After each step

Update the step's status in `PLAN.md`, report what moved, the verification output and anything left for the owner,
then wait. When all steps are done, remove the platform from "Code init-project does not manage" in `AGENTS.md`.

## Common mistakes

- A big-bang rewrite in one branch → impossible to review, and behaviour drifts. One feature per step.
- Reformatting the whole platform in the first step → every later diff is noise. Format only what a step touches;
  apply the formatter to the rest at "Tighten".
- Turning on blocking lint before the baseline exists → every commit fails and hooks get disabled.
- Moving a web app into `web/` without updating the hosting root directory → the next deploy breaks.
- Fixing a bug found during a move in the same step → behaviour changes hidden inside a refactor.
