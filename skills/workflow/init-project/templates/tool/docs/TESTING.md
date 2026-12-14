# Testing: tools/__TOOL_NAME__

| Layer | What to test | How |
| --- | --- | --- |
| Service | every rule and error path | `MemoryStore`, fixed clock and ids |
| Store | round trip, missing file, not found | `FileStore` on `t.TempDir()` |
| Command | args parsing and printed output | `NewCommand(service)` with `SetArgs`, `SetOut` into a buffer |

- Tests live next to the code as package `<feature>_test` and use only the exported API.
- Use fakes (`MemoryStore`) instead of mocking libraries.
- Assertions with testify: `require` for preconditions, `assert` for the result.
- Arrange, act, assert separated by one blank line each; one behaviour per test.
- Use `t.Context()` for contexts and `t.TempDir()` for files.

Commands, inside `tools/__TOOL_NAME__/`:

```sh
go test ./...
go test -race -count=1 ./...
go test -run TestService ./internal/notes
```

CI runs `golangci-lint` and `go test -race ./...` on every PR that touches this folder.
