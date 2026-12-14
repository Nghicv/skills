# Testing: ios

| Layer | What to test | How | Runs on |
| --- | --- | --- | --- |
| View model (`<Feature>`) | every action, state change and error path | `InMemory<Feature>Repository` from `<Feature>Testing` | Linux CI, Mac |
| Repository (`<Feature>`) | round trip, missing file, not found, corrupt data | real `File<Feature>Repository` on a temp dir, `FixedDateProvider`, `SequentialIdentifiers` | Linux CI, Mac |
| Model (`<Feature>Interface`) | validation in throwing initializers | plain values | Linux CI, Mac |
| View (`<Feature>UI`) | the view builds and renders with a fake | `ImageRenderer` in `<Feature>UITests` | Mac |
| App flow | a user path through the real app | XCUITest in `AppUITests` with accessibility identifiers | Mac simulator |

- Swift Testing everywhere (`import Testing`, `@Test`, `#expect`, `#require`). XCTest only for XCUITest.
- Fakes over mocks: one in-memory implementation per repository protocol, in `<Feature>Testing`, shared with other
  features' tests. `CoreTesting` holds fakes for `Core` protocols.
- View model tests are `@MainActor struct`s; each test creates its own view model and fake.
- Arrange, act, assert separated by one blank line each; one behaviour per test.
- `#expect(throws: AppError.notFound) { ... }` for typed errors.
- Tests in `<Feature>Tests` must not import SwiftUI (SwiftLint `ui_import_outside_ui_target`) so they run on Linux.

Commands, inside `ios/`:

```sh
swift test --package-path Packages/Features/Notes
swift test --package-path Packages/Features/Notes --filter NotesViewModelTests
for p in Packages/Core Packages/Features/*/; do swift test --package-path "$p"; done
scripts/test-app.sh
```

CI runs `swift test` for `Packages/Core` and every `Packages/Features/*` on Ubuntu. lefthook pre-push runs the same
plus `scripts/test-app.sh` (package UI tests and `AppUITests` on a simulator) on macOS.
