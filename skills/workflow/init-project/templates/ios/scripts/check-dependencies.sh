#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

status=0

fail() {
  echo "$1: $2" >&2
  status=1
}

products() {
  tr '\n' ' ' < "$1" \
    | grep -oE '\.product\( *name: *"[^"]+", *package: *"[^"]+"' \
    | sed -E 's/.*name: *"([^"]+)", *package: *"([^"]+)".*/\1 \2/' || true
}

if grep -q '\.package(' Packages/Core/Package.swift; then
  fail Packages/Core/Package.swift "Core must not depend on other packages"
fi

while read -r name package; do
  [ -z "$package" ] || [ "$package" = Core ] || fail Packages/DesignSystem/Package.swift "DesignSystem may depend on Core only, found $package/$name"
done < <(products Packages/DesignSystem/Package.swift)

for manifest in Packages/Features/*/Package.swift; do
  feature=$(basename "$(dirname "$manifest")")
  while read -r name package; do
    case "$package" in "" | Core | DesignSystem | "$feature") continue ;; esac
    case "$name" in *Interface | *Testing) continue ;; esac
    fail "$manifest" "uses $package/$name; another feature is reachable only through ${package}Interface (or ${package}Testing in tests)"
  done < <(products "$manifest")
done

exit "$status"
