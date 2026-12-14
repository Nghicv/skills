# ios

SwiftUI app for iOS 18+, Swift 6.4 with strict concurrency. Organised by feature: each feature is one local Swift
package under `Packages/Features/`, layered inside by targets so the compiler rejects wrong imports.

`App` (composition, navigation) → `<Feature>UI` (views) → `<Feature>` (view model, repository implementation) →
`<Feature>Interface` (models, repository protocol, route) → `Core`

## Where new code goes

| You are adding | Put it in |
| --- | --- |
| A new feature | a new package `Packages/Features/<Feature>/`, copied from `Notes` (`docs/ADDING_A_FEATURE.md`) |
| A model, repository protocol or route other features may use | `Sources/<Feature>Interface/` |
| A view model, a repository implementation, an API client | `Sources/<Feature>/` (no SwiftUI; tested on Linux CI) |
| A screen or a view | `Sources/<Feature>UI/`; keep it thin: render `state`, call `send(_:)` |
| A fake for tests of this or other features | `Sources/<Feature>Testing/` |
| A type every feature needs (no UI) | `Packages/Core` only once a second feature needs it |
| A reusable view, colour or spacing | `Packages/DesignSystem` |
| Wiring a repository, a view model or a route to a view | `App/AppComposition.swift`, `App/RootView.swift` |

## Dependency rules

- `Core` depends on nothing. `DesignSystem` depends on `Core` only.
- A feature depends on `Core`, `DesignSystem` (its UI target only) and other features' `<Feature>Interface`.
  Never on another feature's logic or UI target. Enforced by `scripts/check-dependencies.sh` (CI, pre-commit).
- `Core`, `*Interface` and feature logic targets import Foundation and Observation only. SwiftLint custom rule
  `ui_import_outside_ui_target` fails on `import SwiftUI`, `UIKit`, `AppKit`, `SwiftData` or `Combine` there.
- `App` is the only place that knows every feature. Cross-feature navigation goes through `<Feature>Route` enums
  that `App` maps to views.

## Commands

Run inside `ios/`.

| What | Command |
| --- | --- |
| Generate the Xcode project (after clone, after adding files or packages) | `xcodegen generate` |
| Lint | `swiftlint lint --strict` |
| Format check / fix | `swift format lint --strict -r App AppUITests Packages` / `swift format -i -r App AppUITests Packages` |
| Dependency rules | `scripts/check-dependencies.sh` |
| Test one package (Linux-safe targets run anywhere) | `swift test --package-path Packages/Features/Notes` |
| Test every package | `for p in Packages/Core Packages/Features/*/; do swift test --package-path "$p"; done` |
| Build and test the app on a simulator (macOS) | `scripts/test-app.sh` (`IOS_DESTINATION='platform=iOS Simulator,name=…'` to choose) |
| Open in Xcode | `open App.xcodeproj` |

CI (Ubuntu, `swift:6.4-noble`) runs SwiftLint, swift-format, the dependency check and `swift test` for `Core` and
every feature package. `<Feature>UI`, `DesignSystem` and the app do not build on Linux; lefthook pre-push builds and
tests them on a Mac.

## Rules

- View models: `@MainActor @Observable public final class XViewModel: ViewModel` with a `State` struct, an
  `Action` enum and `send(_:)`. No base class, no Combine, no singletons.
- Inject everything through initializers from `App/AppComposition.swift`. `static let shared` fails SwiftLint
  (`shared_singleton`).
- Errors: functions that can fail use typed throws `throws(AppError)`; map foreign errors at the boundary
  (repository) into `AppError`.
- No use-case layer. Add one only when logic spans two repositories or two view models.
- Size: file 400 lines, function body 60 lines, 7 parameters (SwiftLint `file_length`, `function_body_length`,
  `function_parameter_count`).
- No comments outside the keep list in the root `AGENTS.md`. SwiftLint `commented_out_code` fails on dead code,
  `swiftlint_disable_without_reason` on a `swiftlint:disable` without ` - <reason>`.
- Tests use Swift Testing (`@Test`, `#expect`). XCTest only in `AppUITests` (XCUITest).

## Docs

- `docs/ARCHITECTURE.md` packages, targets, dependencies, data flow, Linux CI.
- `docs/CODING_CONVENTION.md` naming, state, errors, concurrency, style.
- `docs/TESTING.md` what to test where, fakes, commands.
- `docs/ADDING_A_FEATURE.md` step by step recipe.
