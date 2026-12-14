# Tool release setup

```bash
S="$(ls -d ~/.claude/skills/release ~/.agents/skills/release 2>/dev/null | head -1)"
```

## 1. Find the platform root and tag prefix

- Monorepo (root `AGENTS.md` contains `init-project:root`, or the tool lives in `tools/<name>/`): root
  `tools/<name>`, prefix `<name>`.
- Otherwise the folder holding `go.mod` and `.goreleaser.yaml` (usually `.`), prefix the tool's binary name.
- A repo that already publishes with goreleaser on plain `v*` tags: keep it, record "native goreleaser, tags `v*`" in
  the runbook, skip steps 2–3, and release with its existing flow (`goreleaser release --clean` on a pushed tag).

## 2. goreleaser config

In `<platform root>/.goreleaser.yaml` (init-project's tool template already has builds, archives, checksum):

1. Replace any `release:` and `changelog:` blocks with `$S/platforms/tool/templates/goreleaser-release.yaml`
   (both disabled: `release.sh` publishes with `gh`).
2. Homebrew (ask the owner; optional): append `$S/platforms/tool/templates/goreleaser-homebrew.yaml` and replace
   `__TOOL_NAME__`, `__TAP_OWNER__`/`__TAP_REPO__` (the tap, e.g. `<owner>/homebrew-tap`), `__REPO_OWNER__`/
   `__REPO_NAME__` (this repo), `__TOOL_DESCRIPTION__`. `skip_upload: true` makes goreleaser only write
   `dist/homebrew/Casks/<tool>.rb`; `release.sh` pushes it. The tap repo must exist (owner step). Binaries are
   unsigned: macOS quarantines them on install unless the cask adds a `hooks.post.install` that removes the
   quarantine attribute, as goreleaser's cask docs show; tell the owner and let them choose.
3. `goreleaser check` passes.

## 3. Wrapper script

`mkdir -p scripts && cp $S/platforms/tool/templates/release.sh scripts/ && chmod +x scripts/release.sh` in the
platform root. Check `dist/` is gitignored.

## 4. Local secrets

Local publishing uses the owner's `gh auth` session; `.env` (gitignored) holds only `RELEASE_TAG` when wanted. The tap
push runs when `HOMEBREW_TAP_REPO=<owner>/homebrew-tap` is set in the environment of `release.sh`; record the value in
the runbook.

## 5. Runbook

Write `<platform root>/docs/release-runbook.md` from `$S/templates/release-runbook.md`: platform root, tag prefix,
env file `.env`, tap repo, CI workflow (or "none"), quirks.

## 6. CI release (optional, ask the owner; default no)

1. `cp $S/platforms/tool/templates/release-tool.yml .github/workflows/release-<prefix>.yml`, replace
   `__TAG_PREFIX__` and `__PLATFORM_ROOT__`.
2. Homebrew: repository variable `HOMEBREW_TAP_REPO`, secret `HOMEBREW_TAP_TOKEN` (fine-grained token with contents
   write on the tap only). The workflow's own `github.token` cannot push to another repo.
3. Release: push `<prefix>/v<version>`; the workflow builds and publishes.

## 7. Verify

`goreleaser check`; `scripts/release.sh <prefix>/v0.0.0` builds into `dist/` and publishes nothing; the CI workflow
parses (`ruby -ryaml -e 'YAML.load_file(ARGV[0])' <file>`).
