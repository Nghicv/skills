# Web: deploy and rollback

## Preflight

- `version` in `package.json` bumped and committed; lint, typecheck and tests pass on the commit.
- Clean, pushed commit: the router's `tag_local_release.sh --check`.
- Note the current production deployment (Vercel: `vercel ls --environment production`, Cloudflare: `wrangler deployments list`): it is
  the rollback target.
- Plan shown to the owner: commit, host, project/Worker, production URL, rollout (straight to production, or staged
  then promoted), rollback target. Deploy only after an explicit yes.

## Vercel

Run from the linked folder (runbook).

```bash
vercel pull --yes --environment=production
vercel build --prod
vercel deploy --prebuilt --prod                  # straight to production
vercel deploy --prebuilt --prod --skip-domain    # staged: production build, domains not moved yet
vercel promote <deployment-url>                  # after checking the staged URL, with approval
```

`vercel pull` writes production environment values to `.vercel/`; it stays gitignored and is never printed.

Trigger `main`: nothing to deploy. After the push, `vercel ls --environment production` (or `vercel inspect <url>`) shows the production
deployment for the commit; report its state, then tag.

Trigger `tag`: after approval, `git tag <prefix>/v<version> && git push origin <prefix>/v<version>`, then watch the run
(`gh run watch`). No local tag: the CI tag is the record.

### Rollback

```bash
vercel rollback <previous-deployment-url-or-id>   # with approval
vercel rollback status
vercel promote <deployment-url-or-id>             # undo: re-enables auto-assignment of production domains
```

Hobby plans can roll back only to the immediately previous production deployment. After a rollback Vercel stops
assigning production domains to new deployments until a `vercel promote`. Environment variables are not rolled back.

## Cloudflare

Run from the platform root.

```bash
pnpm run deploy:staging     # when the app has a staging environment; check the staging URL
pnpm run deploy             # production, with approval
wrangler deployments list   # confirm the new version is at 100%
```

### Rollback

```bash
wrangler versions list
wrangler rollback <version-id> --message "<reason>"   # with approval
```

Rollback moves the Worker code back; it does not touch data, secrets or bindings created since. Fix forward with a
new release afterwards.

## After the deploy

Open the production URL, check the pages the release touched, watch errors for the first hour (Vercel: Logs /
Observability; Cloudflare: `wrangler tail` or Workers Logs). Then tag (router) and report the deployment URL and id.
