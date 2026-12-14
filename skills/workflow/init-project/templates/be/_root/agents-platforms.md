- `api/`: backend on Cloudflare Workers (Hono, D1 with Drizzle). Deploys with `wrangler deploy`. Shares Zod
  schemas with `web/` through `packages/shared/`. Lint `pnpm lint`, types `pnpm typecheck`, test `pnpm test`
  (inside the folder, after `pnpm install` at the root). Rules: `api/AGENTS.md`.
