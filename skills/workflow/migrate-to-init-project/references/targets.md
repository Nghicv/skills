# Common starting layouts and how they reach the target

The target is always the matching `init-project` template (`$IP/templates/<type>/`). These are the usual paths from
what existing projects look like. Each arrow is one or more plan steps; each step keeps the build green.

## Android

| Today | Steps |
| --- | --- |
| One `app` module, packages by layer (`ui/`, `data/`, `model/`) | 1. Add `build-logic/` convention plugins and the version catalog while still one module. 2. Extract `core:model` (plain Kotlin types). 3. Extract `core:database` / `core:network` behind interfaces. 4. Extract `core:data` (repositories). 5. Per feature: `feature:<x>:api` (navigation key) and `feature:<x>:impl` (screens, view models). 6. Add `modules-graph-assert` and the Konsist rules when the modules exist. |
| One `app` module, packages by feature | Skip to step 5 per feature after extracting the `core` modules its code needs. |
| Multi-module, different names | Map modules to the target names in the plan; rename only when the owner wants it (renames touch every Gradle file). |
| Dagger/Koin, no Hilt | Keep the DI framework until every feature is modular; switching DI is its own step series. |
| XML views | Out of scope for structure; a screen moves as it is. Compose migration is separate work. |

## iOS

| Today | Steps |
| --- | --- |
| One app target, folders by type (`Views/`, `ViewModels/`, `Services/`) | 1. Create `Packages/` with `Core` and `DesignSystem` local packages; move types with no UI dependencies first. 2. Per feature: a package with `<F>Interface`, `<F>` (logic, no SwiftUI), `<F>UI`, `<F>Testing` targets; move the model and protocols to Interface, the view model and repository to the logic target, views to UI. 3. Wire it in one composition root (`AppComposition`). |
| Singletons (`shared`) used everywhere | Before moving a feature, pass the singleton in through the initializer at its call sites (one step per feature), then move. |
| `.xcodeproj` only, no XcodeGen | Keep the project file; adopting XcodeGen is an optional step after the packages exist. |
| UIKit screens | A screen moves into `<F>UI` as it is; logic moves out of the view controller into the view model first. |

## Web (Next.js or React)

| Today | Steps |
| --- | --- |
| `components/`, `hooks/`, `lib/` by type | 1. Add path aliases `@/features`, `@/shared`. 2. Move truly shared UI and helpers to `src/shared/`. 3. Per feature: `src/features/<x>/` with `components`, `hooks`, `api`, `actions`, `model`, `index.ts`; pages import only from the feature's `index.ts`. 4. Add `eslint-plugin-boundaries` rules once the folders exist. |
| `pages/` router | Stay on it; the feature folders do not depend on the router. App Router migration is separate work. |
| Data fetching in components | Move it into the feature's `api/` (reads) and `actions/` (writes) one feature at a time. |

## Backend (Node: Express, Hono, Fastify)

| Today | Steps |
| --- | --- |
| `routes/`, `controllers/`, `models/` by type | Per resource: `src/modules/<x>/` with `routes`, `service` (no framework, no ORM), `repository` (interface + implementation), tests; wire it once per request. |
| Logic inside route handlers | Characterization tests on the HTTP level first, then extract the service, then the repository. |
| Not on Cloudflare Workers | The module layout applies to any runtime; moving runtime or database is not part of this migration. |

## Go tool

| Today | Steps |
| --- | --- |
| Everything in `main` or one package | 1. `cmd/<name>/main.go` only calls `internal/cli`. 2. Per command group: `internal/<feature>/` with `service.go` (no I/O), `store.go` behind an interface, `command.go`. |
| Global flags and state | Pass dependencies through a `Deps` struct built in `internal/cli`. |
