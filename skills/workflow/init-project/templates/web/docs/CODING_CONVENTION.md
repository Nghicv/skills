# Coding convention: web

## Naming

- Files and folders: kebab-case (`note-form.tsx`, `use-create-note.ts`). One exported component per file, named
  in PascalCase after the file (`NoteForm`).
- Hooks start with `use`. Server actions are verbs (`createNote`, `deleteNote`).
- API objects: `<x>Api` with methods `list`, `get`, `create`, `update`, `remove`.
- Types: PascalCase, no `I` prefix. Zod schemas: camelCase ending in `Schema`; the type is `z.infer` of it.
- Tests: `<file>.test.ts(x)` next to the file; `describe` names the unit, `it` states the behaviour.

## Files

- Pages (`src/app/**/page.tsx`) compose feature components and hold no logic or data fetching of their own.
- A feature exports only what pages need from `index.ts`. Do not re-export internals "just in case".
- Imports: `@/` for `src/`, relative paths inside a feature. Biome sorts imports (`organizeImports`).

## Errors

- Expected failures are values: `Result<T>` with an `AppError` (`network`, `not_found`, `invalid`, `unexpected`).
- Messages for users come from the feature's `model/<x>-errors.ts`, never from raw error objects.
- Throw only for bugs; `error.tsx` boundaries show them.
- Validate every external input with Zod: API responses (`request()`), form data (server actions), env (`env.ts`).

## State

- Server data is read in server components. After a write, the server action calls `updateTag(<tag>)`.
- Form state and pending flags: `useActionState` inside a feature hook.
- Browser-fetched data: TanStack Query in a feature hook. No global client store.

## Style

- Formatting is Biome's (2 spaces, double quotes, no semicolons, 110 columns). Run `pnpm format`.
- TypeScript strict with `noUncheckedIndexedAccess`; handle the `undefined` instead of asserting it away.
- Use `import type` for types (Biome `useImportType`).

## Limits (enforced)

| Limit | Value | Tool |
| --- | --- | --- |
| File length | 400 lines | ESLint `max-lines` |
| Function length | 60 lines | ESLint `max-lines-per-function` |
| Parameters | 7 | ESLint `max-params` |
| `any` | not allowed | Biome `noExplicitAny` |
| Feature boundaries | see `ARCHITECTURE.md` | eslint-plugin-boundaries |
| `@ts-ignore` / directives without reason | not allowed | ESLint `ban-ts-comment`, `eslint-comments/require-description` |

## Comments

None, except the keep list in the root `AGENTS.md` (license, public API contract, external constraint with a link,
tool directives with a reason such as `// biome-ignore lint/<rule>: <reason>`). If code needs explaining, rename or
extract.
