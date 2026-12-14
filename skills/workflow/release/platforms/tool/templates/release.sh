#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: scripts/release.sh <git tag> [--publish]   e.g. my-tool/v1.2.0, my-tool/local/v1.2.0, v1.2.0" >&2
  exit 2
}

[ $# -ge 1 ] && [ $# -le 2 ] || usage
tag="$1"
publish=false
if [ $# -eq 2 ]; then
  [ "$2" = --publish ] || usage
  publish=true
fi

version="${tag##*/}"
version="${version#v}"
grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+([-+][0-9A-Za-z.-]+)?$' <<<"$version" || {
  echo "release.sh: cannot read a semver version from tag '$tag'" >&2
  exit 1
}

cd "$(dirname "$0")/.."

RELEASE_GIT_TAG="$tag" GORELEASER_CURRENT_TAG="v$version" goreleaser release --clean --skip=validate

shopt -s nullglob
assets=(dist/*.tar.gz dist/*.zip dist/checksums.txt)
casks=(dist/homebrew/Casks/*.rb)
project="$(sed -n 's/^project_name:[[:space:]]*//p' .goreleaser.yaml | head -n 1)"

if [ "$publish" = false ]; then
  echo "Built ${project:-release} $version for $tag:"
  printf '  %s\n' "${assets[@]}" "${casks[@]}"
  echo "Nothing published. Re-run with --publish after approval."
  exit 0
fi

[ "${#assets[@]}" -gt 0 ] || { echo "release.sh: no archives in dist/" >&2; exit 1; }
gh release create "$tag" --verify-tag --title "${project:-$tag} v$version" --generate-notes "${assets[@]}"

if [ "${#casks[@]}" -gt 0 ] && [ -n "${HOMEBREW_TAP_REPO:-}" ]; then
  tap="$(mktemp -d)"
  trap 'rm -rf "$tap"' EXIT
  if [ -n "${HOMEBREW_TAP_TOKEN:-}" ]; then
    git clone --quiet --depth 1 "https://x-access-token:${HOMEBREW_TAP_TOKEN}@github.com/${HOMEBREW_TAP_REPO}.git" "$tap"
  else
    gh repo clone "$HOMEBREW_TAP_REPO" "$tap" -- --quiet --depth 1
  fi
  mkdir -p "$tap/Casks"
  cp "${casks[@]}" "$tap/Casks/"
  git -C "$tap" add Casks
  if git -C "$tap" diff --cached --quiet; then
    echo "Homebrew tap already up to date"
  else
    git -C "$tap" -c user.name="${GIT_AUTHOR_NAME:-release}" -c user.email="${GIT_AUTHOR_EMAIL:-release@users.noreply.github.com}" \
      commit --quiet -m "${project:-cask} $version"
    git -C "$tap" push --quiet
    echo "Homebrew tap ${HOMEBREW_TAP_REPO} updated"
  fi
fi
