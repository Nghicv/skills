#!/usr/bin/env bash
set -uo pipefail

SKILL="$(cd "$(dirname "$0")/.." && pwd)"

platform_dir() {
  case "$1" in
    tool) echo "tools/notes" ;;
    be) echo "api" ;;
    *) echo "$1" ;;
  esac
}

init_args() {
  if [ "$1" = tool ]; then
    echo "--name Smoke-Notes --tool-name notes --go-module example.com/smoke/notes"
  else
    echo "--name Smoke-Notes --id com.example.smokenotes"
  fi
}

hook_input() {
  printf '{"hook_event_name":"PostToolUse","tool_name":"Write","tool_input":{"file_path":"%s"}}' "$1"
}

block() {
  python3 "$SKILL/scripts/fenced_block.py" "$SKILL/platforms/$1/README.md" "$2"
}

write_probe() {
  local content path
  content=$(block "$1" "$2") || return 1
  path="$3/$(printf '%s\n' "$content" | head -n 1)"
  mkdir -p "$(dirname "$path")"
  printf '%s\n' "$content" | tail -n +2 > "$path"
  echo "$path"
}

lint_binary() {
  awk -F '\t' -v dir="$1/" 'index($1, dir) == 1 { print $3; exit }' "$2/tools/agent-hooks/platforms.conf"
}

binary_installed() {
  command -v "$1" >/dev/null || [ -f "$2/$1" ]
}

check_hooks() {
  local type=$1 repo=$2 dir=$3 probe out code binary
  binary=$(lint_binary "$dir" "$repo")
  probe=$(write_probe "$type" "text lint-probe" "$repo/$dir") || return 1
  out=$(hook_input "$probe" | "$repo/tools/agent-hooks/post-edit.sh" 2>&1)
  code=$?
  if binary_installed "$binary" "$repo"; then
    [ "$code" -eq 2 ] || { echo "lint probe: expected exit 2, got $code: $out"; return 1; }
  else
    [ "$code" -eq 0 ] && [[ "$out" == *"not installed"* ]] || { echo "lint probe without $binary: $code $out"; return 1; }
    echo "  note: $binary not installed, lint probe only checked the skip path"
  fi
  probe=$(write_probe "$type" "text comment-probe" "$repo/$dir") || return 1
  out=$(hook_input "$probe" | "$repo/tools/agent-hooks/post-edit.sh" 2>/dev/null)
  code=$?
  [ "$code" -eq 0 ] && [[ "$out" == *additionalContext* ]] || { echo "comment probe: $code $out"; return 1; }
  rm -f "$probe"
}

check_root() {
  local repo=$1
  ruby -ryaml -e 'ARGV.each { |f| YAML.load_file(f) }' "$repo/.github/workflows/ci.yml" "$repo/lefthook.yml" || return 1
  if command -v lefthook >/dev/null; then
    (cd "$repo" && lefthook validate) || return 1
  else
    echo "  note: lefthook not installed, lefthook validate skipped"
  fi
}

run_type() {
  local type=$1 repo dir commands
  repo=$(mktemp -d "${TMPDIR:-/tmp}/init-project-smoke-$type.XXXXXX")
  dir=$(platform_dir "$type")
  git init -q "$repo" || return 1
  read -r -a args <<< "$(init_args "$type")"
  python3 "$SKILL/scripts/init.py" "$type" "${args[@]}" --repo "$repo" > /dev/null || { echo "FAIL $type: init.py ($repo)"; return 1; }
  commands=$(block "$type" "sh smoke") || { echo "FAIL $type: no Smoke block"; return 1; }
  (cd "$repo/$dir" && bash -euo pipefail -c "$commands") || { echo "FAIL $type: platform checks ($repo)"; return 1; }
  check_root "$repo" || { echo "FAIL $type: root files ($repo)"; return 1; }
  python3 "$repo/tools/agent-hooks/comment_hint.py" --all "$repo/$dir" || { echo "FAIL $type: comments in template ($repo)"; return 1; }
  check_hooks "$type" "$repo" "$dir" || { echo "FAIL $type: hooks ($repo)"; return 1; }
  rm -rf "$repo"
  echo "PASS $type"
}

main() {
  local types=("$@") failed=0
  if [ ${#types[@]} -eq 0 ]; then
    for dir in "$SKILL"/templates/*/; do
      name=$(basename "$dir")
      [ "$name" = root ] || types+=("$name")
    done
  fi
  for type in "${types[@]}"; do
    run_type "$type" || failed=1
  done
  return "$failed"
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  main "$@"
fi
