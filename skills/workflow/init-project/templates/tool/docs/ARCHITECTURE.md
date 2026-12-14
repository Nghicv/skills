# Architecture: tools/__TOOL_NAME__

## Layout

```
cmd/__TOOL_NAME__/main.go     entry point: signal context, build deps, run root command, exit code
internal/cli/root.go          composition root: LiveDeps builds stores and services; NewRootCommand adds feature commands
internal/notes/               one feature, everything it needs
  note.go                     model and sentinel errors
  service.go                  business rules; depends on Store, a clock and an id generator
  store.go                    Store interface, FileStore (JSON file), MemoryStore (tests and dry runs)
  command.go                  cobra commands; parse args, call the service, print
  *_test.go                   tests next to the code
```

## Dependencies

```
main → cli → notes.command → notes.Service → notes.Store ← notes.FileStore
```

- Arrows point one way. `Service` does not know about cobra, files or the terminal.
- `cli` is the only package that knows every feature. Features do not import each other.
- Third-party packages: cobra (commands) and testify (tests). Adding another needs an ADR.

## Data flow for `__TOOL_NAME__ notes add "Buy milk"`

1. `main` creates a context cancelled on Ctrl-C and calls `cli.LiveDeps()`.
2. `LiveDeps` resolves the data dir (`$XDG_DATA_HOME/__TOOL_NAME__` or `~/.local/share/__TOOL_NAME__`) and builds a
   `FileStore` and `Service`.
3. Cobra routes to `notes add`, which calls `Service.Add` with the joined args.
4. `Service.Add` trims and validates the text, stamps id and time, and saves through the store.
5. The command prints the new id. Errors bubble back to `main`, which prints `error: …` and exits 1.

## Decisions

Structural changes are recorded in the repo's `docs/adr/`. Update this file in the same change.
