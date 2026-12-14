# Adding a feature: web

The example feature is `notes`. To add a feature called `tasks`:

1. If the backend shares the shapes, add `packages/shared/src/tasks.ts` with `taskSchema`, `tasksSchema`,
   `createTaskInputSchema` and their `z.infer` types, and export them from `packages/shared/src/index.ts`.
2. Create `src/features/tasks/` with the same folders as `notes`: `api/`, `actions/`, `hooks/`, `components/`,
   `model/`, and `index.ts`.
3. Write `api/tasks-api.test.ts` first (data, network error, schema mismatch), run `pnpm test`, watch it fail.
4. Implement `api/tasks-api.ts` with `request()` from `@/shared/lib/http`, one method per endpoint, and a cache tag
   `tasksTag`.
5. Add `model/task-errors.ts` (`describeTaskError(error: AppError): string`) and its test.
6. Add server actions in `actions/` (`"use server"`): parse input with the shared schema, call the API, return a
   state union, call `updateTag(tasksTag)` on success.
7. Add components: a server component for the list, a client component for the form using a hook in `hooks/`.
   Test the client component with Testing Library.
8. Export only what pages need from `index.ts`.
9. Add `src/app/tasks/page.tsx` (plus `loading.tsx` and `error.tsx`) composing the exported components.
10. Run `pnpm lint`, `pnpm typecheck`, `pnpm test`.
11. If the feature adds a dependency or a new kind of folder, add an ADR in the repo's `docs/adr/` and update
    `docs/ARCHITECTURE.md`.

Do not import `src/features/notes/api/...` from `tasks`; use `@/features/notes` (its `index.ts`) or move the shared
piece to `src/shared/` once a second feature needs it.
