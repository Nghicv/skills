#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat >&2 <<'EOF'
Usage: tag_local_release.sh [--check] [--dry-run] [--env-file FILE] [--remote NAME] <prefix> <version> [build]

Tags HEAD as <prefix>/local/v<version>[-b<build>] and pushes the tag.
  --check     only verify: clean tree, HEAD pushed, tag free or already on HEAD
  --dry-run   print what would happen, change nothing
  --env-file  read RELEASE_TAG from this file when it is not set in the environment
  --remote    remote to verify against and push to (default: origin)
RELEASE_TAG=false turns tagging off. <prefix> may be empty ("") for tags local/v<version>.
EOF
  exit 2
}

check_only=false
dry_run=false
env_file=""
remote="origin"

while [ $# -gt 0 ]; do
  case "$1" in
    --check) check_only=true; shift ;;
    --dry-run) dry_run=true; shift ;;
    --env-file) [ $# -ge 2 ] || usage; env_file="$2"; shift 2 ;;
    --remote) [ $# -ge 2 ] || usage; remote="$2"; shift 2 ;;
    -h|--help) usage ;;
    --) shift; break ;;
    -*) echo "Unknown option $1" >&2; usage ;;
    *) break ;;
  esac
done

[ $# -ge 2 ] && [ $# -le 3 ] || usage
prefix="$1"
version="${2#v}"
build="${3:-}"

die() { echo "tag_local_release: $*" >&2; exit 1; }

grep -Eq '^[0-9]+(\.[0-9]+){1,2}([-+][0-9A-Za-z.-]+)?$' <<<"$version" \
  || die "version '$version' is not x.y or x.y.z"
[ -z "$build" ] || grep -Eq '^[0-9]+$' <<<"$build" || die "build '$build' is not a number"
case "$prefix" in
  */*|*' '*) die "prefix '$prefix' must be one path segment, e.g. ios or my-tool" ;;
esac

release_tag="${RELEASE_TAG:-}"
if [ -z "$release_tag" ] && [ -n "$env_file" ] && [ -f "$env_file" ]; then
  release_tag="$(sed -n 's/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}RELEASE_TAG[[:space:]]*=[[:space:]]*//p' "$env_file" \
    | tail -n 1 | sed 's/[[:space:]]*#.*$//; s/[[:space:]]*$//' | tr -d "\"'" | tr '[:upper:]' '[:lower:]')"
fi

release_tag="$(tr '[:upper:]' '[:lower:]' <<<"$release_tag")"
case "$release_tag" in
  0|no|off) release_tag=false ;;
esac

tag="${prefix:+$prefix/}local/v$version${build:+-b$build}"

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || die "not inside a git repository"
cd "$(git rev-parse --show-toplevel)"

dirty="$(git status --porcelain | grep -v '\.DS_Store$' || true)"
[ -z "$dirty" ] || die "the tree is not clean; commit or stash first:
$dirty"

git remote get-url "$remote" >/dev/null 2>&1 || die "no remote '$remote'"
git fetch --quiet "$remote" || die "git fetch $remote failed"
head="$(git rev-parse HEAD)"
[ -n "$(git branch -r --contains "$head" --list "$remote/*")" ] \
  || die "HEAD $head is on no branch of $remote; push it first"

local_target="$(git rev-parse -q --verify "refs/tags/$tag^{commit}" || true)"
remote_target="$(git ls-remote --tags "$remote" "refs/tags/$tag^{}" | cut -f1)"
[ -n "$remote_target" ] || remote_target="$(git ls-remote --tags "$remote" "refs/tags/$tag" | cut -f1)"
for target in "$local_target" "$remote_target"; do
  [ -z "$target" ] || [ "$target" = "$head" ] || die "tag $tag already exists on $target, not on HEAD $head"
done

if [ "$check_only" = true ]; then
  echo "ok: HEAD $head is clean and pushed to $remote; local release tag will be $tag"
  [ "$release_tag" != false ] || echo "note: RELEASE_TAG=false, the tag will not be created"
  exit 0
fi

if [ "$release_tag" = false ]; then
  echo "RELEASE_TAG=false: not tagging $head"
  exit 0
fi

if [ "$dry_run" = true ]; then
  echo "dry run: would tag $head as $tag and push it to $remote"
  exit 0
fi

[ -n "$local_target" ] || git tag -a "$tag" -m "Local release ${prefix:+$prefix }v$version${build:+ build $build}" "$head"
[ -n "$remote_target" ] || git push --quiet "$remote" "refs/tags/$tag"
echo "tagged $head as $tag on $remote"
