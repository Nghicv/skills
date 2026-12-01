---
name: disk-cleanup
description: Use when the disk is nearly full or filling up while coding agents / several Claude Code sessions run builds, when "No space left on device", a build or Xcode/Gradle fails for lack of space, when an agent finishes a task and must remove its worktree, DerivedData and temp files, or when asked what is taking disk space. Triggers on "đầy ổ", "hết dung lượng", "dọn ổ", "giải phóng bộ nhớ", "disk full", "free up space", "dọn worktree", "cleanup after task".
---

# Disk cleanup (agents + humans)

## Overview

One config-driven script, `scripts/disk_cleanup.py`, used in three places: a scheduler (auto, no AI), coding agents at the
end of each task, and a human asking "what is eating my disk?". It only deletes **rebuildable leftovers inside
configured allow-roots** and refuses everything else. Machine-specific paths live in a **local** config
(`~/.config/disk-cleanup/config.json`, chmod 600) — never in this repo.

## When to Use

- Disk under ~20 GB free, or "No space left on device" during builds/renders.
- An agent finishing a task (after the final push/report, before handing off): clean that task's leftovers.
- Someone asks what takes space / wants a deep clean → `report`, then **ask before** anything marked ASK.
- NOT for: source code, repos, the user's own working copies, simulators/emulators, app data — those are always a human decision.

## Quick Reference

| Situation | Command |
|---|---|
| What takes space? (deletes nothing) | `python3 scripts/disk_cleanup.py report` |
| Agent finished task `ABC-52` | `python3 scripts/disk_cleanup.py task ABC-52` |
| Scheduled run (launchd/cron, every 15 min) | `python3 scripts/disk_cleanup.py auto` |
| Preview any of the above | add `--dry-run` |

Paths above are relative to this skill's directory; installed copies live at `~/.claude/skills/disk-cleanup/` and
`~/.agents/skills/disk-cleanup/`.

## Core Pattern

1. **Setup once:** copy `config.example.json` → `~/.config/disk-cleanup/config.json`, `chmod 600`, fill in:
   `allow_roots` (only places the script may delete in), `protect` (never touch), `task_scratch_globs` +
   `worktree_roots` + `task_key_regex` (how leftovers are named per task), thresholds, optional `task_tracker`.
2. **Auto mode** (thresholds): `< clean_gb` → delete leftovers of tasks whose status is done/cancelled (or unknown and
   older than `unknown_task_keep_hours`) and `age_scratch_globs`; `< warn_gb` → delete `safe_cleanup` caches (re-downloadable; skipped
   while a matching process runs, `{name}` = the folder name) + run `cache_commands` + one notification per 6 h; only if
   still `< pause_gb` after that → pause `pause_agents`; back `≥ resume_gb` → resume them (agents the Board resumed by
   hand are forgotten, so a later shortage can pause again). Files currently open (`lsof`) are skipped.
3. **Task mode:** removes every scratch/worktree entry whose name maps to that task key; git worktrees are removed
   with `git worktree remove` so the repo stays consistent.
4. **Report mode:** sizes of known heavy folders (DerivedData, simulators, AVDs, Gradle, npm, CocoaPods, Claude
   transcripts / VM bundles, temp) with a safety note — present it, recommend, and wait for the user's choice on ASK items.

Scheduler example (macOS launchd, keep the plist local, not in this repo): `ProgramArguments` =
`/usr/bin/python3 ~/.claude/skills/disk-cleanup/scripts/disk_cleanup.py auto`, `StartInterval` = 900.

## Security

- Deletes only realpaths **strictly inside** `allow_roots` and **outside** `protect` (also: `~/.ssh`, `~/.config`, `~`, `/`).
  Symlinks are resolved first, so a link cannot redirect a delete outside the roots.
- Network: none, except the optional `task_tracker.api`, which must be loopback (`127.0.0.1`/`localhost`/`::1`) — the
  script exits otherwise — and HTTP redirects are never followed. IDs in the config must be plain `[A-Za-z0-9_-]`.
  No credentials are read; logs (`~/.local/state/disk-cleanup/`) contain paths and sizes only.
- The config must be owned by you and not group/world-writable, or the script refuses to run.
- Git is only invoked for worktrees whose parent repo is under `repo_roots`, with `core.fsmonitor`/hooks disabled and a
  minimal environment, so a hostile repo config cannot run code.
- Keep the real config out of git (it holds local paths and IDs).

## Common Mistakes

- Putting a whole home/projects folder in `allow_roots` → keep roots narrow (temp dir, agent worktree roots).
- Deleting simulators/AVDs/transcripts automatically → those are ASK items; only `report` them.
- Running task cleanup **before** the final report/push of the task → always clean last.
