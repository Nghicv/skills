#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "$(uname)" != Darwin ]; then
  echo "test-app: skipped, the app builds only on macOS"
  exit 0
fi

uuid='[0-9A-F]{8}-([0-9A-F]{4}-){3}[0-9A-F]{12}'
destination=${IOS_DESTINATION:-}
if [ -z "$destination" ]; then
  devices=$(xcrun simctl list devices available)
  device=$(printf '%s\n' "$devices" | grep -E '^ +iPhone' | grep -oE "$uuid" | head -n 1 || true)
  [ -n "$device" ] || device=$(printf '%s\n' "$devices" | grep -oE "$uuid" | head -n 1 || true)
  if [ -z "$device" ]; then
    echo "test-app: no iOS simulator found; create one in Xcode or set IOS_DESTINATION" >&2
    exit 1
  fi
  destination="id=$device"
fi

xcodegen generate --quiet
xcodebuild test \
  -project App.xcodeproj \
  -scheme App \
  -destination "$destination" \
  -derivedDataPath .build/DerivedData \
  -quiet
