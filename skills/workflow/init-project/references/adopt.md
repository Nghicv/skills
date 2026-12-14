# Adding a platform to a repo init-project did not create (`--adopt`)

For a repo that already has code, for example a web app, that now needs iOS or Android. The existing code is not
changed, moved or linted; the new platform gets everything init-project normally gives it.

```sh
python3 <skill-dir>/scripts/init.py android --name "<Name>" --id <reverse.dns> --adopt [--commit-msg]
```

## What it does

| Path | Result |
| --- | --- |
| existing code and every file not listed below | untouched, byte for byte |
| `<platform>/` | created from the template, as in a new repo |
| `AGENTS.md` | created, or the existing text kept on top and the init-project rules appended under `# Monorepo rules (init-project)`; it lists the existing code under "Code init-project does not manage" with its commands from `package.json` scripts |
| `CLAUDE.md` | created, or kept and the init-project part appended in a marked block; left alone when it already imports `@AGENTS.md` |
| `.gitignore` | init-project patterns appended in a marked block; tracked files that now match a pattern are printed as a warning (they stay tracked) |
| `.claude/settings.json`, `.codex/hooks.json` | hooks merged into the existing JSON; other settings kept |
| other root files init-project ships (`.claude/agents/…`, `docs/adr/0001…`) | created when missing, an existing file is kept |
| `lefthook.yml`, `.github/workflows/ci.yml`, `tools/agent-hooks/` | created; adopting refuses when one exists (see below) |

After adopting, the repo counts as an init-project repo: later platforms need no `--adopt`.

Hooks and checks reach only the new platform folders: the post-edit and stop hooks lint and check comments only for
files matched by `tools/agent-hooks/platforms.conf`, lefthook's lint and test jobs use platform globs, and `ci.yml`
gets jobs for the new platforms only. Existing workflows keep running as before. Two hooks cover every commit:
`secret-guard` (blocks keys and `.env` files) always, and Conventional Commits only with `--commit-msg`; ask the
owner before passing it.

## When it refuses

- `lefthook.yml` exists: merge by hand or remove it; lefthook has one config file.
- `.github/workflows/ci.yml` exists: rename the existing workflow (for example `web.yml`; the file name does not
  change what it runs) and run again.
- `tools/agent-hooks/` exists.
- `AGENTS.md` or `CLAUDE.md` is a symlink.
- `web` or `be` when the repo root already holds a JavaScript workspace (`package.json`, a lockfile,
  `pnpm-workspace.yaml`, `biome.json`, `packages/shared`): these templates own the root workspace. Android, iOS and
  tool have no such limit.
- the platform folder (`android/`, `ios/`, `web/`, `api/`, `tools/<name>/`) already exists.

Nothing is written when it refuses.

## Before running

- Tell the owner which files at the root will change (the table above) and get a yes.
- If the repo uses husky or another git-hook manager (`.husky/`, `git config core.hooksPath`), `lefthook install`
  would replace it: ask the owner, or skip `lefthook install` and rely on CI.
- Bringing the existing code itself to the init-project architecture is a separate job: the `migrate-to-init-project`
  skill.
