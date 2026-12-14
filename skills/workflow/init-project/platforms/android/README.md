# Platform: android (Kotlin, Jetpack Compose, multi-module)

Folder: `android/`. One per repo.

## Ask the owner

- Display name (`--name`), shown as the launcher label (`app_name`).
- Application id (`--id`, reverse DNS such as `com.acme.notes`). It is also the base Kotlin package of every
  module. Default: `com.example.<name without dashes>`; tell the owner it cannot change after the first Play upload.

## Generate

```sh
python3 <skill-dir>/scripts/init.py android --name "<Display Name>" --id <application.id>
```

## Toolchain

- JDK 17 to run Gradle. Unit tests run on a JDK 21 toolchain (Robolectric needs it for SDK 36+); Gradle finds an
  installed 21 or downloads one through the foojay resolver. CI uses JDK 21 for both.
- Android SDK with platform 37.1 (AGP installs a missing platform when the SDK licences are accepted). Set
  `ANDROID_HOME`, or `sdk.dir` in `android/local.properties` (gitignored).
- Everything else (Gradle 9.9 wrapper, AGP, Kotlin, ktlint, detekt, Konsist) comes through Gradle.
- Optional, for the agent post-edit hook: `ktlint` 2.x and `detekt` 1.23 CLIs (`brew install ktlint detekt`).
  Without `ktlint` the hook only prints a note; Gradle, lefthook and CI still lint.
- lefthook for git hooks.

Install only with the owner's approval.

## Versions

Pinned in `android/gradle/libs.versions.toml` (checked 2026-12-14): Kotlin 2.5.0, AGP 9.5.3 (built-in Kotlin),
Gradle 9.9.4, KSP 2.3.15, Hilt 2.61 + androidx.hilt 1.4.0, Compose BOM 2026.12.00, Navigation 3 1.2.2,
Lifecycle 2.11.1, Room 2.8.5, Retrofit 3.0.0, OkHttp 5.5.1, kotlinx.serialization 1.13.0, coroutines 1.11.0,
Robolectric 4.18.1, Roborazzi 1.82.0, Turbine 1.2.1, Konsist 1.0.0-beta.1, ktlint 2.0.0, detekt 1.23.8,
module-graph-assertion 2.9.1. Hilt needs `kotlin-metadata-jvm` 2.5.0 on the processor path to read Kotlin 2.5
metadata; `convention.hilt` adds it.

## What it creates

- `android/` with `app`, `core:{model,common,database,network,data,designsystem,ui,testing}`,
  `feature:notes:{api,impl}`, `architecture-test` (Konsist), `build-logic/convention` plugins, version catalog,
  `config/detekt.yml`, `.editorconfig`, Gradle wrapper, docs and `AGENTS.md`.
- Root blocks: CI filter + `android` job + `ci-ok` need, lefthook ktlint/detekt (pre-commit) and module graph, unit
  tests and Android Lint (pre-push), repo map entry in `AGENTS.md`, hook lint command in
  `tools/agent-hooks/platforms.conf`, `.claude/rules/android.md`.

## Smoke

Run from the generated `android/` folder by `scripts/smoke.sh`: the PR CI tasks. The first run downloads Gradle and
dependencies and takes several minutes.

```sh smoke
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
./gradlew --quiet ktlintCheck detekt assertModuleGraph testDebugUnitTest
```

`./gradlew assembleDebug` is not part of smoke or CI (owner decision); run it by hand after changing versions.

## Probe

`smoke.sh` writes these into the generated folder to check the post-edit hook. First line is the path relative to
`android/`, the rest is the content.

```text lint-probe
core/model/src/main/kotlin/Probe.kt
fun  probe( ) = 1
```

```text comment-probe
core/model/src/main/kotlin/Probe.kt
fun probe(value: Int): Int = value + 1 // explain the number
```
