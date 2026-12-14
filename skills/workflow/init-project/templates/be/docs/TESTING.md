# Testing: api

All tests run inside the Workers runtime (workerd) through `@cloudflare/vitest-plugin`, with the bindings from
`wrangler.jsonc` and a local D1.

| Layer | What to test | How |
| --- | --- | --- |
| `service.ts` | every rule and error path | `create<X>Service` with `Memory<X>Repository`, a fixed clock and fixed ids |
| `routes.ts` + repository | status codes, validation, auth, JSON shape, real SQL | `createApp().request(path, init, env)` against local D1 |

- `src/testing/apply-migrations.ts` (a Vitest setup file) applies `migrations/` before each test file. Storage is
  fresh per test file and shared by the tests inside one file, so tests in a file must not depend on each other's
  rows: use distinct values and `toContainEqual` instead of exact lists.
- Test bindings (`API_TOKEN`, `TEST_MIGRATIONS`) are set in `vitest.config.ts` and typed in `src/testing/env.d.ts`.
- Prefer fakes from `src/testing/` over mocking libraries.
- One behaviour per test; arrange, act, assert separated by a blank line.

Commands, inside `api/`:

```sh
pnpm test
pnpm exec vitest src/modules/notes/service.test.ts
```

CI runs `pnpm lint`, `pnpm typecheck` and `pnpm test` on every PR that touches `api/` or `packages/shared/`.
