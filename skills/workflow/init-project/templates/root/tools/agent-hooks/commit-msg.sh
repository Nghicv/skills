#!/usr/bin/env bash
set -euo pipefail

subject=$(head -n 1 "$1")
pattern='^(feat|fix|refactor|perf|test|docs|build|ci|chore|revert)(\([a-z0-9:/-]+\))?!?: .+'

if [[ "$subject" =~ $pattern || "$subject" == Merge\ * || "$subject" == Revert\ \"* ]]; then
  exit 0
fi
if [[ "$subject" == fixup!\ * || "$subject" == squash!\ * || "$subject" == amend!\ * ]]; then
  exit 0
fi

printf 'commit-msg: "%s" is not a Conventional Commit.\n' "$subject" >&2
printf 'Use: <type>(<scope>): <summary>, type one of feat fix refactor perf test docs build ci chore revert.\n' >&2
exit 1
