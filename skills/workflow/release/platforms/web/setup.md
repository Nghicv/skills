# Web release setup

```bash
S="$(ls -d ~/.claude/skills/release ~/.agents/skills/release 2>/dev/null | head -1)"
```

## 1. Find the platform root and tag prefix

- Monorepo (root `AGENTS.md` contains `init-project:root`, or `web/package.json` exists): root `web`.
- Otherwise the folder holding the app's `package.json` and `next.config.*` (usually `.`).
- Tag prefix `web` unless the repo already tags web releases another way.

## 2. Ask the owner

- Host: Vercel or Cloudflare (Workers). Detect a hint first: `.vercel/`, `vercel.json` → Vercel; `wrangler.toml` /
  `wrangler.jsonc`, `@opennextjs/cloudflare` in `package.json` → Cloudflare.
- Production trigger: `local` (default), `tag` (CI on `<prefix>/v*`), or `main` (Vercel git integration).

## 3a. Vercel

1. Owner steps (list them, do not do them): create the project, connect the GitHub repo, set Root Directory to `web`
   in a monorepo, add production environment variables in the dashboard.
2. Link locally from the folder the CLI should run in: the repo root for a monorepo (`vercel link --repo`), the app
   folder otherwise (`vercel link`). `.vercel/` must be gitignored (`vercel link` adds it; check).
3. Previews: Vercel's git integration builds every pull request; nothing to add to `ci.yml`.
4. Trigger `local` or `tag`: stop `main` from deploying to production by itself. Copy
   `$S/platforms/web/templates/vercel.json` to the platform root (merge `git.deploymentEnabled` into an existing
   `vercel.json`). Pull requests keep their previews.
5. Trigger `tag`: `cp $S/platforms/web/templates/release-web-vercel.yml .github/workflows/release-<prefix>.yml`,
   replace `__TAG_PREFIX__`. GitHub secrets: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` (the ids are in
   `.vercel/project.json`, or `.vercel/repo.json` for a repo link).

## 3b. Cloudflare

1. The app deploys with one script, `pnpm run deploy`. For Next.js that is the OpenNext adapter
   (`opennextjs-cloudflare build && opennextjs-cloudflare deploy`, wrangler config `main: .open-next/worker.js`,
   `assets.directory: .open-next/assets`); for a static site, `wrangler deploy` with an `assets` directory.
2. Staging: an `env.staging` block in the wrangler config and a `deploy:staging` script passing `--env staging`.
3. Previews per pull request: Cloudflare Workers Builds (dashboard → Worker → Settings → Builds) with non-production
   branch builds on; it is an owner step. Without it, there are no previews; never add a deploy to `ci.yml`.
4. Local auth: `wrangler login` once on the owner's machine. Never put `CLOUDFLARE_API_TOKEN` in the app's `.env`:
   `next build` loads `.env`, and the deployed Worker could carry the token. If a token is needed locally, export it
   in the shell for that one command.
5. Trigger `tag`: `cp $S/platforms/web/templates/release-web-cloudflare.yml .github/workflows/release-<prefix>.yml`,
   replace `__TAG_PREFIX__` and `__PLATFORM_ROOT__`. GitHub secrets: `CLOUDFLARE_API_TOKEN` (Workers edit rights),
   `CLOUDFLARE_ACCOUNT_ID`. With Workers Builds also on, turn off its production-branch deploy so a push to `main`
   does not deploy twice.

## 4. Both

- `.env.example` in the platform root lists the variable names the release needs (`RELEASE_TAG`, and
  no deploy credentials); `.env`, `.env.*`, `.dev.vars`, `.vercel/`, `.open-next/` and `.wrangler/` are gitignored.
- The CI templates use pnpm and Node 24; `pnpm/action-setup` reads the pnpm version from `packageManager` in the root
  `package.json`. Adjust to the repo's package manager if it is not pnpm.
- Write `<platform root>/docs/release-runbook.md` from `$S/templates/release-runbook.md`: platform root, tag prefix,
  host, trigger, project name or Worker name, production URL, staging URL, quirks.
- Verify: `vercel project list` / `wrangler whoami` work, `pnpm run build` passes, CI workflow parses
  (`ruby -ryaml -e 'YAML.load_file(ARGV[0])' <file>`).
