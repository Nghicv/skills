# init-project foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A working `init-project` skill that creates the shared monorepo root (agent rules, hooks for Claude and Codex, comment policy, lefthook, CI) and the `tool` platform, proven end to end by `smoke.sh`.

**Architecture:** A stdlib-only Python copier (`init.py`) renders file templates with tokens and merges platform blocks into root files between markers. Hook entrypoints are thin shell wrappers over a Python library that parses Claude and Codex payloads, runs the platform's single-file lint command, and emits a non-blocking comment hint. The `tool` template is the first platform and the pattern later plans follow.

**Tech Stack:** Python 3.9 stdlib (`unittest`), bash, Go 1.27 + cobra + testify, golangci-lint v2, lefthook 2.3, GitHub Actions.

**Spec:** `docs/specs/2026-12-14-init-project-and-release-design.md`

**Plan series:** 1 foundation + tool (this) · 2 web + be · 3 android · 4 ios · 5 release skill. Each later plan adds `templates/<type>/`, its `platforms/<type>/README.md`, its root blocks and its `smoke.sh` case, using the interfaces produced here.

## Global Constraints

- Skill lives at `skills/workflow/init-project/`; `scripts/validate.sh` must pass; README index updated.
- Python scripts run on system Python 3.9 with the stdlib only: `from __future__ import annotations`, no `match`, no third-party imports.
- Marker syntax: `# >>> init-project:<key>` … `# <<< init-project:<key>` in YAML/shell/TOML; `<!-- >>> init-project:<key> -->` … `<!-- <<< init-project:<key> -->` in Markdown; JSON files are rewritten through `json` (no markers).
- Root `AGENTS.md` ≤ 150 lines, platform `AGENTS.md` ≤ 100 lines.
- Size limits enforced by lint in every template: file 400 lines, function 60 lines, 7 parameters.
- Comment keep list (exact): license header; public API doc comment on a library boundary; behaviour forced by an external dependency, platform, vendor or protocol; link to an issue/RFC explaining such a constraint; tool directives (`swiftlint:`, `@Suppress`, `//go:`, `//nolint:`, `biome-ignore`, `eslint-disable` with reason, `@ts-expect-error` with reason, `MARK:`).
- Comment hints never block. Lint failures in the PostToolUse hook exit 2. Missing lint tools never block (exit 0 with a one-line note).
- PostToolUse hook budget ≤ 3 s per file; Stop hook ≤ 30 s.
- Generated code contains no comments outside the keep list, including templates' own scripts.
- Root `.gitignore` ignores `*.jks *.keystore *.p8 *.p12 service-account*.json .env .env.* !.env.example .dev.vars`.
- pstack fork credit: "Adapted from pstack `no-comments` and `comment-sicko` (MIT, © 2026 Lauren Tan, https://github.com/cursor/plugins/tree/main/pstack)".

## Review Focus

- Running `init-project tool` twice with the same name: second run refuses with "tools/<name> already exists" and changes no file (test in Task 3).
- A repo with a hand-written `AGENTS.md` (no marker) or existing `android/`: refuse, print why, change nothing (test in Task 1).
- `//` or `#` inside string literals and URLs must not produce a comment hint (tests in Task 5).
- Lint tool not installed on the machine: hook exits 0 with `note: golangci-lint not installed, skipped` instead of trapping the agent (test in Task 6).
- Codex `apply_patch` touching several files incl. a deleted one and a file outside any platform: lint only existing platform files, ignore the rest (test in Task 6).

---

### Task 1: Repo state detection

**Files:**
- Create: `skills/workflow/init-project/scripts/init.py`
- Test: `skills/workflow/init-project/scripts/tests/test_detect.py`

**Interfaces:**
- Produces: `detect_repo(root: Path) -> RepoState` where `RepoState` is a dataclass `{kind: str, platforms: list[str], reason: str}`, `kind` in `"empty" | "owned" | "foreign" | "not_git"`. `PLATFORM_DIRS = {"android": "android", "ios": "ios", "web": "web", "be": "api"}`; tools are `tools/<name>/` with a `go.mod`.

