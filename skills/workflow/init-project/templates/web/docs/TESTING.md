# Testing: web

| Layer | What to test | How |
| --- | --- | --- |
| `api/` | each `Result` branch: data, network error, 404, schema mismatch, 204 | `vi.spyOn(globalThis, "fetch")` returning `Response.json(...)` |
| `model/` | every `AppError` kind maps to a message | plain function calls |
| `components/` (client) | what the user sees and what is sent on submit | Testing Library + `userEvent`; mock the action module with `vi.mock` |
| `actions/` | input validation and the returned state | call the function with a `FormData`; mock the feature's `api` |
| Pages, full flow | a note can be added and shown | Playwright in `e2e/`, run locally, not in PR CI |

- Tests live next to the code: `notes-api.ts` → `notes-api.test.ts`.
- Query by role and label (`getByRole`, `getByLabelText`), not by class or test id.
- One behaviour per test; arrange, act, assert separated by a blank line.
- Mocks are restored after each test (`restoreMocks` in `vitest.config.ts`); Testing Library cleans up the DOM
  (`vitest.setup.ts`).
- Server components that `await` data are covered through their `api` and `model` tests and by e2e, not rendered in
  Vitest.

Commands, inside `web/`:

```sh
pnpm test
pnpm exec vitest src/features/notes
pnpm e2e
```

CI runs `pnpm lint`, `pnpm typecheck` and `pnpm test` on every PR that touches `web/` or `packages/shared/`.
