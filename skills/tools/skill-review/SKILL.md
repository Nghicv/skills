---
name: skill-review
description: Use when a skill (or a skills repo, a prompt pack, an AGENTS.md) is about to be committed, pushed, published or shared, or when asked whether a skill leaks secrets, keys, credentials, personal paths, emails, company / app / customer names, or is coupled to one project. Triggers on "review skill", "scan skill", "skill-review", "lộ key", "lộ dự án", "thông tin nhạy cảm", "dùng chung được không", "coupling vào dự án", "before sharing this skill".
---

# Skill review

A skill is shared text: anything in it reaches every machine, harness and person it is installed for.
Review it as **published** the moment it is committed. Two passes, both required: the scanner finds
what has a shape (keys, paths, emails, ids); the checklist finds what only reading can (a workflow
that only works for one app). The scanner is read-only and needs only Python 3.

`scripts/` and `references/` below are relative to this skill's folder.

## 1. Set the scope

Pick the target: one skill folder, the files changed on a branch, or the whole repo. List any
uncommitted paths that are not part of the review — they are someone else's work; report on them,
change nothing there.

The owner's sensitive terms (company, apps, bundle-id prefix, customers, colleagues, internal domains)
live in a **local** denylist, never in the repo: `$SKILL_REVIEW_DENYLIST`, else
`~/.config/skill-review/denylist.txt`. Format: `denylist.example.txt`. If it is missing, say so in the
report and ask the owner once for the terms — without it, project names pass the scan.

**Done when** the target paths are listed and you know whether a denylist is loaded.

## 2. Scan

```bash
python3 scripts/scan_skills.py <paths...>            # MEDIUM and up, exit 1 on any HIGH
python3 scripts/scan_skills.py <paths...> --history  # also lines ever committed under those paths
```

`--history` is required when the target is already in git: a deleted secret is still in every clone.
Other flags: `--min-severity low` (adds task-tracker keys), `--json`, `--denylist FILE`,
`--no-identity` (skip the automatic `$USER`, git user.name/email and hostname terms).

**Done when** the scan ran over every target path, with `--history` for tracked ones, and you have the
full list of findings.

## 3. Triage and fix each finding

Every finding ends as **fixed** or **allowed** — nothing is left unexplained.

| Finding | Fix |
|---|---|
| Secret (key, token, password, private key, credential file) | Replace with an env var or a local config path, and make the script fail with a clear message when it is unset. If it was ever committed or pushed: **rotate it first**, then tell the owner — purging history rewrites shared history and is their call. |
| Personal path (`/Users/<name>/…`) | Discover at runtime (`~`, `$HOME`, `git rev-parse --show-toplevel`) or take it as an argument. |
| Email, person, company, app, customer, bundle id, internal host / IP | Placeholder: `<app>`, `Acme`, `com.example.app`, `user@example.com`, `build.example.internal`. |
| Real numbers, prices, ids, results from one project | Invented example data, or move the data to the project repo and ship a template. |
| False positive (a public vendor email, a documented sample value) | Keep it and add `skill-review: allow` on that line, with the reason in the same comment. |

Never paste a found secret into a commit message, issue, chat or report — the scanner already
redacts it; refer to it by file and line.

**Done when** a re-run of step 2 has no HIGH and every remaining MEDIUM is either fixed or marked allowed.

## 4. Coupling checklist

Read every changed file against [references/coupling-checklist.md](references/coupling-checklist.md).
It covers what the scanner cannot see: workflows that assume one app, one team, one tool or one
machine.

**Done when** every checklist item is answered for every file, with a fix for each "no".

## 5. Report

Tell the owner: scope, denylist loaded or not, scan result before and after (counts by severity),
each fix, each `allow` with its reason, checklist items that needed changes, and anything that needs
their decision — a secret to rotate, history to purge, a term to add to the denylist. Commit nothing
unless asked.
