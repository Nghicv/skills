# Coding convention: ios

## Naming

- Packages and targets: `<Feature>Interface`, `<Feature>`, `<Feature>UI`, `<Feature>Testing`, `<Feature>Tests`,
  `<Feature>UITests`. Feature names are singular or plural nouns in UpperCamelCase (`Notes`, `Profile`).
- Types: `<Feature>ViewModel`, `<Feature>Repository` (protocol), `File<Feature>Repository`,
  `Remote<Feature>Repository`, `InMemory<Feature>Repository` (fake), `<Feature>View`, `<Feature>Route`.
- One primary type per file, file named after it. No `Utils`, `Helpers`, `Manager` types.
- Tests: `@Test func <behaviourInPlainWords>()`, e.g. `deletingAMissingNoteShowsNotFound`.

## State and view models

- `@MainActor @Observable public final class <X>ViewModel: ViewModel` with `public struct State: Equatable`,
  `public enum Action`, `public private(set) var state` and `public func send(_ action: Action) async`.
- Views read `viewModel.state` and call `send`. No logic in views beyond layout and bindings.
- Views own their view model with `@State private var viewModel`, received through `init`. SwiftLint
  `private_swiftui_state` keeps `@State` private.
- Async data is a `Loadable<Value>` (`idle`, `loading`, `loaded`, `failed(AppError)`); render it with
  `LoadableView`.

## Errors

- Fallible functions use typed throws: `throws(AppError)`. Repositories map `URLError`, decoding and file errors to
  `AppError` and nothing else leaves them.
- Validation lives in value types that throw from `init` (`NoteText`), so invalid values cannot exist.
- No `try!`, `as!` or force unwraps (SwiftLint `force_try`, `force_cast`, `force_unwrapping`; swift-format
  `NeverForceUnwrap`, `NeverUseForceTry`).

## Concurrency

- Swift 6 language mode, complete strict concurrency, warnings are errors in the app target
  (`SWIFT_TREAT_WARNINGS_AS_ERRORS`).
- View models are `@MainActor`. Repositories with mutable state are `actor`s. Protocols crossing actors are
  `Sendable`.
- Time and ids come from `DateProvider` and `IdentifierProvider`; never call `Date()` or `UUID()` in logic.
- Start tasks from views with `.task` or `Task { await viewModel.send(...) }`; no detached tasks.

## Dependencies

- Constructor injection only. `static let shared` and service locators are banned (SwiftLint `shared_singleton`).
- `@Environment` is for SwiftUI values (colour scheme, dismiss), not for app services.

## Limits (enforced by SwiftLint, `--strict`)

| Limit | Value | Rule |
| --- | --- | --- |
| File length | 400 lines | `file_length` |
| Function body | 60 lines | `function_body_length` |
| Parameters | 7 | `function_parameter_count` |
| Type body | 300 lines | `type_body_length` |
| Line length | 140 | `line_length`, swift-format `lineLength` |
| Cyclomatic complexity | 10 | `cyclomatic_complexity` |

## Formatting

`swift format` with `.swift-format` (4 spaces, 140 columns, ordered imports, trailing commas in multi-line
collections). Format with `swift format -i -r App AppUITests Packages`; lefthook and CI run the lint.

## Comments

None, except the keep list in the root `AGENTS.md` (license, public API contract, external constraint with a link,
tool directives such as `// swiftlint:disable:next <rule> - <reason>` and `// MARK:`). SwiftLint
`commented_out_code` fails on dead code; `swiftlint_disable_without_reason` fails on a directive without a reason.
If code needs explaining, rename or extract.
