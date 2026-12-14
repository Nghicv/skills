# Coding convention: android

## Naming

- Packages: `__APP_ID__.<module path>`, for example `__APP_ID__.feature.notes.impl`. The namespace of a library
  module is derived from its Gradle path by `convention.android.library`.
- Screen files per feature: `<Name>Contract.kt` (state, actions, effects), `<Name>ViewModel.kt`, `<Name>Route.kt`,
  `<Name>Screen.kt`, `<Name>EntryModule.kt`, small composables in `component/`.
- `<Name>State` is a data class implementing `UiState` with defaults for every field. `<Name>Action` and
  `<Name>Effect` are sealed interfaces of past-tense or imperative events (`AddClicked`, `ShowError`).
- Repositories: `<Thing>Repository` interface, `OfflineFirst<Thing>Repository` implementation. Data sources:
  `<Thing>Dao` (Room), `<Thing>NetworkDataSource` (interface) with `Retrofit<Thing>Network`.
- Models: `Note` in `core:model`, `NoteEntity` in `core:database`, `NetworkNote` in `core:network`; map with
  `asExternalModel()` / `asEntity()` in `core:data`.
- Tests: backtick names that state the behaviour, for example `` `a failed delete shows an error` ``.

## State and events

- UI state is one `StateFlow<State>` per screen from `StateViewModel.state`. Read it with
  `collectAsStateWithLifecycle()` in the Route only.
- One-off events (snackbar, navigation after save) are effects: `sendEffect(...)` in the ViewModel, `ObserveEffects`
  in the Route. Never model them as state flags.
- Long-lived data is `LoadState<T>`: `Loading`, `Loaded(value)`, `Failed(error)`.

## Errors

- Repositories return `AppResult<T>` and wrap work in `appResultOf { }`, which maps `IOException` to
  `AppError.Network`, rethrows `CancellationException` and wraps anything else in `AppError.Unexpected`.
- Domain conditions callers branch on are `AppError` cases (`NotFound`). Add a case rather than throwing.
- ViewModels never catch exceptions from repositories; they branch on `AppResult`.

## Coroutines

- ViewModels launch in `viewModelScope`. Repositories switch with `withContext(io)` where `io` is injected with
  `@Dispatcher(AppDispatchers.IO)`; never reference `Dispatchers.IO` outside `DataModule`.
- Time and ids are injected (`Clock`, `IdGenerator`); never call `System.currentTimeMillis()` or `UUID` in logic.

## Compose

- Screens and components take `modifier: Modifier = Modifier` as the first optional parameter and pass it to
  their root.
- Strings come from resources (`stringResource`), dimensions from `Spacing`, colours from `MaterialTheme`.
- Hoist state: composables below the Route get values and lambdas, never a ViewModel.

## Build files

- Module `build.gradle.kts` files apply `convention.*` plugins and list dependencies; anything else goes into a
  convention plugin. Versions live only in `gradle/libs.versions.toml`.
- Kotlin warnings fail the build (`allWarningsAsErrors`). Opt in explicitly (`@OptIn`) where an API requires it.

## Limits

| Limit | Value | Enforced by |
| --- | --- | --- |
| File length | 400 lines | Konsist `kotlin files stay under 400 lines`, post-edit hook |
| Class length | 400 lines | detekt `LargeClass` |
| Function length | 60 lines | detekt `LongMethod` |
| Parameters | 7 | detekt `LongParameterList` |
| Cyclomatic complexity | 10 | detekt `CyclomaticComplexMethod` |
| Cognitive complexity | 15 | detekt `CognitiveComplexMethod` |
| Nesting depth | 4 | detekt `NestedBlockDepth` |
| Line length | 120 | ktlint `max-line-length`, detekt `MaxLineLength` |

## Comments

None, except the keep list in the root `AGENTS.md` (license, public API contract, external constraint with a link,
tool directives such as `@Suppress("Rule")`). detekt `ForbiddenComment` rejects `TODO:`, `FIXME:` and comments that
look like code; `CommentOverPrivateFunction` / `CommentOverPrivateProperty` reject doc comments on private code. If
code needs explaining, rename or extract.
