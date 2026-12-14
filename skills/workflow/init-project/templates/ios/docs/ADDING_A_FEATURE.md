# Adding a feature: ios

The example feature is `Notes`. To add a feature called `Tasks`:

1. Copy `Packages/Features/Notes` to `Packages/Features/Tasks` without its `.build`. Rename every `Notes` in folder
   names, file names, `Package.swift` and type names to `Tasks` (`TasksInterface`, `TasksViewModel`, …), and `Note`
   to `Task` where it names the model (pick a model name that does not clash with Swift's `Task`, e.g. `TodoItem`).
2. In `Sources/TasksInterface/` define the model, validated value types, the `TasksRepository` protocol
   (`Sendable`, `async throws(AppError)`) and `TasksRoute`. Import only `Core` and Foundation.
3. Write the view model tests first in `Tests/TasksTests/` against `InMemoryTasksRepository` in
   `Sources/TasksTesting/`. Run `swift test --package-path Packages/Features/Tasks` and watch them fail.
4. Implement `TasksViewModel` in `Sources/Tasks/` (`@MainActor @Observable final class`, `State`, `Action`,
   `send(_:)`). No SwiftUI import: SwiftLint `ui_import_outside_ui_target` fails otherwise.
5. Implement the repository (`FileTasksRepository` actor, or a remote one) in `Sources/Tasks/` and test it on a
   temp directory with `FixedDateProvider` and `SequentialIdentifiers`.
6. Build the views in `Sources/TasksUI/` from `DesignSystem` components. Keep them thin; add a render test in
   `Tests/TasksUITests/`.
7. If `Tasks` needs another feature, add `.package(path: "../Other")` and depend on
   `.product(name: "OtherInterface", package: "Other")` only. `scripts/check-dependencies.sh` rejects anything else.
8. Wire it in `project.yml`: add `Tasks: { path: Packages/Features/Tasks }` under `packages`, the `TasksInterface`,
   `Tasks` and `TasksUI` products under the `App` target's `dependencies`, and `Tasks/TasksTests`,
   `Tasks/TasksUITests` under the scheme's test targets. Then `xcodegen generate`.
9. Wire it in `App/AppComposition.swift`: build the live repository in `live()`, add a `view(for: TasksRoute)`
   method, and route to it from `RootView.swift`.
10. Run `swiftlint lint --strict`, `swift format lint --strict -r App AppUITests Packages`,
    `scripts/check-dependencies.sh`, `swift test --package-path Packages/Features/Tasks` and
    `scripts/test-app.sh`. CI picks up the new package automatically (`Packages/Features/*`).
11. If the feature adds a third-party package or a new kind of target, add an ADR in the repo's `docs/adr/` and
    update `docs/ARCHITECTURE.md`.

Do not import `Notes` or `NotesUI` from `Tasks`. Code both features need moves to `Core` (no UI) or
`DesignSystem` (UI) once the second use exists.
