# Adding a feature: android

The example feature is `notes`. To add a feature called `tasks` with one screen:

1. Register the modules in `settings.gradle.kts`: `include(":feature:tasks:api")`, `include(":feature:tasks:impl")`.
2. `feature/tasks/api/build.gradle.kts` applies `convention.feature.api`. Add `TasksKey.kt`:
   `@Serializable data object TasksKey : NavKey` (a `data class` when the screen takes arguments). Nothing else
   goes in `api`.
3. `feature/tasks/impl/build.gradle.kts` applies `convention.feature.impl` and adds
   `implementation(projects.feature.tasks.api)`. Add another feature's `api` here only to navigate to it.
4. Data: add the model to `core:model`, the entity and DAO to `core:database` (bump the database version and add a
   migration once the app has shipped), the network type and data source to `core:network`, and the
   `TasksRepository` interface plus `OfflineFirstTasksRepository` with its Hilt binding to `core:data`. Write
   `OfflineFirstTasksRepositoryTest` first, then add a `FakeTasksRepository` to `core:testing`.
5. Write `TasksContract.kt`: `TasksState : UiState`, `TasksAction : UiAction`, `TasksEffect : UiEffect`.
6. Write `TasksViewModelTest` with `MainDispatcherRule` and the fake repository; run
   `./gradlew :feature:tasks:impl:testDebugUnitTest` and watch it fail.
7. Write `TasksViewModel` (`@HiltViewModel`, extends `StateViewModel`, one private function per action) until the
   tests pass.
8. Write `TasksScreen` (pure: state, `onAction`, `modifier`) and `TasksRoute` (`hiltViewModel()`, collects state,
   `ObserveEffects`). Put strings in `src/main/res/values/strings.xml` with a `tasks_` prefix.
9. Write `TasksEntryModule`: `@Module @InstallIn(ActivityRetainedComponent::class)` providing an `@IntoSet`
   `EntryProviderInstaller` with `entry<TasksKey> { TasksRoute() }`. Use the `Navigator` argument for navigation.
10. Add `implementation(projects.feature.tasks.api)` and `implementation(projects.feature.tasks.impl)` to
    `app/build.gradle.kts`. To open the screen, call `navigator.navigate(TasksKey)` from another feature that
    depends on `feature:tasks:api`, or change the start key in `AppNavDisplay`.
11. Add `TasksScreenScreenshotTest` and record it with `./gradlew :feature:tasks:impl:recordRoborazziDebug`.
12. Run `./gradlew ktlintFormat detekt assertModuleGraph testDebugUnitTest`.
13. If the feature adds a library or a new kind of module, add an ADR in the repo's `docs/adr/` and update
    `docs/ARCHITECTURE.md`.

Do not import `feature.notes.impl` from `feature.tasks.impl`. If two features need the same logic, move it to
`core` (a use case in `core:domain`) once the second use exists.
