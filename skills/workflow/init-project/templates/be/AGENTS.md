# api

Backend on Cloudflare Workers: Hono for HTTP, D1 (SQLite) through Drizzle, Zod schemas shared with `web/` in
`packages/shared/`. Organised by module; services are plain functions wired once per request.

`src/index.ts` → `src/app.ts` (middleware, routes) → `modules/<x>/routes.ts` → `service.ts` → `repository.ts` → D1

## Where new code goes

| You are adding | Put it in |
| --- | --- |
| A new resource or feature | `src/modules/<x>/` copied from `src/modules/notes/` |
| An endpoint | `src/modules/<x>/routes.ts`: validate with `zValidator` and the shared schema, call `c.var.services.<x>` |
| Business rules | `src/modules/<x>/service.ts` (no Hono, no Drizzle; dependencies come in as arguments) |
| Queries | `src/modules/<x>/repository.ts` (interface + D1 implementation) |
| A table or column | `src/modules/<x>/table.ts`, re-exported from `src/db/schema.ts`, then `pnpm db:generate` |
| A request or response shape `web/` also uses | `packages/shared/src/<x>.ts` (Zod schema + inferred type) |
| Wiring a module | `src/services.ts` (`liveServices`) and `src/app.ts` (`.route("/<x>", <x>Routes)`) |
| Middleware, errors, auth | `src/core/` |
| A binding or secret | `wrangler.jsonc` (bindings) or `wrangler secret put` (secrets), its type in `src/env.ts` and `src/testing/env.d.ts` |
| A test fake | `src/testing/` |

A module never imports another module; `src/core/` never imports a module (eslint-plugin-boundaries). Drizzle is
imported only in `repository.ts`, `table.ts` and `src/core/database.ts`; services never import Hono
(ESLint `no-restricted-imports`).

## Changing `packages/shared`

`packages/shared/` is the contract between `api/` and `web/`; both type-check and test against it, and CI runs both
jobs when it changes.

- The API owns the data: add fields here first, then let `web/` use them.
- Keep the change backward compatible: a new field is optional or has a default (`.default(false)`) until both sides
  use it. Never rename or remove a field in the same change that stops using it.
- After the change run `pnpm typecheck && pnpm test` from the repo root (it covers both platforms). Fix both sides,
  or stop and say which side breaks; never finish with the web app broken.
- Look at the web app only where it uses the schema you changed:
  `grep -rln "@__APP_SLUG__/shared" web/src`, then read those files. Do not explore the rest of `web/`.

## Commands

Run `pnpm install` once at the repo root. The first install creates `pnpm-lock.yaml`; commit it, CI installs
with `--frozen-lockfile`. Then, inside `api/`:

| What | Command |
| --- | --- |
| Local server | `cp .dev.vars.example .dev.vars`, `pnpm db:migrate:local`, `pnpm dev` |
| Lint (Biome + ESLint) | `pnpm lint` |
| Format and safe fixes | `pnpm format` |
| Type check | `pnpm typecheck` |
| Tests (Workers runtime, local D1) | `pnpm test` |
| New migration after a table change | `pnpm db:generate` |
| Apply migrations to the real database, deploy | only through `/release be` (plan, approval, migrations first, staging first) |

CI runs lint, type check and tests on every PR that touches `api/` or `packages/shared/`.

## Rules

- Routes do HTTP only: parse and validate input, call one service method, pick the status code.
- Services take a repository, a clock and an id generator; they throw `AppError` for expected failures, which
  `src/core/on-error.ts` turns into `{ error: { code, message } }` with the right status.
- Every request body is validated with a Zod schema from `@<app>/shared` before it reaches a service.
- Secrets come from `c.env`, set with `wrangler secret put`; locally from `.dev.vars` (gitignored). Never commit them.
- Schema changes go through `pnpm db:generate`; never edit an applied migration.
- No `any` (Biome `noExplicitAny`), no `!` assertions (Biome `noNonNullAssertion`), `noUncheckedIndexedAccess` is on.
- Size: file 400 lines (ESLint `max-lines`), function 60 lines (`max-lines-per-function`), 7 parameters (`max-params`).
- `@ts-ignore` is banned; `@ts-expect-error` and `eslint-disable` need a reason (ESLint `ban-ts-comment`,
  `eslint-comments/require-description`).
- No comments outside the keep list in the root `AGENTS.md`.

## Docs

- `docs/ARCHITECTURE.md` layers, dependency rules, request flow of the notes module.
- `docs/CODING_CONVENTION.md` naming, files, errors, style.
- `docs/TESTING.md` unit and integration tests, fakes, commands.
- `docs/ADDING_A_FEATURE.md` step by step recipe.
