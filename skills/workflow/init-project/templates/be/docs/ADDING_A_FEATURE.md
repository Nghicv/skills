# Adding a feature: api

The example module is `notes`. To add a module called `tasks`:

1. Add the shapes to `packages/shared/src/tasks.ts` (`taskSchema`, `createTaskInputSchema`, inferred types) and
   export them from `packages/shared/src/index.ts`.
2. Create `src/modules/tasks/table.ts` with the Drizzle table, export it from `src/db/schema.ts`, and run
   `pnpm db:generate --name create_tasks`. Commit the new file in `migrations/` and the updated `migrations/meta/`.
3. Write `src/modules/tasks/service.test.ts` first with a `MemoryTasksRepository` in `src/testing/`, a fixed clock
   and fixed ids. Run `pnpm test` and watch it fail.
4. Write `repository.ts`: the `TasksRepository` interface and `D1TasksRepository` using Drizzle.
5. Write `service.ts`: `createTasksService({ repository, now, newId })`, throwing `AppError` for expected failures.
6. Write `routes.ts`: `export const tasksRoutes = new Hono<AppEnv>()` with `zValidator` on every body and one
   service call per handler.
7. Wire it: add `tasks: createTasksService(...)` to `Services` and `liveServices` in `src/services.ts`, and
   `.route("/tasks", tasksRoutes)` in `src/app.ts`.
8. Write `routes.test.ts` with `createApp().request(...)` for each status code the routes return.
9. Run `pnpm lint`, `pnpm typecheck`, `pnpm test`, then `pnpm db:migrate:local` and try it with `pnpm dev`.
10. If the module adds a dependency, a binding or a new kind of folder, add an ADR in the repo's `docs/adr/` and
    update `docs/ARCHITECTURE.md`.

Do not import `src/modules/notes/...` from `tasks` (eslint-plugin-boundaries fails). If `tasks` needs notes,
declare the small interface it needs in `tasks/service.ts` (for example `{ list(): Promise<Note[]> }`), add it to
`TasksServiceDeps`, and pass `services.notes` in `src/services.ts`.
