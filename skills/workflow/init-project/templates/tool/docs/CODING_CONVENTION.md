# Coding convention: tools/__TOOL_NAME__

## Naming

- Packages: short lowercase nouns named after the feature (`notes`, `sync`), never `utils`, `common`, `helpers`.
- Constructors: `NewService`, `NewFileStore`, `NewCommand`. Unexported command builders: `newAddCommand`.
- Interfaces are defined where they are used (the feature package), named for the role (`Store`), and stay small.
- Tests: `Test<Type><Behaviour>`, for example `TestServiceDeleteUnknownIdReturnsErrNotFound`.

## Structure

- One feature per package under `internal/`. Inside it: model file, `service.go`, `store.go`, `command.go`.
- Pass `context.Context` as the first argument to anything that does I/O.
- Time and ids are injected (`func() time.Time`, `func() string`); never call `time.Now()` inside a service.

## Errors

- Wrap with context: `fmt.Errorf("add note: %w", err)`. Do not log and return the same error.
- Sentinel errors (`ErrNotFound`) for conditions callers branch on; check with `errors.Is`.
- `errorlint` enforces `errors.Is`/`errors.As` and `%w`.

## Concurrency

- Stores guard shared state with a `sync.Mutex` field next to the data.
- Goroutines are started only by code that also waits for them; pass the context down.

## Limits (enforced by golangci-lint)

| Limit | Value | Linter |
| --- | --- | --- |
| File length | 400 lines | revive `file-length-limit` |
| Function length | 60 lines / 40 statements | funlen |
| Parameters | 7 | revive `argument-limit` |
| Cognitive complexity | 15 | gocognit |
| Cyclomatic complexity | 10 | cyclop |

## Comments

None, except the keep list in the root `AGENTS.md` (license, public API contract, external constraint with a link,
tool directives such as `//nolint:<linter> // reason` and `//go:`). If code needs explaining, rename or extract.