- [ ] **Step 1: Write failing tests** (`unittest`, each in a fresh `tempfile.TemporaryDirectory` with `git init`):
  - `test_not_git`: plain dir → `kind == "not_git"`.
  - `test_empty_repo`: only `.git` and `README.md` → `"empty"`.
  - `test_owned_repo`: `AGENTS.md` containing `<!-- >>> init-project:root -->` and `tools/cli/go.mod` → `"owned"`, `platforms == ["tool:cli"]`.
  - `test_foreign_agents_md`: `AGENTS.md` without marker → `"foreign"`, `"AGENTS.md" in reason`.
  - `test_foreign_platform_dir`: no AGENTS.md, existing `android/` → `"foreign"`, `"android/" in reason`.
  - `test_foreign_ci`: `.github/workflows/ci.yml` without marker → `"foreign"`.
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_detect.py'` → FAIL (import error).
- [ ] **Step 3: Implement `detect_repo`** in `init.py`; git root via `git rev-parse --show-toplevel`.
- [ ] **Step 4: Run** the same command → all PASS.
- [ ] **Step 5: Commit** `feat(init-project): detect empty, owned and foreign repos`.

### Task 2: Template rendering

**Files:**
- Modify: `skills/workflow/init-project/scripts/init.py`
- Test: `skills/workflow/init-project/scripts/tests/test_render.py`, fixtures under `scripts/tests/fixtures/tpl/`

**Interfaces:**
- Produces: `render_tree(src: Path, dst: Path, tokens: dict[str, str]) -> list[Path]` (returns created files). Token names: `__APP_NAME__` (display), `__APP_SLUG__` (kebab), `__APP_ID__` (reverse-DNS), `__APP_ID_PATH__` (`/`-joined), `__GO_MODULE__`, `__TOOL_NAME__`. `make_tokens(app_name: str, app_id: str, tool_name: str | None, go_module: str | None) -> dict[str, str]`.

- [ ] **Step 1: Failing tests:**
  - `test_tokens_in_content_and_paths`: fixture `cmd/__TOOL_NAME__/main.go` containing `module __GO_MODULE__` renders to `cmd/notes/main.go` with `module github.com/acme/notes`.
  - `test_binary_files_copied_verbatim`: a `.png` fixture byte-identical after render.
  - `test_executable_bit_preserved`: `*.sh` keeps mode `0o755`.
  - `test_refuses_non_empty_dst`: existing file in `dst` → raises `InitError("tools/notes already exists")`, `dst` unchanged.
  - `test_unknown_token_left_fails`: fixture with `__NOPE__` → raises `InitError` naming the file (catches typos).
  - `test_make_tokens`: `make_tokens("Field Notes", "com.acme.fieldnotes", None, None)["__APP_SLUG__"] == "field-notes"`, `["__APP_ID_PATH__"] == "com/acme/fieldnotes"`.
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_render.py'` → FAIL.
- [ ] **Step 3: Implement** `render_tree` (text files = UTF-8 decodable; leftover `__[A-Z_]+__` is an error) and `make_tokens`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(init-project): render templates with tokens`.

### Task 3: Marker merge and the CLI

**Files:**
- Modify: `skills/workflow/init-project/scripts/init.py`
- Test: `skills/workflow/init-project/scripts/tests/test_merge.py`, `test_cli.py`

**Interfaces:**
- Produces:
  - `upsert_block(path: Path, key: str, body: str, anchor: str) -> bool` — inserts or replaces the marked block for `key` directly after the line containing `anchor`, indenting the block to the anchor's indentation; returns whether the file changed. Comment style picked from the extension (`.md` → HTML comment, else `#`).
  - `merge_json_hooks(path: Path, fragment: dict) -> bool` — deep-merges hook arrays without duplicating an identical entry.
  - Root anchors (exact strings present in root templates): `init-project:filters`, `init-project:jobs`, `init-project:needs`, `init-project:lefthook-pre-commit`, `init-project:lefthook-pre-push`, `init-project:agents-platforms`, `init-project:hook-platforms`.
  - Each platform template ships `templates/<type>/_root/<anchor-name>.<ext>` files; `apply_platform(repo: Path, type: str, tokens: dict) -> None` renders `templates/<type>/` (excluding `_root/`) into the platform dir and upserts every `_root/*` block at its anchor with key `<type>` (`tool:<name>` for tools).
  - CLI: `python3 init.py <android|ios|web|be|tool> --name <display> [--id <reverse-dns>] [--tool-name <name>] [--go-module <path>] [--repo <path>]`. Exit 0 on success printing created paths; exit 1 with `error: <reason>` on `InitError`. On `"empty"` repos it applies `templates/root/` first.
