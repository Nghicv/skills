# Coding convention: api

## Naming

- Files: kebab-case. Module folders are plural nouns (`notes`, `tasks`) and contain `table.ts`, `repository.ts`,
  `service.ts`, `routes.ts` and their tests.
- `create<X>Service(deps)` returns the service object; its type is `<X>Service = ReturnType<typeof create<X>Service>`.
- Repositories: interface `<X>Repository`, D1 implementation `D1<X>Repository`, fake `Memory<X>Repository`.
- Routes: `<x>Routes`, mounted at `/<x>` in `app.ts`. Paths are plural nouns; `/:id` for one item.
- Tests: `describe` names the unit or `METHOD /path`, `it` states the behaviour.

## Structure

- Services are objects of functions created from explicit dependencies. No module-level state, no singletons.
  Time and ids are injected; never call `new Date()` or `crypto.randomUUID()` inside a service.
- Routes chain on one `new Hono<AppEnv>()` so `AppType` keeps every route's types.
- `c.env` is read in `services.ts` and middleware, not in services.

## Errors

- Expected failures: `throw new AppError(code, message, status)` or a helper such as `AppError.notFound("Note")`.
- Invalid input never reaches a service: `zValidator("json", schema)` answers 400.
- Unexpected errors are logged once in `onError` as JSON with the request id. Do not catch and re-log.
- Error body shape is fixed: `{ "error": { "code": "...", "message": "..." } }`.

## Data

- Shapes that cross the wire are Zod schemas in `packages/shared`; types are `z.infer` of them.
- Columns are snake_case in SQL, camelCase in Drizzle (`createdAt: text("created_at")`).
- Timestamps are ISO 8601 strings in UTC.

## Style

- Formatting is Biome's (2 spaces, double quotes, no semicolons, 110 columns). Run `pnpm format`.
- TypeScript strict with `noUncheckedIndexedAccess`. Use `import type` for types (Biome `useImportType`).

## Limits (enforced)

| Limit | Value | Tool |
| --- | --- | --- |
| File length | 400 lines | ESLint `max-lines` |
| Function length | 60 lines | ESLint `max-lines-per-function` |
| Parameters | 7 | ESLint `max-params` |
| `any` | not allowed | Biome `noExplicitAny` |
| Module boundaries, Drizzle and Hono placement | see `ARCHITECTURE.md` | eslint-plugin-boundaries, `no-restricted-imports` |
| `@ts-ignore` / directives without reason | not allowed | ESLint `ban-ts-comment`, `eslint-comments/require-description` |

## Comments

None, except the keep list in the root `AGENTS.md` (license, public API contract, external constraint with a link,
tool directives with a reason such as `// biome-ignore lint/<rule>: <reason>`). If code needs explaining, rename or
extract.
