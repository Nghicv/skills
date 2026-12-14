# Platform: ios (SwiftUI app, one Swift package per feature)

Folder: `ios/`. One per repo.

## Ask the owner

- Display name (`--name`), shown under the app icon (`CFBundleDisplayName`). Avoid `"` and `\` in it: it is
  written into `project.yml` as a YAML string.
- Bundle id (`--id`), e.g. `com.<company>.<app>`. Default: `com.example.<name without dashes>`; tell the owner to set
  the real one before the first TestFlight upload. The UI test bundle gets `<bundle id>.uitests`.

The Xcode project, scheme, app target and module are always named `App` (`App.xcodeproj`, scheme `App`). Package
and module names (`Core`, `DesignSystem`, `Notes`, …) are fixed too, so the generated code never depends on the
app name.

## Generate

```sh
python3 <skill-dir>/scripts/init.py ios --name "<Display Name>" --id <bundle.id>
```

## Toolchain

Xcode 27.3+ (Swift 6.4), SwiftLint 0.65 (`brew install swiftlint`), XcodeGen 2.49 (`brew install xcodegen`),
lefthook. `swift format` ships with the Swift toolchain. On Linux only the package checks run: Swift 6.4
(`swift:6.4-noble` image) and the SwiftLint Linux binary. Install only with the owner's approval.

## What it creates

- `ios/` with `project.yml` (XcodeGen; `App.xcodeproj` is generated and gitignored), `App/` (entry point,
  `AppComposition.swift` composition root, `RootView.swift`), `AppUITests/` (XCUITest),
  `Packages/Core` (+ `CoreTesting`), `Packages/DesignSystem`, `Packages/Features/Notes` (example feature with
  `NotesInterface`, `Notes`, `NotesUI`, `NotesTesting`, `NotesTests`, `NotesUITests`), `.swiftlint.yml`,
  `.swift-format`, `scripts/check-dependencies.sh`, `scripts/test-app.sh`, `AGENTS.md` and `docs/`.
- Root blocks: CI filter + `ios` job (Ubuntu, `swift:6.4-noble`: SwiftLint, swift-format, dependency check,
  `swift test` per package) + `ci-ok` need, lefthook swiftlint/swift-format/dependency check (pre-commit) and
  package tests + simulator tests on macOS (pre-push), repo map entry in `AGENTS.md`, hook lint command in
  `tools/agent-hooks/platforms.conf`, `.claude/rules/ios.md`.
- After generating, run `xcodegen generate` inside `ios/` before opening `App.xcodeproj`.

## Smoke

Run from the generated `ios/` folder by `scripts/smoke.sh`. SwiftLint and XcodeGen run only when installed; the
app build runs only on macOS.

```sh smoke
if command -v swiftlint >/dev/null; then swiftlint lint --strict --quiet; fi
swift format lint --strict --recursive App AppUITests Packages
scripts/check-dependencies.sh
for package in Packages/Core Packages/Features/*/; do swift test --package-path "$package" --quiet; done
if [ "$(uname)" = Darwin ] && command -v xcodegen >/dev/null; then
  xcodegen generate --quiet
  xcodebuild build -project App.xcodeproj -scheme App -destination 'generic/platform=iOS Simulator' -derivedDataPath .build/DerivedData CODE_SIGNING_ALLOWED=NO -quiet
fi
```

## Probe

`smoke.sh` writes these into the generated folder to check the post-edit hook. First line is the path, the rest
is the content. The lint probe must fail the platform's lint; the comment probe must pass lint and contain one
comment outside the keep list.

```text lint-probe
Packages/Features/Notes/Sources/Notes/Probe.swift
import SwiftUI

enum Probe {
    static let limit = 3
}
```

```text comment-probe
Packages/Features/Notes/Sources/Notes/Probe.swift
enum Probe {
    static let limit = 3  // explain the number
}
```