- [ ] **Step 1: Failing tests:**
  - `test_upsert_inserts_after_anchor_with_indent`: anchor `      # init-project:needs` gets `      # >>> init-project:tool:notes\n      - tool-notes\n      # <<< init-project:tool:notes`.
  - `test_upsert_idempotent`: second identical call returns `False`, file byte-identical.
  - `test_upsert_replaces_changed_body`: new body replaces only the marked block; text outside markers survives.
  - `test_markdown_markers`: `.md` uses `<!-- >>> init-project:tool:notes -->`.
  - `test_merge_json_hooks_no_duplicates`.
  - `test_cli_tool_twice_refuses` (Review Focus 1): run CLI twice on a temp repo; second exit code 1, message contains `tools/notes already exists`, `git status --porcelain` identical before/after the second run.
  - `test_cli_foreign_repo_refuses`: hand-written `AGENTS.md` → exit 1, message contains `not created by init-project`.
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_merge.py'` and `-p 'test_cli.py'` → FAIL.
- [ ] **Step 3: Implement** `upsert_block`, `merge_json_hooks`, `apply_platform`, `main(argv: list[str]) -> int`. All writes happen after every precondition check passes (no partial state on refusal).
- [ ] **Step 4: Run** → PASS (`test_cli.py` uses a minimal fixture template set until Tasks 4 and 8 land; point it at real templates after Task 8).
- [ ] **Step 5: Commit** `feat(init-project): marker merge and CLI`.

### Task 4: Root template

**Files (all under `skills/workflow/init-project/templates/root/`):**
- Create: `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `lefthook.yml`, `.github/workflows/ci.yml`, `.claude/settings.json`, `.codex/hooks.json`, `docs/adr/0001-record-architecture-decisions.md`, `tools/agent-hooks/platforms.conf`
- Test: `skills/workflow/init-project/scripts/tests/test_root.py`

**Interfaces:**
- Consumes: anchors from Task 3.
- Produces:
  - `AGENTS.md` sections in this order: Repo map (table with anchor `init-project:agents-platforms`), Rules (feature isolation, size limits, no secrets, comments policy summary + keep list, ADR for architecture changes), Commands, Before opening a PR (lint, tests, run `/no-comments` on the diff, update docs if architecture changed), Hooks note (Codex: trust repo hooks once in `/hooks`; lefthook and CI are the real gates; run `lefthook install` after clone).
  - `CLAUDE.md` first line exactly `@AGENTS.md`.
  - `ci.yml`: `on: pull_request` + `push: branches: [main]`; `concurrency` group `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}`, `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`; job `changes` with `dorny/paths-filter@v4` and `filters: |` containing anchor `init-project:filters`; anchor `init-project:jobs` at job level; job `ci-ok` with `if: always()`, `needs:` block list containing `changes` and anchor `init-project:needs`, step failing when `contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')`.
  - `lefthook.yml`: `glob_matcher: doublestar`; `pre-commit` with `parallel: true` and jobs `secret-guard` (refuses staged paths matching the gitignore secret patterns) and anchor `init-project:lefthook-pre-commit`; `commit-msg` job checking Conventional Commits regex `^(feat|fix|refactor|perf|test|docs|build|ci|chore|revert)(\([a-z0-9:/-]+\))?!?: .+`; `pre-push` with anchor `init-project:lefthook-pre-push`.
  - `.claude/settings.json`: PostToolUse matcher `Edit|Write` → `"${CLAUDE_PROJECT_DIR}/tools/agent-hooks/post-edit.sh"` timeout 20; Stop → `"${CLAUDE_PROJECT_DIR}/tools/agent-hooks/stop.sh"` timeout 60.
  - `.codex/hooks.json`: PostToolUse matcher `apply_patch|Edit|Write` and Stop calling the same scripts via `"$(git rev-parse --show-toplevel)/tools/agent-hooks/…"`.
  - `platforms.conf`: lines `<dir-glob>\t<lint-command-with-{file}>\t<tool-binary>`; anchor `init-project:hook-platforms`.
