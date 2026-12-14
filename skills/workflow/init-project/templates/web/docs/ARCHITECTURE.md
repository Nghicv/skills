# Architecture: web

## Layout

```
src/
  app/                          routes only: layout, pages, loading and error states, providers
    layout.tsx                  html shell, wraps children in <Providers>
    providers.tsx               client providers (TanStack Query client)
    notes/page.tsx              composes NoteForm and NotesList from @/features/notes
    notes/loading.tsx  notes/error.tsx
  features/
    notes/
      index.ts                  the feature's public API; nothing else is imported from outside
      api/notes-api.ts          typed calls to the backend, each returns Result<T>
      actions/create-note.ts    server action: parse FormData with Zod, call the API, update the cache tag
      actions/delete-note.ts
      hooks/use-create-note.ts  client hook around the create action (pending state, error text)
      components/               notes-list (server), note-item (server), note-form (client)
      model/note-errors.ts      AppError → message for this feature
  shared/
    lib/                        result.ts, app-error.ts, http.ts (fetch + Zod + Result), env.ts
    ui/                         button, empty-state, error-state
packages/shared/src/notes.ts    Zod schemas and types shared with api/ (root of the repo)
```

## Dependencies

```
app → features/<x>/index.ts → components → hooks → actions → api → shared/lib/http → backend
                                     ↘ model        ↘ @<app>/shared schemas
```

| From | May import | Enforced by |
| --- | --- | --- |
| `src/app/**` | `src/app/**`, a feature's `index.ts`, `src/shared/**` | eslint-plugin-boundaries |
| `src/features/<x>/**` | the same feature, another feature's `index.ts`, `src/shared/**` | eslint-plugin-boundaries |
| `src/shared/**` | `src/shared/**` only | eslint-plugin-boundaries |

Packages (`react`, `next`, `zod`, `@<app>/shared`) may be imported anywhere. Adding a runtime dependency needs an
ADR in the repo's `docs/adr/`.

## Data flow

Reading `/notes`:

1. `app/notes/page.tsx` renders `<NotesList />` (server component).
2. `NotesList` calls `notesApi.list()`; `request()` in `shared/lib/http.ts` fetches `API_URL/notes` with the
   bearer token, validates the JSON with `notesSchema`, and returns `Result<Note[]>`.
3. On `ok: false` the list renders `ErrorState` with `describeNoteError(error)`; on an empty list, `EmptyState`.

Creating a note:

1. `NoteForm` (client) submits to `createNote` through `useCreateNote` (`useActionState`).
2. `createNote` (server action) parses the form with `createNoteInputSchema`, calls `notesApi.create`, and on
   success calls `updateTag("notes")` so the list re-renders with fresh data.
3. Failures come back as `{ status: "failed", error }`; the hook turns them into text for the form.

Unexpected exceptions (a bug, not an expected failure) reach `app/notes/error.tsx`.

## Client state

Server components and server actions cover reading and writing. TanStack Query (`app/providers.tsx`) is there for
data the browser itself must fetch, poll or cache across navigations. Put its hooks in `features/<x>/hooks/` and
call the feature's `api/` functions through a route handler or server action, never the backend directly from the
browser (the API token is server-only).

## Decisions

Structural changes are recorded in the repo's `docs/adr/`. Update this file in the same change.
