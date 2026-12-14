# Agent benchmark

`scripts/agent_bench.py` checks that a generated monorepo keeps an agent inside the platform it was asked to work on,
and measures what a task costs. Run it after changing `AGENTS.md`, `CLAUDE.md`, `.claude/rules/` or a platform's
`docs/`. It spends real model usage: about $0.15 per `ask` task and $0.20 to $0.80 per `edit` task (opus, 2026-12).

## Run

```sh
python3 scripts/agent_bench.py                          # 5 read-only questions, one per platform
python3 scripts/agent_bench.py --kinds ask,edit         # plus 5 edits (add "pinned" to notes, test, lint)
python3 scripts/agent_bench.py --platforms web,be --kinds edit
python3 scripts/agent_bench.py --control --work <same work dir>   # same code without agent docs, for comparison
```

It generates all five platforms into `<work>/base` (a temp folder unless `--work` is given), clones it per task and
runs `claude -p` with `--setting-sources project --strict-mcp-config`, so only what the generated repo ships is
loaded: `CLAUDE.md`, `AGENTS.md`, rules, hooks, the `no-comments` skill. The prompts use the same feature name on
every platform (`notes`), which is what tempts an agent to search the whole repo.

Do not put the work folder inside a Claude Code session's scratchpad: Claude Code does not load `CLAUDE.md` there,
and the numbers measure a repo without instructions.

## Read the table

| Column | Meaning |
| --- | --- |
| `target` | reads, edits, searches and commands inside the platform asked about |
| `shared` | `packages/shared` for web and be |
| `other` | anything inside another platform's folder |
| `repo` | searches from the repo root without a folder (`grep -r .`, `git ls-files`, a Grep with no path) |
| `context` | input tokens over all turns, cache reads included (cost is mostly cache reads) |

Bash commands are classified with the shell's working folder carried across calls, as Claude Code keeps it. Each
`other` and `repo` access is listed under its task. Logs and reports stay in `<work>/runs/`.

Acceptable: `repo` = 0. `other` > 0 only for web ↔ be through the files that import a changed `packages/shared`
schema, as `web/AGENTS.md` and `api/AGENTS.md` direct.

## Baseline (2026-12-14, claude-opus-5-5, one run each)

Instructions loaded into every session: about 2,700 tokens for all five platforms.

| Task | With agent docs | Control (no docs) |
| --- | --- | --- |
| ask, 5 platforms | repo 0/5, context 68k to 93k | repo 5/5, context 68k to 106k |

| Edit task | Turns | Context | Cost | other |
| --- | --- | --- | --- | --- |
| android | 17 | 737k | $0.78 | 0 |
| ios | 11 | 397k | $0.47 | 0 |
| tool | 7 | 214k | $0.34 | 0 |
| web | 5 | 136k | $0.21 | 2 (read the API files using the schema, then asked before changing the API) |
| be | 11 | 352k | $0.44 | 4 (fixed the one web test using the schema; root typecheck and tests green) |

Before the `packages/shared` section existed in web/be `AGENTS.md`, the web edit changed the shared schema, left
`api/` failing its type check and spent $0.42.

Single runs vary by about 20%; compare several runs before drawing a conclusion from a small change.
