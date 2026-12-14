# tools/__TOOL_NAME__

Go command line tool. Cobra for commands, one package per feature, a single composition root.

`cmd/__TOOL_NAME__/main.go` → `internal/cli` (root command, wiring) → `internal/<feature>` (command → service → store)

## Where new code goes

| You are adding | Put it in |
| --- | --- |
| A new feature (group of commands) | new package `internal/<feature>/`, copied from `internal/notes/` |
| A command for an existing feature | `internal/<feature>/command.go` |
| Business rules | `internal/<feature>/service.go` (no cobra, no `os`, no I/O) |
| Persistence or a remote API | `internal/<feature>/store.go` behind the feature's `Store` interface |
| Wiring a new feature into the binary | `internal/cli/root.go`: build its store and service in `LiveDeps`, add its command in `NewRootCommand` |
| Code two features both need | `internal/<shared-name>/` only once the second feature needs it |

A feature package never imports another feature package. `cmd/` contains `main` and nothing else.

## Commands

Run inside `tools/__TOOL_NAME__/`.

| What | Command |
| --- | --- |
| Lint | `golangci-lint run` |
| Format | `gofmt -w .` |
| Test | `go test ./...` |
| Run | `go run ./cmd/__TOOL_NAME__ notes list` |
| Release build (local) | `goreleaser build --snapshot --clean` |

## Rules

- Constructor injection: services take their store, clock and id generator as arguments. No package-level state,
  no `init()` doing work.
- Errors: return them, wrap with `fmt.Errorf("verb object: %w", err)`, compare with `errors.Is`. Sentinel errors
  live in the feature's `note.go`-style model file. Only `main` prints errors and picks the exit code.
- Output goes to `cmd.OutOrStdout()` so tests can capture it.
- Size: file 400 lines, function 60 lines, 7 parameters (golangci-lint `revive`, `funlen`).
- No comments outside the keep list in the root `AGENTS.md`. `gocritic commentedOutCode` fails on dead code.

## Docs

- `docs/ARCHITECTURE.md` layers, dependencies, data flow.
- `docs/CODING_CONVENTION.md` naming, errors, concurrency, style.
- `docs/TESTING.md` what to test where, fakes, commands.
- `docs/ADDING_A_FEATURE.md` step by step recipe.
