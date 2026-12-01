# Coupling checklist

Answer each question for every file in the skill. A "no" needs a fix before the skill is shared.

## Identity

- Does every name of a company, app, product, customer, colleague or account read as a placeholder
  (`Acme`, `<app>`, `com.example.app`)?
- Are screenshots, sample data and example output invented, with no real user, price, metric or id?
- Is every URL either public documentation or a placeholder host? (No dashboards, consoles, internal
  wikis, tracker boards or share links of one organisation.)

## Configuration

- Does every account value (key id, team id, project id, bucket, channel, group name) come from an env
  var, an argument or a local config outside the repo, with a clear error when missing?
- Does an example config ship as `*.example.*` with fake values, and is the real path named
  (`~/.config/<skill>/…`, chmod 600) so nobody commits it?
- Are paths discovered at runtime or passed in, never a home folder, a workspace layout or a volume name?

## Workflow

- Would the steps work in a different project with the same stack? Project-only facts (a branch name,
  a scheme, a flavor, a tag format, a ticket prefix) are parameters or examples, never the rule.
- Does the skill name its assumptions (platform, tool versions, CLI login) as prerequisites instead of
  silently relying on the author's machine?
- Is a lesson stated as the rule it taught, not as "what we did for X on <date>"?
- Does it run in every harness the repo targets? Harness-specific tools are optional, or the skill
  carries a single-harness marker.

## Safety

- Does each script that writes outside the machine (store, cloud, accounts, messages) print what it will
  change and offer `--dry-run`?
- Do logs and reports avoid tokens, personal data and customer content?
