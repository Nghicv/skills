# Migration plan

Target: `init-project` <type> template. Inventory: `docs/migration/INVENTORY.md`.
Rule for every step: behaviour unchanged, lint and tests green before and after, owner accepts before the next one.

| # | Step | Status |
| --- | --- | --- |
| 1 | Agent layer: AGENTS.md, docs/ARCHITECTURE.md (today and target), CLAUDE.md | planned |
| 2 | Tooling in report-only mode, CI job for lint and tests | planned |
| 3 | Characterization tests for <feature> | planned |
| 4 | Move <feature> to <target> | planned |

## Step <n>: <title>

- **Goal:** <one sentence>
- **Files:** <paths created, moved, edited>
- **Safety net:** <tests that cover it; tests added first>
- **Verify:** `<lint command>` and `<test command>` (and `<build>` when the step touches wiring)
- **Risk:** <what could break, who would notice>
- **Undo:** revert the step's commits (<move commit>, <edit commit>)
- **Needs the owner:** <nothing / a decision / an explicit yes for a deploy or CI change>