- [ ] **Step 1: Failing tests:** `test_root_applied_on_empty_repo` (CLI `tool` on empty repo creates every file above); `test_root_markdown_limits` (root `AGENTS.md` ≤ 150 lines); `test_ci_yaml_parses` (`ruby -ryaml -e 'YAML.load_file(ARGV[0])'` exits 0 on rendered `ci.yml` and `lefthook.yml`); `test_settings_json_valid`; `test_gitignore_patterns` (each Global Constraints pattern present).
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_root.py'` → FAIL.
- [ ] **Step 3: Write** the template files to the interface above.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(init-project): root template with rules, hooks wiring and CI skeleton`.

### Task 5: Comment hint scanner

**Files:**
- Create: `skills/workflow/init-project/templates/root/tools/agent-hooks/comment_hint.py`
- Test: `skills/workflow/init-project/scripts/tests/test_comment_hint.py`

**Interfaces:**
- Produces: `find_comments(path: str, text: str) -> list[Comment]` (`Comment = {line: int, text: str}`) and `added_comments(path: str, repo: Path) -> list[Comment]` restricted to lines added vs `HEAD` (`git diff -U0 HEAD -- <path>`, untracked file = all lines). CLI: `python3 comment_hint.py --all <dir>` prints `<file>:<line>: <comment>` for every non-keep comment under `<dir>` and exits 1 if any (used by smoke tests to prove templates are comment-free). Languages by extension: `.kt .kts .swift .ts .tsx .js .jsx .go .java` (`//`, `/* */`), `.py .sh .yml .yaml .toml` (`#`). A lexer skips string literals (`"…"`, `'…'`, `` `…` ``, Kotlin/Swift `"""…"""`, Go raw strings). Keep list from Global Constraints is excluded; shebang on line 1 excluded; first comment block in a file matching `(?i)copyright|license|spdx` excluded.
- [ ] **Step 1: Failing tests:** one per case — `test_line_comment_kotlin`, `test_block_comment_ts`, `test_url_in_string_ignored` (`val u = "https://x.y//z"`), `test_slashes_in_template_literal_ignored`, `test_swift_multiline_string_ignored`, `test_go_raw_string_ignored`, `test_directives_kept` (`// swiftlint:disable:next`, `//go:build`, `//nolint:funlen // reason`, `// biome-ignore lint/x: reason`, `// MARK: - Section`), `test_license_header_kept`, `test_shebang_kept`, `test_added_only` (committed comment not reported, new one reported with its line number).
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_comment_hint.py'` → FAIL.
- [ ] **Step 3: Implement** a single-pass character lexer per comment family.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(init-project): comment hint scanner`.

### Task 6: Hook entrypoints

**Files:**
- Create: `templates/root/tools/agent-hooks/hooklib.py`, `post-edit.sh`, `stop.sh` (under `skills/workflow/init-project/`)
- Test: `skills/workflow/init-project/scripts/tests/test_hooks.py`

**Interfaces:**
- Consumes: `added_comments` (Task 5), `platforms.conf` format (Task 4).
- Produces:
  - `edited_files(payload: dict, repo: Path) -> list[Path]`: Claude `tool_input.file_path`; Codex `tool_input.command` patch text, paths from `*** Add File: ` / `*** Update File: ` lines (`*** Delete File:` ignored); only existing files.
  - `lint_targets(files, conf) -> list[(file, command, binary)]`: first matching glob per file; files matching none are dropped.
  - `run_post_edit(payload, repo) -> (exit_code, stdout, stderr)`: lint failures → 2 with `stderr` = `<file>:<line>: <message>` lines (tool output trimmed to 40 lines) plus the comment hint; no failures but comments → 0 with stdout JSON `{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "<hint>"}}`; missing binary → 0 with `note: <binary> not installed, skipped`.
  - Hint text (exact first line): `New comments in <file>: keep only keep-list comments (see AGENTS.md "Comments"); otherwise delete and make the code say it.` followed by `  L<n>: <comment>` lines (max 10).
  - `run_stop(payload, repo)`: if `stop_hook_active` → 0; lint every changed file (`git diff --name-only HEAD` + untracked) per platform; failures → 2; if any added comments → stdout JSON with `decision` absent and a `systemMessage` reminding `/no-comments` before opening a PR.
  - Shell wrappers: `exec python3 "$(dirname "$0")/hooklib.py" post-edit` / `stop`, payload on stdin.
- [ ] **Step 1: Failing tests** (temp repo, `platforms.conf` pointing at a fake lint script that fails when the file contains `BAD`):
  - `test_claude_write_payload`, `test_codex_patch_multiple_files` (Review Focus 5: add + update + delete + `README.md` outside platforms → only the existing platform files linted).
  - `test_lint_failure_exits_2_with_locations`.
  - `test_comment_hint_is_additional_context_not_block`.
  - `test_missing_binary_does_not_block` (Review Focus 4).
  - `test_stop_respects_stop_hook_active`.
  - `test_file_outside_platforms_noop`: exit 0, empty output.
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_hooks.py'` → FAIL.
- [ ] **Step 3: Implement** `hooklib.py` with a `__main__` dispatch on `post-edit` / `stop`; wrappers `chmod 755`.
- [ ] **Step 4: Run** → PASS; also `shellcheck templates/root/tools/agent-hooks/*.sh` → no output.
- [ ] **Step 5: Commit** `feat(init-project): post-edit and stop hooks for Claude and Codex`.

