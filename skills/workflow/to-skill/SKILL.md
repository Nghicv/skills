---
name: to-skill
description: Use when the user wants work just done in this conversation turned into a reusable skill, folded into an existing one, or a new skill built for their skills repo. Triggers on "to-skill", "đóng thành skill", "biến cái này thành skill", "làm thành skill", "lưu quy trình này thành skill", "turn this into a skill".
---

# To skill

Build a shared skill in the **skills repo** — never in the current project's `.claude/skills` and
never straight into `~/.claude/skills` or `~/.agents/skills` (those only hold links into the repo).
The skill keeps the general rule and drops the project.

Two modes, picked in step 2:

- **package** — a workflow was proven in this conversation: what ran, what failed, what the user
  corrected is the raw material.
- **design** — the user asks for a capability nobody has run yet: the raw material is the request,
  and proof comes from a fixture you build.

## 1. Locate the repo

```bash
SELF="$(readlink -f ~/.claude/skills/to-skill 2>/dev/null || readlink -f ~/.agents/skills/to-skill 2>/dev/null)"
R="${SKILLS_REPO:-$(git -C "${SELF:-.}" rev-parse --show-toplevel 2>/dev/null)}"
ls "$R/AGENTS.md" "$R/scripts/validate.sh" && git -C "$R" status --short
```

If `R` is empty or the `ls` fails, ask the user for the repo path (or `SKILLS_REPO`). Read
`$R/AGENTS.md`: it is the source of truth for layout, naming, description rules, the README index
and install. Note every uncommitted path that is not yours — it belongs to other work and stays
untouched.

**Done when** `$R` resolves, `AGENTS.md` is read, and the foreign changes are listed.

## 2. Harvest and place

**package** — pull from this conversation (including notes or memory it read), not from how such
work usually goes:

- the goal and the words the user used to ask for it (future triggers);
- the steps that worked, in order, with the commands or API calls;
- every failure and its fix — error text, cause, the change that cleared it;
- every user correction or stated preference;
- scripts already written that can become `scripts/`;
- what stayed unverified — it goes into the skill as a "not yet exercised" note where it applies.

**design** — pull the goal, the triggers, the constraints the user named, and the cases the skill
must handle; list the fixture that will prove it (planted inputs with known expected results).

Placement: if the user named the target skill, use it. Otherwise run `$R/scripts/list.sh` and
prefer **folding into an existing skill** (a new `references/` file + a row in its routing table)
when one already owns the domain; else a new skill. Default to model-invoked (a trigger
description, as `AGENTS.md` requires); make it user-invoked (`disable-model-invocation: true`, no
context cost) only when it should fire solely by its typed name.

Show the user: mode, target, invocation choice, the harvested material in a few lines, what will
be generalised. **Done when** the user confirms placement and scope.

## 3. Generalise

Apply the identity and configuration items of the `skill-review` coupling checklist
(`skills/tools/skill-review/references/coupling-checklist.md` in the repo): every project detail
becomes a placeholder, a parameter or an environment variable; app data stays in the app repo and
the skill ships templates; "what we did for X on <date>" becomes the rule it taught. Scripts take
every project value as an argument, print what they will change, and offer `--dry-run` for anything
that writes outside the machine.

**Done when** no line would make sense only to someone who saw this conversation.

## 4. Write

Invoke the `writing-for-agents` skill and follow it while writing `SKILL.md` and its files: steps
end on checkable completion criteria, reference only some runs need goes behind a pointer, the
description carries trigger branches only, prune no-ops. If that skill is unavailable, say so and
apply those four rules directly.

Match the target skill's conventions: its language for prose and script messages, its shared
helpers (e.g. a `_common.py`), and any existing note your change makes stale. Write into
`$R/skills/<domain>/<name>/` (or the target skill's folder).

Exercise every script without writing anything:

- **package** — run it read-only or with `--dry-run` against the real system. If the conversation
  already applied the change, the real case now looks different (the "before" is gone): check the
  logic against the current state, and say so.
- **design** — run it against the fixture from step 2 and confirm each expected result.

**Done when** every file is written, every script ran once without writing, and `SKILL.md` reads as
instructions to an agent that never saw this conversation.

## 5. Review

Invoke the `skill-review` skill on the new or changed paths. It runs the scanner — with the local
denylist loaded and `--history` for paths already in git — and its coupling checklist. Then run
`$R/scripts/validate.sh`, add or update the skill's line in `$R/README.md`, and for a new skill run
`$R/scripts/install.sh` and confirm the link exists in both harness folders.

**Done when** `skill-review` reports no HIGH with the denylist loaded, its checklist is answered,
`validate.sh` passes, the README line is in place, and links resolve.

## 6. Test — only when it earns the cost

Run this step when the user asks for it, or when the skill writes outside the machine (store,
cloud, accounts, payments) or deletes anything. Otherwise offer it in one line and skip.

Invoke the `skill-creator` skill for its eval loop and description optimisation. Put its workspace
in the scratchpad or a temp folder, **outside `$R`** — its default sibling folder would land eval
output inside the repo. For a skill that writes to production, eval runs use `--dry-run` or a
sandbox account only; a real write is never part of a test. Apply the winning description only
after the user sees before/after scores.

**Done when** the user has seen with-skill vs baseline results (or declined the test).

## 7. Report and stop

Tell the user: files added or changed, what was generalised, review and validate results, what was
tested and what was not, the next decision. Commit nothing until the user approves; then commit
this skill's paths plus its `README.md` line, leaving the foreign changes from step 1 as they were.
