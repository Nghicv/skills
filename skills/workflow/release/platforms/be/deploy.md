# Backend: migrate, deploy, roll back

Run from the platform root. `pnpm exec wrangler` (or `npx wrangler`) uses the repo's pinned wrangler.

## Preflight

- `version` in `package.json` bumped and committed; lint, typecheck and tests pass.
- Clean, pushed commit: the router's `tag_local_release.sh --check`.
- Pending migrations: `wrangler d1 migrations list <db> --remote` (production) and with `--env staging`.
- Every migration is backward compatible with the code that is live now (add columns and tables; drop or rename
  only in a later release). Worker rollback does not undo a migration.

## Staging

```bash
wrangler d1 migrations apply <db>-staging --remote --env staging
wrangler deploy --env staging --message "v<version>"
```

Check the staging health request from the runbook and the endpoints the release touched.

## Production

Show the plan: commit, pending migrations (names), Worker name, current version id (`wrangler deployments list`),
D1 restore point. Run after an explicit yes.

```bash
wrangler d1 time-travel info <db>                       # record the bookmark: the restore point
wrangler d1 migrations apply <db> --remote
wrangler deploy --message "v<version>"
wrangler deployments list                               # the new version at 100%
```

Migrations first: new code may need the new schema, old code keeps working on it (backward compatible). If the
migrations fail, stop; nothing was deployed.

Then check the production health request, watch `wrangler tail` or Workers Logs for a few minutes, and tag (router).

## Roll back

Code:

```bash
wrangler versions list
wrangler rollback <version-id> --message "<reason>"     # with approval
```

Data (destructive, only with explicit approval, after showing what is lost since the bookmark):

```bash
wrangler d1 time-travel restore <db> --bookmark=<bookmark>
```

Time Travel restores the whole database to that point; writes after it are lost. Prefer a forward migration that
repairs the data.

## CI path

With `release-<prefix>.yml` installed: deploy staging locally, then after approval
`git tag api/v<version> && git push origin api/v<version>`, and watch the run (`gh run watch`). The workflow records
the restore point in its log, applies production migrations, then deploys.
