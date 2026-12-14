# Platform: web (Next.js)

Folder: `web/`. One per repo. Shares `pnpm-workspace.yaml`, the root `package.json`, `biome.json` and
`packages/shared/` with `api/`: whichever of web and be is added first creates them, the other reuses them.

## Ask the owner

- Display name (`--name`), used for the page title and, in kebab case, for package names (`@<slug>/web`,
  `@<slug>/shared`).
- Deploy target (Vercel or Cloudflare). Nothing in the template depends on it; note the answer for the release
  setup.

## Generate

```sh
python3 <skill-dir>/scripts/init.py web --name "<Display Name>"
```

## Toolchain

Node.js 24+ and pnpm (the root `package.json` pins `pnpm@12.29.0` in `packageManager`; Corepack or pnpm itself
fetches that version), lefthook. Playwright browsers only for local e2e (`pnpm exec playwright install`).
Install only with the owner's approval.

After generating, run `pnpm install` at the repo root. It creates `pnpm-lock.yaml`, which must be committed: CI
installs with `--frozen-lockfile`.

## What it creates

- `web/` with `src/app` (thin routes), `src/features/notes` (example feature: api, actions, hooks, components,
  model, tests), `src/shared/{lib,ui}`, `e2e/` (Playwright, not in PR CI), docs, `eslint.config.mjs`,
  `vitest.config.ts`, `.env.example`.
- If missing: root `package.json`, `pnpm-workspace.yaml` (workspace list, version catalog, allowed build scripts),
  `biome.json`, `packages/shared/` (Zod note schemas, package `@<slug>/shared`).
- Root blocks: CI filter (`web/**` and `packages/shared/**` and the root pnpm files) + job + `ci-ok` need,
  lefthook Biome/ESLint (pre-commit) and type check + tests (pre-push), repo map entry in `AGENTS.md`, hook lint
  command in `tools/agent-hooks/platforms.conf`, `.claude/rules/web.md`.

Versions are pinned in `web/package.json` and in the `catalog:` of `pnpm-workspace.yaml` (shared with `api/`).

## Smoke

Run from the generated `web/` folder by `scripts/smoke.sh`. Needs network for `pnpm install`.

```sh smoke
pnpm install
pnpm run lint
pnpm run typecheck
pnpm run test
pnpm --dir ../packages/shared run lint
pnpm --dir ../packages/shared run typecheck
```

## Probe

`smoke.sh` writes these into the generated folder to check the post-edit hook. First line is the path, the rest
is the content. The lint probe must fail the platform's lint; the comment probe must pass lint and contain one
comment outside the keep list.

```text lint-probe
src/shared/lib/probe.ts
export const  probe=1
```

```text comment-probe
src/shared/lib/probe.ts
export const probe = 1 // explain the number
```
