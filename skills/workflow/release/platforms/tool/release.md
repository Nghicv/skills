# Tool: build, publish, fix

Run from the platform root.

## Preflight

- Version chosen with the owner (semver; breaking CLI changes bump the major).
- `go test ./...` and `golangci-lint run` pass on the commit.
- Clean, pushed commit: the router's `tag_local_release.sh --check <prefix> <version>`.

## Build (no writes)

```bash
scripts/release.sh <prefix>/local/v<version>
```

Shows the archives, checksums and the cask it would publish. Run a built binary (`dist/<tool>_<os>_<arch>*/<tool>
--version` or the matching archive) and check it prints the version.

## Publish (with approval)

Plan for the owner: tag `<prefix>/local/v<version>` on the commit, GitHub release with the listed assets, tap push
(when `HOMEBREW_TAP_REPO` is set). After a yes:

```bash
<release-skill-dir>/scripts/tag_local_release.sh --env-file .env <prefix> <version>
HOMEBREW_TAP_REPO=<owner>/<tap> scripts/release.sh <prefix>/local/v<version> --publish   # drop the variable without a tap
```

`release.sh` rebuilds from the tagged commit and runs `gh release create --verify-tag`, which refuses when the tag is
not on GitHub. Release notes are GitHub's generated notes; in a monorepo they list every merged PR since the previous
release, so trim them to this tool's changes (`gh release edit <tag> --notes-file <file>`) before telling the owner.

CI path: after approval `git tag <prefix>/v<version> && git push origin <prefix>/v<version>`, then `gh run watch`.

## Check

`gh release view <tag>` shows every archive and `checksums.txt`; with a tap, `brew update && brew info
<owner>/<tap>/<tool>` shows the new version.

## Fix a bad release

- Wrong assets: `gh release delete <tag>` (with approval) keeps the git tag; fix and publish again. Users who
  already downloaded keep the old binary.
- Broken binary: ship a patch version. Do not move or reuse a published tag.
- Tap points at a bad version: publish the fix; the tap follows.
