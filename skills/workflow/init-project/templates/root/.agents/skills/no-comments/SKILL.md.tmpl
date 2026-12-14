---
name: no-comments
description: "Use when a change is ready for review or a PR, when the post-edit or stop hook reported new comments, or when asked to clean comments out of a diff or files. Triggers on /no-comments, \"remove comments\", \"xoá comment\", \"dọn comment\"."
---

# No comments

Get a fresh read of the comments in scope from the `comment-reviewer` agent, then act on what it finds. The
reviewer reports; you change the code.

## Scope

The files or diff the user named. Otherwise the diff against `main` including uncommitted and untracked files:
`git diff main...HEAD`, `git diff HEAD`, `git ls-files --others --exclude-standard`.

## Keep list

A comment stays only when it is one of these:

1. A license or legal header.
2. A doc comment that defines a public API contract consumed outside its package or app.
3. Non-obvious behaviour forced by something we cannot change: an external dependency, platform, vendor API,
   protocol or store rule. Surprises in our own code do not qualify.
4. A link to an issue or RFC explaining such a constraint.
5. A tool directive: `swiftlint:`, `@Suppress`, `//go:`, `//nolint:` with a reason, `biome-ignore` with a reason,
   `eslint-disable` with a reason, `@ts-expect-error` with a reason, `MARK:`. A suppression of a rule that
   catches real bugs (correctness, safety, types) is not kept: fix the code instead.

When in doubt, the comment goes.

## Steps

1. Spawn the `comment-reviewer` agent with the scope (Claude Code: the Agent tool with
   `subagent_type: "comment-reviewer"`; Codex: spawn the `comment-reviewer` agent). If no subagent is available,
   do its review yourself, reading only the scope and the code around it.
2. Check its report. Reject findings outside the scope, deletions of comments that are on the keep list, and
   `MUST KILL` flags whose reason is wrong. A keep survives only if the comment is about something we cannot
   change and that is still true; read the surrounding code and the dependency's docs to check. A keep that is
   refuted or still unclear is deleted.
3. Delete every accepted comment, including commented-out code.
4. For each `MUST KILL` flag, make the code say what the comment said: rename, extract a function, introduce a
   type, delete the dead path or workaround, or use the real API. Make the smallest fix inside the scope. If the
   real fix is outside the scope, make the in-scope part and report the rest as open.
5. A comment that states a rule ("do not remove", "call X before Y", "keep this order") becomes something a tool
   checks: a type, a test, an assertion or a lint rule. Offer the cheapest one, wait for approval, add it, then
   delete the comment. Without approval, delete the comment and report the rule as open.
6. Run the platform's lint and tests.
7. Report: comments deleted, comments kept and why, code fixes made, rules encoded, open items.

Adapted from pstack `no-comments` and `comment-sicko` (MIT, © 2026 Lauren Tan, https://github.com/cursor/plugins/tree/main/pstack).
