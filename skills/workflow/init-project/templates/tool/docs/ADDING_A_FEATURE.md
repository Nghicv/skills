# Adding a feature: tools/__TOOL_NAME__

The example feature is `notes`. To add a feature called `tasks`:

1. Create `internal/tasks/` with the same files as `internal/notes/`: `task.go` (model and sentinel errors),
   `service.go`, `store.go`, `command.go`.
2. Write the service tests first in `internal/tasks/service_test.go` with a `MemoryStore` and a fixed clock. Run
   `go test ./internal/tasks` and watch them fail.
3. Implement `Service` with `NewService(store Store, now func() time.Time, newID func() string)`. No cobra, no file
   access in the service.
4. Implement `Store` (`FileStore` for real data under the data dir, `MemoryStore` for tests). Test the file store on
   `t.TempDir()`.
5. Implement `NewCommand(service *Service) *cobra.Command` with one unexported builder per subcommand. Print with
   `cmd.OutOrStdout()`. Add command tests that capture output.
6. Wire it in `internal/cli/root.go`: build the store and service in `LiveDeps`, add the field to `Deps`, call
   `root.AddCommand(tasks.NewCommand(deps.Tasks))`.
7. Run `gofmt -w .`, `golangci-lint run`, `go test ./...`.
8. If the feature adds a dependency or a new kind of package, add an ADR in the repo's `docs/adr/` and update
   `docs/ARCHITECTURE.md`.

Do not import `internal/notes` from `internal/tasks`. If both need the same code, move it to a new package named for
what it does once the second use exists.
