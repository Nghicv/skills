#!/usr/bin/env bash
set -euo pipefail

blocked=()
for path in "$@"; do
  name=$(basename "$path")
  case "$name" in
    .env.example) continue ;;
    *.jks | *.keystore | *.p8 | *.p12 | service-account*.json | .env | .env.* | .dev.vars)
      blocked+=("$path")
      ;;
  esac
done

if ((${#blocked[@]})); then
  printf 'secret-guard: these files must not be committed:\n' >&2
  printf '  %s\n' "${blocked[@]}" >&2
  printf 'Keep them outside the repo or in GitHub Secrets.\n' >&2
  exit 1
fi
