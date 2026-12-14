- `web/`: Next.js web app (TypeScript, React). Deploys as a Next.js app. Shares Zod schemas with `api/` through
  `packages/shared/`. Lint `pnpm lint`, types `pnpm typecheck`, test `pnpm test` (inside the folder, after
  `pnpm install` at the root). Rules: `web/AGENTS.md`.
