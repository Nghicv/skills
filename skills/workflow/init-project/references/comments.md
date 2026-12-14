# Comment policy in generated repos

The rule is soft while writing and checked before a PR, as pstack's `no-comments` does it. Nothing blocks a
commit because of a comment.

## Layers

| When | What runs | Effect |
| --- | --- | --- |
| After each agent edit | `tools/agent-hooks/post-edit.sh` (Claude PostToolUse, Codex PostToolUse) | New comments in the edited file come back as a hint (`additionalContext`). Lint errors block (exit 2); comments never do. |
| End of an agent turn | `tools/agent-hooks/stop.sh` | Lints changed files; if they add comments, a system message asks for `/no-comments` before the PR. |
| Before a PR | `/no-comments` skill + `comment-reviewer` agent | A fresh reviewer lists deletions, keeps and `MUST KILL` symbols; the main agent deletes and reshapes the code. |
| Lint | per platform: commented-out-code rules (`gocritic commentedOutCode`, detekt, ESLint) and suppression-needs-reason rules | Blocks in lefthook and CI. |
| Template upkeep | `comment_hint.py --all <dir>` in `smoke.sh` | Templates themselves ship with no comments outside the keep list. |

## Keep list

1. License or legal header.
2. Doc comment defining a public API contract consumed outside its package or app.
3. Non-obvious behaviour forced by an external dependency, platform, vendor API, protocol or store rule.
4. Link to an issue or RFC explaining such a constraint.
5. Tool directives: `swiftlint:`, `swift-tools-version:`, `@Suppress`, `//go:`, `//nolint:` with a reason, `biome-ignore` with a reason,
   `eslint-disable` with a reason, `@ts-expect-error` with a reason, `MARK:`.

`comment_hint.py` treats 1, 4 and 5 (and `init-project:` marker lines) as kept automatically. It cannot tell 2 or 3
apart from narration, so it reports them; the reviewer decides.

## Why not block

A hard block makes agents game the check (moving prose into strings, names like `doNotRemoveThis`). A fresh
reviewer with a short keep list removes more noise and turns real constraints into types, tests and lint rules.

Adapted from pstack `no-comments` and `comment-sicko` (MIT, © 2026 Lauren Tan, https://github.com/cursor/plugins/tree/main/pstack).