### Task 7: no-comments skill and reviewer agent

**Files (under `skills/workflow/init-project/templates/root/`):**
- Create: `.agents/skills/no-comments/SKILL.md`, `.claude/agents/comment-reviewer.md`, `.codex/agents/comment-reviewer.toml`, symlink `.claude/skills/no-comments -> ../../.agents/skills/no-comments`
- Create: `skills/workflow/init-project/references/comments.md`
- Modify: `THIRD-PARTY.md` (add a "Forked into repo" note with the credit line)
- Test: `skills/workflow/init-project/scripts/tests/test_root.py` (extend)

**Interfaces:**
- Produces: project skill `no-comments` (frontmatter `name: no-comments`, description starting "Use when"), reviewer named `comment-reviewer` in both harnesses. Content follows pstack's `no-comments` steps 1–6 and `comment-sicko`'s keep list and `MUST KILL` flags, with these changes: no poteto-mode/architect/how/why references (replace with "read the surrounding code and the dependency's docs"); keep list = Global Constraints list; reviewer is read-only and returns file, deletions, `MUST KILL` lines, skips; the main agent applies deletions and fixes. Credit line from Global Constraints at the end of both files. `references/comments.md` holds the policy text that platform docs link to.
- [ ] **Step 1: Failing tests:** `test_no_comments_skill_frontmatter` (name, description ≤ 1024, starts "Use when"); `test_reviewer_present_for_both_harnesses` (Claude file has frontmatter `name: comment-reviewer`; Codex TOML has `name = "comment-reviewer"` and `description = ` lines plus the instructions key that the current Codex subagents doc names — check https://developers.openai.com/codex/subagents before writing, `tomllib` is unavailable on 3.9 so assert by line); `test_claude_skill_symlink_resolves`; `test_credit_line_present`.
- [ ] **Step 2: Run** `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests -p 'test_root.py'` → FAIL.
- [ ] **Step 3: Write** the files; `render_tree` must preserve the symlink (extend Task 2's implementation and add `test_symlink_preserved` to `test_render.py`).
- [ ] **Step 4: Run** all tests: `python3 -m unittest discover -s skills/workflow/init-project/scripts/tests` → PASS.
- [ ] **Step 5: Commit** `feat(init-project): no-comments skill and comment-reviewer forked from pstack`.

### Task 8: tool platform template (Go)

**Files (under `skills/workflow/init-project/templates/tool/`):**
- Create: `go.mod` (`module __GO_MODULE__`, `go 1.27`), `cmd/__TOOL_NAME__/main.go`, `internal/cli/root.go`, `internal/notes/command.go`, `internal/notes/command_test.go`, `internal/notes/note.go`, `internal/notes/store.go`, `internal/notes/store_test.go`, `internal/notes/service.go`, `internal/notes/service_test.go`, `.golangci.yml`, `.goreleaser.yaml`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/CODING_CONVENTION.md`, `docs/TESTING.md`, `docs/ADDING_A_FEATURE.md`
- Create `_root/` blocks: `filters.yml` (`tool-__TOOL_NAME__: ['tools/__TOOL_NAME__/**']`), `jobs.yml` (job `tool-__TOOL_NAME__`: `needs: changes`, `if: needs.changes.outputs.tool-__TOOL_NAME__ == 'true'`, `defaults.run.working-directory: tools/__TOOL_NAME__`, `actions/setup-go` with `go-version-file`, `golangci/golangci-lint-action` pinned to v2.16, `go test ./...`), `needs.yml`, `lefthook-pre-commit.yml` (gofmt + `golangci-lint run --new-from-rev=HEAD` on staged `tools/__TOOL_NAME__/**/*.go`, `root: tools/__TOOL_NAME__/`), `lefthook-pre-push.yml` (`go test ./...`), `agents-platforms.md` (repo-map row), `hook-platforms.conf` (`tools/__TOOL_NAME__/**/*.go\tgolangci-lint run --path-mode=abs {file}\tgolangci-lint`; builder may substitute a faster per-file command if this exceeds 3 s), `.claude/rules/tool-__TOOL_NAME__.md` with `paths: ["tools/__TOOL_NAME__/**"]` (rendered as a normal file, not an anchor block)
- Create: `skills/workflow/init-project/platforms/tool/README.md`

**Interfaces:**
- Consumes: `apply_platform` (Task 3).
- Produces the reference layout later plans mirror:
  - Example feature `notes`: `Note{ID string; Text string; CreatedAt time.Time}`; `Store` interface `{List(ctx) ([]Note, error); Add(ctx, Note) error; Delete(ctx, id string) error}`; `FileStore` (JSON file at `$XDG_DATA_HOME/__TOOL_NAME__/notes.json`) and `MemoryStore` for tests; `Service` with `NewService(store Store, clock func() time.Time, ids func() string)`; cobra commands `notes add <text>`, `notes list`, `notes rm <id>`; output via `cmd.OutOrStdout()`.
  - `.golangci.yml` `version: "2"`: enable `funlen` (lines 60, statements 40), `gocognit` (15), `cyclop` (10), `nestif`, `gocritic` with `commentedOutCode`, `revive` with `argument-limit` 7 and `exported`/`package-comments` disabled, `lll` off; `max-same-issues: 0`.
  - Docs follow spec section 7; `ADDING_A_FEATURE.md` is a numbered recipe reproducing `notes` for a new name; `AGENTS.md` ≤ 100 lines.
- [ ] **Step 1: Failing tests** (Go, in template): `TestServiceAddAssignsIdAndTime`, `TestServiceDeleteUnknownIdReturnsErrNotFound`, `TestFileStoreRoundTrip` (temp dir), `TestNotesListPrintsNewestFirst` (cobra command with `MemoryStore`, captured output).
- [ ] **Step 2: Run** `python3 scripts/init.py tool --name Notes --tool-name notes --go-module example.com/notes --repo $TMP` then `cd $TMP/tools/notes && go test ./...` → FAIL (types missing).
- [ ] **Step 3: Implement** the Go sources to the interfaces; no comments in any file.
- [ ] **Step 4: Run** `go test ./...` → PASS; `golangci-lint run` → 0 issues (install golangci-lint v2.16 first, with the owner's approval: `brew install golangci-lint`); `python3 $TMP/tools/agent-hooks/comment_hint.py --all $TMP/tools/notes` → exit 0.
- [ ] **Step 5: Point `test_cli.py` at the real templates**, run the whole Python suite → PASS.
- [ ] **Step 6: Commit** `feat(init-project): tool platform template with notes example`.

### Task 9: smoke.sh

**Files:**
- Create: `skills/workflow/init-project/scripts/smoke.sh`

**Interfaces:**
- Produces: `smoke.sh [type…]` (default: every type with a template dir). For each type: new temp git repo → `init.py` → the platform's PR-CI commands from `platforms/<type>/README.md` "Smoke" section → hook checks: write a file with a lint error and pipe a Claude payload into `post-edit.sh` (expect exit 2); write a file with `// explain` and pipe again (expect exit 0 and `additionalContext`); YAML check of `ci.yml`/`lefthook.yml`; `lefthook validate` if lefthook is installed; `comment_hint.py --all <platform dir>` exits 0. Prints `PASS <type>` / `FAIL <type>: <step>`; exits non-zero on any failure; deletes temp dirs on success, keeps and prints the path on failure.
- [ ] **Step 1: Run** `skills/workflow/init-project/scripts/smoke.sh tool` before writing it → fails (missing file).
- [ ] **Step 2: Write** the script; per-type commands are read from a fenced `sh` block under `## Smoke` in `platforms/<type>/README.md` (single source shared with the docs).
- [ ] **Step 3: Run** `smoke.sh tool` → `PASS tool`; `shellcheck scripts/smoke.sh` → clean.
- [ ] **Step 4: Commit** `test(init-project): smoke test that generates and checks each platform`.

### Task 10: SKILL.md, references and repo wiring

**Files:**
- Create: `skills/workflow/init-project/SKILL.md`, `skills/workflow/init-project/references/root.md`
- Modify: `README.md` (index under a new `### workflow` entry), run `scripts/install.sh`

**Interfaces:**
- `SKILL.md` frontmatter: `name: init-project`; description starts "Use when the user wants to start a new app, website, backend or CLI project in a product monorepo, or add a platform (android, ios, web, be, tool) to a repo created by init-project." plus triggers `"init project"`, `"tạo project mới"`, `"khởi tạo dự án"`, `"thêm platform"`, `"scaffold"`, `"/init-project android"`. Body: the 6-step flow from spec section 11, the refusal rule, the table "type → platforms/<type>/README.md", the rule "run `scripts/smoke.sh <type>` before committing any template change", and the hand-off to `release` (read `release/platforms/<type>/setup.md` when that skill exists; until plan 5 lands, say release setup is pending).
- `references/root.md`: what the root contains, the anchor list, how to add a new anchor safely.
- [ ] **Step 1: Run** `scripts/validate.sh` → passes before and after adding SKILL.md (new skill validated).
- [ ] **Step 2: Write** the files.
- [ ] **Step 3: Run** `scripts/validate.sh` → PASS; `scripts/install.sh --dry-run` lists `init-project` for both harnesses; then `scripts/install.sh`.
- [ ] **Step 4: Dry run as a user**: in a fresh temp dir, `git init`, ask the agent "/init-project tool" in a new session (owner does this) or follow SKILL.md manually; confirm it asks only name/module, generates, and `smoke.sh tool` passes.
- [ ] **Step 5: Commit** `feat(init-project): skill entry point and docs`.
