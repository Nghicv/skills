# Architecture: android

## Modules

```
app                          composition root: App (@HiltAndroidApp), MainActivity, AppNavDisplay, BackStackNavigator
feature/notes/api            NotesKey (navigation key, @Serializable NavKey); nothing else
feature/notes/impl           NotesContract, NotesViewModel, NotesRoute, NotesScreen, component/NoteRow, NotesEntryModule
core/model                   Note (plain Kotlin, JVM module)
core/common                  AppError, AppResult, appResultOf, Dispatcher qualifier, Clock, IdGenerator (JVM module)
core/database                Room: AppDatabase, NoteEntity, NoteDao, DatabaseModule
core/network                 Retrofit: NotesNetworkDataSource, RetrofitNotesNetwork, NetworkNote, NetworkModule
core/data                    NotesRepository, OfflineFirstNotesRepository, mappers, DataModule (Hilt bindings)
core/designsystem            AppTheme, Spacing, component/ (LoadingState, MessageState)
core/ui                      UiState/UiAction/UiEffect, StateViewModel, LoadState, ObserveEffects, Navigator,
                             EntryProviderInstaller, AppError.messageRes()
core/testing                 FakeNotesRepository, TestClock, MainDispatcherRule (test dependency only)
architecture-test            Konsist rules over all source files
build-logic/convention       Gradle convention plugins; module build files only pick plugins and dependencies
```

## Dependency rules

Checked by `./gradlew assertModuleGraph` (com.jraska.module.graph.assertion, configured in
`build-logic/.../ModuleGraphConventionPlugin.kt`, part of `check`), on `api` and `implementation` edges:

| Rule | Why |
| --- | --- |
| `:core:.* -X> :feature:.*`, `:core:.* -X> :app` | core is shared; it cannot know who uses it |
| `:feature:.*:api -X> :feature:.*` | an api module is only keys, so features can navigate to each other without cycles |
| `:feature:.*:impl -X> :feature:.*:impl` | features meet only through `api` modules and `Navigator` |
| `:feature:.* -X> :core:database`, `:feature:.* -X> :core:network` | features see data only through repositories in `core:data` |
| `maxHeight = 6` | keeps the graph shallow; a longer chain means a module is in the wrong layer |

Class-level rules (Konsist, `architecture-test`): see `AGENTS.md`.

## Composition root and navigation

- `App` starts Hilt. Each module contributes bindings with its own `@Module`: `DatabaseModule`, `NetworkModule`,
  `DataModule`, `PlatformModule` (clock, ids, dispatchers).
- Each feature contributes its screens as an `EntryProviderInstaller` (`EntryProviderScope<NavKey>.(Navigator) ->
  Unit`) bound `@IntoSet` in `ActivityRetainedComponent` (`NotesEntryModule`). `MainActivity` injects the set and
  passes it to `AppNavDisplay`, which builds the Navigation 3 `NavDisplay` with a saveable back stack and a
  ViewModel store per entry. `app` is the only module that knows every feature.
- Navigation from a screen goes through `Navigator.navigate(key)` / `back()`; the key type lives in the target
  feature's `api`.

## Data flow: adding a note

1. `NotesScreen` calls `onAction(NotesAction.AddClicked)`.
2. `NotesViewModel.onAction` dispatches to `addDraft()`, which trims the draft and calls `NotesRepository.add`.
3. `OfflineFirstNotesRepository.add` stamps id and time (`IdGenerator`, `Clock`), upserts a `NoteEntity` through
   `NoteDao` on the IO dispatcher, all inside `appResultOf`.
4. Room emits the new row list; `observeNotes()` maps entities to `Note`, and the ViewModel's collector sets
   `LoadState.Loaded`. The state flow re-renders `NotesScreen`.
5. On `AppResult.Err` the ViewModel sends `NotesEffect.ShowError`; `NotesRoute` collects effects with
   `ObserveEffects` and shows a snackbar with `AppError.messageRes()`.

`Retry` calls `sync()`, which fetches `NetworkNote`s through Retrofit and upserts them. The base URL in
`NetworkModule` is a placeholder (`notes.example.invalid`), so sync fails with `AppError.Network` until a real
backend exists.

## Decisions

Structural changes are recorded in the repo's `docs/adr/`. Update this file in the same change.
