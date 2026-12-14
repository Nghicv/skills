# Platform: tool (Go command line tool)

Folder: `tools/<tool-name>/`. Several tools per repo are allowed; each gets its own CI job, lefthook jobs and
`.claude/rules/tool-<tool-name>.md`.

## Ask the owner

- Display name (`--name`), used in help text.
- Tool name (`--tool-name`, the binary and folder name). Default: the display name in kebab case.
- Go module path (`--go-module`), e.g. `github.com/<owner>/<repo>/tools/<tool-name>`. Default:
  `example.com/<tool-name>`; tell the owner to set a real one before publishing.

## Generate

```sh
python3 <skill-dir>/scripts/init.py tool --name "<Display Name>" --tool-name <tool-name> --go-module <module>
```

## Toolchain

Go 1.27+, golangci-lint v2.16 (`brew install golangci-lint`), goreleaser v2 for releases, lefthook.
Install only with the owner's approval.

## What it creates

- `tools/<tool-name>/` with `cmd/`, `internal/cli` (composition root), `internal/notes` (example feature), docs,
  `.golangci.yml`, `.goreleaser.yaml`.
- Root blocks: CI filter + job + `ci-ok` need, lefthook gofmt/lint (pre-commit) and tests (pre-push), repo map entry
  in `AGENTS.md`, hook lint command in `tools/agent-hooks/platforms.conf`, `.claude/rules/tool-<tool-name>.md`.

## Smoke

Run from the generated tool folder by `scripts/smoke.sh`. `golangci-lint` runs only when installed.

```sh smoke
go mod verify
go vet ./...
go test -count=1 ./...
test -z "$(gofmt -l .)"
if command -v golangci-lint >/dev/null; then golangci-lint run; fi
```

## Probe

`smoke.sh` writes these into the generated folder to check the post-edit hook. First line is the path, the rest
is the content. The lint probe must fail the platform's lint; the comment probe must pass lint and contain one
comment outside the keep list.

```text lint-probe
internal/notes/probe.go
package notes
func  probe( ) int { return 1 }
```

```text comment-probe
internal/notes/probe.go
package notes

func Probe() int {
	return 1 // explain the number
}
```
