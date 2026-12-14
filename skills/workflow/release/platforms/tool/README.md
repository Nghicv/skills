# Tool release (Go CLI, goreleaser)

Build a Go tool for every target with goreleaser and publish a GitHub release, optionally a Homebrew cask in a tap.

| Situation | Read |
| --- | --- |
| No runbook yet, tool lacks `scripts/release.sh`, tap or CI wanted | `setup.md` |
| Build, publish, tap, fix a bad release | `release.md` |

## Why a wrapper script

Tags here are prefixed (`<tool>/v1.2.0`) so several tools share one repo. Open-source goreleaser cannot read them:
it fails with `failed to parse tag '<tool>/v1.2.0' as semver`, and its `monorepo.tag_prefix` option is GoReleaser Pro
only. So `scripts/release.sh` (template `templates/release.sh`) runs goreleaser with `GORELEASER_CURRENT_TAG=v<version>`
and `--skip=validate` to build archives, checksums and the cask, with goreleaser's own GitHub release and changelog
turned off, then publishes with `gh release create <prefixed tag> --verify-tag`. The real git tag is the only tag
on GitHub; no bare `v1.2.0` is created.

A single-tool repo that already releases with plain `v*` tags and goreleaser's own publishing keeps doing that; setup
records it in the runbook and this wrapper is not added.

## Tags

| Release | GitHub release tag | Created by |
| --- | --- | --- |
| local (default) | `<tool>/local/v<version>` | `tag_local_release.sh`, before `release.sh --publish` |
| CI | `<tool>/v<version>` | the owner pushing it; `release-<tool>.yml` publishes |

The GitHub release needs its tag on the remote, so for tools the local tag comes before publishing. With
`RELEASE_TAG=false` a local release can only build (`release.sh` without `--publish`).
