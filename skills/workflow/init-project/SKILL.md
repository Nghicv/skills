---
name: init-project
description: Use when the user wants to start a new app, website, backend or CLI project in a product monorepo, or add a platform (android, ios, web, be, tool) to a repo - one created by init-project or an existing repo with code (e.g. add iOS and Android to an existing web repo without touching the web code). Triggers on "init project", "/init-project android", "/init-project tool", "tạo project mới", "khởi tạo dự án", "thêm platform", "thêm app ios vào repo", "scaffold monorepo".
---

# init-project

Creates or extends a product monorepo so that code written later by agents follows one architecture: per-platform
templates with an example feature, agent rules (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/`), docs, hooks for Claude
Code and Codex, a comment policy, lefthook and one CI workflow.

Argument: the platform type, one of `android`, `ios`, `web`, `be`, `tool`.

## Available templates

| Type | Folder in the repo | Status | Read before running |
| --- | --- | --- | --- |
| `tool` | `tools/<tool-name>/` | ready | `platforms/tool/README.md` |
| `web` | `web/` | ready | `platforms/web/README.md` |
| `be` | `api/` | ready | `platforms/be/README.md` |
| `android` | `android/` | ready | `platforms/android/README.md` |
| `ios` | `ios/` | ready | `platforms/ios/README.md` |

For a type that is not built yet, say so and stop. Do not improvise a template.

## Steps

1. **Check the repo.** Run from the repo root. `init.py` refuses on its own, but explain the reason to the user:
   - not a git repo → ask the user to `git init` first;
   - a repo init-project did not create (an `AGENTS.md`, `CLAUDE.md`, CI workflow or platform folder without the
     init-project marker, or any code at all) → it refuses. To add the platform next to that code without changing
     it, read `references/adopt.md`, tell the owner what changes at the root, and with their yes run with `--adopt`.
     To restructure the existing code itself, use the `migrate-to-init-project` skill instead.
   - an empty repo (only README, LICENSE, `.gitignore`, `docs/`, `.github/` other than workflows), or one whose
     `AGENTS.md` contains `init-project:root`, is fine. Adding a platform there never touches existing platform
     folders; root files only get their marked blocks.
2. **Read `platforms/<type>/README.md`** and ask only what it lists under "Ask the owner" that the user has not said.
   Offer the defaults it names.
3. **Generate:**
   ```sh
   python3 <this-skill-dir>/scripts/init.py <type> --name "<Display Name>" [--id <reverse.dns>] [--tool-name <name>] [--go-module <path>] [--adopt [--commit-msg]]
   ```
   It prints the files it created or changed. It writes nothing when it refuses.
4. **Toolchain.** List the tools from the README's "Toolchain" section that are missing (`command -v`). Install them
   only after the user approves. Then run the commands from its `sh smoke` block inside the new folder, and
   `lefthook install` at the root.
5. **Release.** Hand over to the `release` skill: read its `platforms/<type>/setup.md` and offer to run it now (it
   sets up fastlane / wrangler / goreleaser, `.env.example`, the runbook and the optional tag-triggered CI release).
6. **Report:** what was created, the platform's lint/test commands, and the manual steps left (store accounts,
   GitHub secrets, `lefthook install` on each clone, trusting repo hooks in Codex `/hooks`).

Do not commit unless the user asks.

## What the generated repo enforces

| Layer | Where | Blocks? |
| --- | --- | --- |
| Rules for agents | root and platform `AGENTS.md`, `docs/*.md`, `.claude/rules/<type>.md` | no, guidance |
| Post-edit hook | `tools/agent-hooks/post-edit.sh` (Claude `Edit\|Write`, Codex `apply_patch`) | lint errors yes (exit 2), comments no (hint) |
| Stop hook | `tools/agent-hooks/stop.sh` | lint errors yes; comments → reminder to run `/no-comments` |
| Comment review | `/no-comments` skill + `comment-reviewer` agent in the generated repo | reviewer reports, agent fixes |
| Git hooks | `lefthook.yml`: secret guard, formatter and lint, Conventional Commits, tests on push | yes |
| CI | `.github/workflows/ci.yml`: lint + tests per changed platform, `ci-ok` aggregate | yes |

Comment policy details: `references/comments.md`. Root files and anchors: `references/root.md`.

## Changing this skill's templates

- Run `scripts/smoke.sh <type>` (all types when no argument) before committing any template change, and
  `python3 -m unittest discover -s scripts/tests` after changing scripts.
- After changing agent instructions (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/`, `docs/`), run
  `scripts/agent_bench.py` and compare with the baseline in `references/agent-bench.md`: an agent working on one
  platform must not search the whole repo or read other platforms. It costs real model usage.
- Templates contain no comments outside the keep list; smoke fails otherwise.
- A template file that must not be discovered as a skill in this repo is stored as `*.tmpl`; the suffix is dropped
  on render.
