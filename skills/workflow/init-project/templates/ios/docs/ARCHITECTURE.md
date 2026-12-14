# Architecture: ios

## Layout

```
project.yml                    XcodeGen spec; App.xcodeproj is generated from it and not committed
.swiftlint.yml .swift-format   lint and format rules
App/
  AppMain.swift                @main; creates AppComposition.live()
  AppComposition.swift         composition root: builds repositories, view models and views per route
  RootView.swift               NavigationStack; maps routes to views through AppComposition
  Resources/                   asset catalog
AppUITests/                    XCUITest, Mac only
Packages/
  Core/                        Foundation + Observation only
    Sources/Core/              AppError, Loadable, ViewModel, DateProvider, IdentifierProvider
    Sources/CoreTesting/       FixedDateProvider, SequentialIdentifiers
  DesignSystem/                SwiftUI: Theme, LoadableView, ErrorStateView (Apple platforms only)
  Features/
    Notes/                     example feature, one Package.swift
      Sources/NotesInterface/  Note, NoteText, NotesRepository protocol, NotesRoute
      Sources/Notes/           NotesViewModel, FileNotesRepository (no SwiftUI)
      Sources/NotesUI/         NotesView, NoteRow, NoteComposer (Apple only)
      Sources/NotesTesting/    InMemoryNotesRepository for this and other features' tests
      Tests/NotesTests/        view model, repository and model tests (run on Linux CI)
      Tests/NotesUITests/      view smoke tests (Apple only)
scripts/                       check-dependencies.sh, test-app.sh
```

## Dependencies

```
App → NotesUI → Notes → NotesInterface → Core
App → DesignSystem → Core          NotesUI → DesignSystem
<Other>  → NotesInterface only     NotesTesting → NotesInterface, CoreTesting
```

| Target | May depend on | Enforced by |
| --- | --- | --- |
| `Core` | nothing (Foundation, Observation, Synchronization) | `scripts/check-dependencies.sh`, SwiftLint `ui_import_outside_ui_target` |
| `DesignSystem` | `Core`, SwiftUI | `scripts/check-dependencies.sh` |
| `<Feature>Interface` | `Core`, other features' `*Interface` | `scripts/check-dependencies.sh`, SwiftLint `ui_import_outside_ui_target` |
| `<Feature>` | its `Interface`, `Core`, other features' `*Interface` | same |
| `<Feature>UI` | its logic and `Interface`, `DesignSystem`, SwiftUI | `scripts/check-dependencies.sh` |
| `<Feature>Testing` | its `Interface`, `CoreTesting` | `scripts/check-dependencies.sh` |
| `App` | everything | reviewer |

- Arrows point one way. A feature never imports another feature's logic or UI target. To open another
  feature's screen, depend on its `Interface` and ask `App` to map the route.
- Third-party packages need an ADR in the repo's `docs/adr/`. There are none by default.

## Composition root

`AppComposition` is created once in `AppMain` and owns the live dependencies (`FileNotesRepository` with the
system clock and UUIDs). `view(for:)` builds the view model and view for a route. Nothing else constructs a
repository. Tests and previews build view models directly with fakes from `<Feature>Testing`.

## Data flow: adding a note

1. `NoteComposer` (NotesUI) calls `viewModel.send(.addTapped)`.
2. `NotesViewModel.send` validates the draft with `NoteText(_:)`, which throws `AppError.invalidInput` for blank or
   long text, then calls `repository.add(text:)`.
3. `FileNotesRepository` (an actor) stamps id and date from the injected providers and writes the JSON file under
   Application Support. File errors become `AppError.storage`.
4. The view model reloads and sets `state.notes = .loaded(notes)`; SwiftUI re-renders through Observation.
   A failure sets `state.error`, which `NotesView` shows as an alert.

## Linux CI and the conditional manifest

CI runs on Ubuntu in the `swift:6.4-noble` container, where SwiftUI does not exist. Each feature's `Package.swift`
declares `<Feature>UI`, `<Feature>UITests` and the `DesignSystem` dependency inside `#if canImport(SwiftUI)`, so
on Linux the package contains only the Linux-safe targets and `swift test` runs the logic tests. `DesignSystem`
and the app are not built on Linux; lefthook pre-push builds and tests them on a Mac.

If `canImport(SwiftUI)` ever stops evaluating to false in Linux manifests, switch the condition to an environment
variable, as isowords does with `TEST_SERVER`:

```swift
import Foundation
let linuxOnly = ProcessInfo.processInfo.environment["LINUX_CI"] != nil
if !linuxOnly { products.append(...); targets += [...] }
```

and set `LINUX_CI: 1` in the CI job's `env`.

## Decisions

- XcodeGen instead of a committed `.xcodeproj`: fewer merge conflicts; Xcode's new JSON project format is not yet
  supported by fastlane.
- One package per feature (owner decision 2026-12-14), targets split by layer as in isowords and Tuist's TMA.
- No use-case layer by default; no TCA. View models follow `send(_:)` with a `State` value.

Structural changes are recorded in the repo's `docs/adr/`. Update this file in the same change.
