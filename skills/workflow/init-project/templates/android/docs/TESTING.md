# Testing: android

| Layer | What to test | How |
| --- | --- | --- |
| ViewModel | every action, state change and effect | real ViewModel + `FakeNotesRepository`, `MainDispatcherRule`, Turbine for effects |
| Repository | mapping, ids and time, error mapping, sync | real repository + in-memory DAO and stub network written in the test, `StandardTestDispatcher` |
| DAO | queries, ordering, deletes | Room in-memory database on Robolectric |
| Screen | layout of each state | Roborazzi screenshot of the `Screen` composable on Robolectric |
| Shared types | `AppResult`, `StateViewModel`, navigator | plain JUnit |
| Architecture | layering and size rules | Konsist in `architecture-test` |

- All tests are JVM unit tests under `src/test/kotlin` and run with `./gradlew testDebugUnitTest` (JVM modules
  map that task name to `test`). No instrumented tests in CI.
- Use fakes, not mocking libraries. Shared fakes live in `core:testing` (`FakeNotesRepository` with
  `failNextWith(error)`, `TestClock`); one-off fakes stay private in the test file.
- Arrange, act, assert separated by one blank line; one behaviour per test.
- `MainDispatcherRule` replaces `Dispatchers.Main` with an `UnconfinedTestDispatcher`, so ViewModel work started
  in `viewModelScope` has run when `onAction` returns.
- Unit tests run on a JDK 21 toolchain (Robolectric needs Java 21 for the SDK 36+ sandboxes); compiled code still
  targets Java 17.

## Screenshots

`NotesScreenScreenshotTest` renders `NotesScreen` for the loaded, empty and failed states with Roborazzi.
`testDebugUnitTest` (CI) runs the tests, which catches crashes and missing resources, but does not compare images:
fonts render differently on Linux and macOS. Reference images live in `src/test/screenshots/` and are compared on
the developer's machine:

```sh
./gradlew recordRoborazziDebug
./gradlew verifyRoborazziDebug
```

Record after an intended UI change and commit the PNGs with the change.

## Commands

Inside `android/`:

```sh
./gradlew testDebugUnitTest
./gradlew :feature:notes:impl:testDebugUnitTest --tests '*NotesViewModelTest'
./gradlew :architecture-test:test
```

CI runs `ktlintCheck detekt assertModuleGraph testDebugUnitTest` on every PR that touches `android/`.
