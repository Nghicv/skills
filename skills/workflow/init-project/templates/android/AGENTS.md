# android

Android app __APP_NAME__ (`__APP_ID__`). Kotlin, Jetpack Compose, Hilt, Navigation 3, Room, Retrofit. One Gradle
module per layer or feature; Gradle and Konsist enforce who may depend on whom.

`app` → `feature:<x>:impl` (Route → Screen, ViewModel) → `core:data` (repository) → `core:database` / `core:network`

## Where new code goes

| You are adding | Put it in |
| --- | --- |
| A new screen or feature | new `feature/<x>/api` (navigation key only) and `feature/<x>/impl`, copied from `feature/notes` |
| A screen in an existing feature | `feature/<x>/impl`: `<Name>Contract.kt`, `<Name>ViewModel.kt`, `<Name>Route.kt`, `<Name>Screen.kt` |
| Navigation to another feature | depend on its `api` module and call `navigator.navigate(<Its>Key)` |
| A model used by several features | `core/model` (plain Kotlin, no Android) |
| A table, DAO or migration | `core/database` |
| A remote API call | `core/network` behind a `*NetworkDataSource` interface |
| Combining local and remote data | a repository interface + `OfflineFirst*` implementation in `core/data` |
| A reusable composable or theme token | `core/designsystem` |
| A base type for screens (state, effects, navigation) | `core/ui` |
| A fake or test rule two modules need | `core/testing` |
| Logic shared by two features' view models | a use case in a new `core/domain` module, only once the second use exists |
| Build configuration | a convention plugin in `build-logic/convention`, never copied into module build files |
| A library version | `gradle/libs.versions.toml` only |

## Commands

Run inside `android/`.

| What | Command |
| --- | --- |
| Lint (CI) | `./gradlew ktlintCheck detekt assertModuleGraph` |
| Format | `./gradlew ktlintFormat` |
| Unit tests (CI) | `./gradlew testDebugUnitTest` |
| Architecture tests | `./gradlew :architecture-test:test` |
| Record / verify screenshots | `./gradlew recordRoborazziDebug` / `./gradlew verifyRoborazziDebug` |
| Android Lint (pre-push) | `./gradlew :app:lintDebug` |
| Build the app | `./gradlew assembleDebug` |

## Rules

- Dependencies point one way, checked by `assertModuleGraph` (part of `check`): `core` never depends on `feature`
  or `app`; a feature `api` depends on no feature; a feature `impl` depends only on other features' `api`; no
  feature depends on `core:database` or `core:network`.
- Konsist (`architecture-test`) checks: `StateViewModel` subclasses live in `feature.*.impl`; `core.data` and
  `core.model` never import `android.content.Context`; only `core.database` and `core.data` import
  `core.database`; every `*ViewModel` has a `*ViewModelTest`; no Kotlin file over 400 lines.
- A screen is a `Route` (gets the ViewModel with `hiltViewModel()`, collects state, handles effects) and a
  `Screen` (pure: `state`, `onAction`, no ViewModel, no Hilt). Previews and screenshot tests use the `Screen`.
- ViewModels extend `StateViewModel<State, Action, Effect>`: one `onAction`, one private function per action,
  `updateState { copy(...) }`, one-off events through `sendEffect`. They take repositories, never DAOs, APIs or
  `Context`.
- Repositories return `AppResult` and build it with `appResultOf { }`; they never throw to callers. Errors are
  `AppError` values; user-facing text comes from `AppError.messageRes()`.
- Constructor injection with Hilt everywhere. No service locators, no `object` holding state.
- Size: file 400 lines (Konsist, post-edit hook), function 60 lines (detekt `LongMethod`), 7 parameters (detekt
  `LongParameterList`), cyclomatic complexity 10. Style: ktlint `android_studio`, 120 columns.
- No comments outside the keep list in the root `AGENTS.md`. detekt `ForbiddenComment` fails on `TODO:`, `FIXME:`
  and comments that look like code.

## Docs

- `docs/ARCHITECTURE.md` modules, dependency rules, data flow through `notes`.
- `docs/CODING_CONVENTION.md` naming, state, errors, coroutines, Compose, limits.
- `docs/TESTING.md` what to test where, fakes, screenshots, commands.
- `docs/ADDING_A_FEATURE.md` step by step recipe.
