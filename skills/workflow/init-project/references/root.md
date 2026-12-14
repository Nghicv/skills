# Root template

`templates/root/` is rendered once, when the first platform is added to an empty repo. Later platforms only add
marked blocks to it.

## Files

| File | Purpose |
| --- | --- |
| `AGENTS.md` | repo map, global rules, comment policy, commands, PR checklist (≤ 150 lines). Holds the `init-project:root` marker that makes the repo "owned". |
| `CLAUDE.md` | `@AGENTS.md` plus Claude-only notes. |
| `.gitignore` | includes `*.jks *.keystore *.p8 *.p12 service-account*.json .env .env.* !.env.example .dev.vars`. |
| `lefthook.yml` | `glob_matcher: doublestar`; pre-commit `secret-guard`, commit-msg Conventional Commits, pre-push. |
| `.github/workflows/ci.yml` | `changes` job (dorny/paths-filter), per-platform jobs, `ci-ok` required check. |
| `.claude/settings.json`, `.codex/hooks.json` | PostToolUse and Stop hooks calling `tools/agent-hooks/*.sh`. |
| `.agents/skills/no-comments/SKILL.md.tmpl`, `.claude/skills/no-comments` (symlink), `.claude/agents/comment-reviewer.md`, `.codex/agents/comment-reviewer.toml` | comment policy, forked from pstack. |
| `tools/agent-hooks/` | `hooklib.py`, `comment_hint.py`, `post-edit.sh`, `stop.sh`, `secret-guard.sh`, `commit-msg.sh`, `platforms.conf`. |
| `docs/adr/0001-record-architecture-decisions.md` | ADR practice. |

## Anchors

A platform template puts a file named `<anchor>.<ext>` in its `_root/` folder; `init.py` inserts its content right
after the anchor line, indented like it, between `# >>> init-project:<key>` / `# <<< init-project:<key>` markers
(`<!-- … -->` in Markdown). `<key>` is the type, or `tool:<name>`. Rerunning replaces the block; text outside
markers is never touched.

| Anchor | File | Block content |
| --- | --- | --- |
| `filters` | `ci.yml` (inside `filters: \|`) | `<key-with-dash>: ['<dir>/**']` |
| `jobs` | `ci.yml` (job level) | the platform job, gated by `contains(fromJSON(needs.changes.outputs.changes), '<filter>')` |
| `needs` | `ci.yml` (`ci-ok.needs`) | `- <job>` |
| `lefthook-pre-commit` | `lefthook.yml` | formatter and lint jobs on staged files |
| `lefthook-pre-push` | `lefthook.yml` | test job |
| `agents-platforms` | `AGENTS.md` | repo-map list entry |
| `hook-platforms` | `tools/agent-hooks/platforms.conf` | `<glob>\t<lint command with {file}>\t<binary>` |

Other files under `_root/` (for example `.claude/rules/<type>.md`) are rendered as new files at the repo root.
Files under `_root/_if_missing/` are created only when the repo does not have them yet; use it for files several
platforms share (the JS workspace root, `packages/shared`).

In `platforms.conf` commands, `{file}` is replaced by an already shell-quoted absolute path. Write it bare, never
`"{file}"`. The command runs with `sh -c` from the repo root; a non-zero exit blocks the agent, with the output (or
`<file>: lint exited <code>` when there is none) as the reason. A command over its time budget is killed with its
whole process group.

## Adding an anchor

1. Add the anchor comment line to the root template file, at the indentation blocks need.
2. Add it to `ANCHOR_FILES` in `scripts/scaffold.py`.
3. Extend `scripts/tests/test_root.py` (`ANCHORS`) and run the unit tests and `scripts/smoke.sh`.

Repos generated before the anchor existed do not have it; adding a platform there fails with
"expected one anchor". Tell the user to add the line by hand at the place shown in the root template.
