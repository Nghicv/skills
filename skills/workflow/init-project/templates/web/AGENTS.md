# web

Next.js app (App Router, React Server Components), TypeScript strict. Organised by feature; every network call
returns a `Result` instead of throwing. Zod schemas shared with `api/` live in `packages/shared/`.

`src/app/<route>` (thin pages) → `src/features/<x>/index.ts` → `components` → `hooks` / `actions` → `api` → `src/shared/lib/http.ts` → `api/`

## Where new code goes

| You are adding | Put it in |
| --- | --- |
| A page or route | `src/app/<route>/page.tsx`; import only from `@/features/<x>` (its `index.ts`) and `@/shared` |
| A feature | `src/features/<x>/` copied from `src/features/notes/` |
| Reading data | `src/features/<x>/api/<x>-api.ts`, called from a server component |
| Writing data | `src/features/<x>/actions/<verb>-<x>.ts` (`"use server"`, validate with Zod) |
| Client state or interaction | `src/features/<x>/hooks/use-<thing>.ts`; TanStack Query only for data the browser must fetch or poll itself |
| Error and display rules of a feature | `src/features/<x>/model/` |
| A request or response shape the API also uses | `packages/shared/src/<x>.ts` (Zod schema + inferred type) |
| A UI piece used by two or more features | `src/shared/ui/` |
| A helper used by two or more features | `src/shared/lib/` |

A feature imports another feature only through its `index.ts`. `src/shared/` never imports a feature.
Both are enforced by eslint-plugin-boundaries (`eslint.config.mjs`).

## Changing `packages/shared`

`packages/shared/` is the contract between `api/` and `web/`; both type-check and test against it, and CI runs both
jobs when it changes.

- `api/` owns the data: a field the web needs that the API does not return yet is an API change. Make it in `api/`
  too, keeping to `api/AGENTS.md`, or ask first if the task was web only.
- Keep the change backward compatible: a new field is optional or has a default (`.default(false)`) until both sides
  use it. Never rename or remove a field in the same change that stops using it.
- After the change run `pnpm typecheck && pnpm test` from the repo root (it covers both platforms). Fix both sides,
  or stop and say which side breaks; never finish with the API broken.
- Look at the API only where it uses the schema you changed:
  `grep -rln "@__APP_SLUG__/shared" api/src`, then read those files. Do not explore the rest of `api/`.

## Commands

Run `pnpm install` once at the repo root. The first install creates `pnpm-lock.yaml`; commit it, CI installs
with `--frozen-lockfile`. Then, inside `web/`:

| What | Command |
| --- | --- |
| Dev server | `pnpm dev` (needs `API_URL` and `API_TOKEN`, see `.env.example`; put them in `.env.local`) |
| Lint (Biome + ESLint) | `pnpm lint` |
| Format and safe fixes | `pnpm format` |
| Type check | `pnpm typecheck` |
| Unit tests | `pnpm test` |
| End-to-end tests (local only) | `pnpm e2e` (`pnpm exec playwright install` once) |
| Production build | `pnpm build` |

CI runs lint, type check and unit tests on every PR that touches `web/` or `packages/shared/`.

## Rules

- Server components by default. Add `"use client"` only to components that need state, effects or event handlers.
- Writes go through server actions; they parse their input with the shared Zod schema before calling the API.
- Network code returns `Result<T>` (`src/shared/lib/result.ts`); components turn an `AppError` into text with the
  feature's `model/<x>-errors.ts`. Do not throw for expected failures.
- Read environment variables only through `src/shared/lib/env.ts` (validated by Zod).
- No `any` (Biome `noExplicitAny`), no `!` assertions (Biome `noNonNullAssertion`), `noUncheckedIndexedAccess` is on.
- Size: file 400 lines (ESLint `max-lines`), function 60 lines (`max-lines-per-function`), 7 parameters (`max-params`).
- `@ts-ignore` is banned; `@ts-expect-error` and `eslint-disable` need a reason (ESLint `ban-ts-comment`,
  `eslint-comments/require-description`).
- No comments outside the keep list in the root `AGENTS.md`.

## Docs

- `docs/ARCHITECTURE.md` layers, dependency rules, data flow of the notes feature.
- `docs/CODING_CONVENTION.md` naming, files, errors, state, style.
- `docs/TESTING.md` what to test where, fakes, commands.
- `docs/ADDING_A_FEATURE.md` step by step recipe.
