# Backend release setup

```bash
S="$(ls -d ~/.claude/skills/release ~/.agents/skills/release 2>/dev/null | head -1)"
```

## 1. Find the platform root and tag prefix

- Monorepo (root `AGENTS.md` contains `init-project:root`, or `api/wrangler.*` exists): root `api`.
- Otherwise the folder holding `wrangler.toml` / `wrangler.jsonc` (usually `.`).
- Tag prefix `api` unless the repo already tags backend releases another way.

## 2. Environments in the wrangler config

Production is the top-level config (`wrangler deploy` with no `--env`). Staging is `env.staging` with its own Worker
name, routes, D1 database and secrets:

```jsonc
{
  "name": "<worker>",
  "d1_databases": [{ "binding": "DB", "database_name": "<db>", "database_id": "<id>", "migrations_dir": "migrations" }],
  "env": {
    "staging": {
      "name": "<worker>-staging",
      "d1_databases": [{ "binding": "DB", "database_name": "<db>-staging", "database_id": "<id>", "migrations_dir": "migrations" }]
    }
  }
}
```

Bindings are not inherited by `env.*` blocks; repeat every binding there. Creating the staging database
(`wrangler d1 create <db>-staging`) and setting staging secrets (`wrangler secret put <NAME> --env staging`) are
Cloudflare writes: plan, approval, then run. Migrations come from drizzle-kit (`drizzle-kit generate`) into
`migrations_dir` and are applied only by wrangler.

## 3. Secrets

- Worker secrets live in Cloudflare (`wrangler secret put`), local dev values in `.dev.vars` (gitignored).
- Local release auth: `wrangler login` once on the owner's machine, or `CLOUDFLARE_API_TOKEN` in
  `<platform root>/.env`. Copy `$S/platforms/be/templates/.env.example` to the platform root.
- `.gitignore` covers `.env`, `.env.*`, `.dev.vars`.

## 4. Runbook

Write `<platform root>/docs/release-runbook.md` from `$S/templates/release-runbook.md`: platform root, tag prefix,
Worker names (production and staging), D1 database names, production and staging URLs, a health-check request, CI
workflow (or "none"), quirks.

## 5. CI release (optional, ask the owner; default no)

1. `cp $S/platforms/be/templates/release-api.yml .github/workflows/release-<prefix>.yml`, replace `__TAG_PREFIX__`,
   `__PLATFORM_ROOT__`, `__D1_DATABASE__` (the production `database_name`).
2. GitHub secrets: `CLOUDFLARE_API_TOKEN` (Workers Scripts edit + D1 edit), `CLOUDFLARE_ACCOUNT_ID`.
3. The job uses the GitHub environment `production`; suggest adding the owner as a required reviewer there, so a
   pushed tag waits for a click before migrating.
4. Staging stays local: deploy and check staging before pushing the tag.

## 6. Verify

`wrangler whoami`, `wrangler deploy --dry-run` and `wrangler d1 migrations list <db> --remote` work from the platform
root; the CI workflow parses (`ruby -ryaml -e 'YAML.load_file(ARGV[0])' <file>`).
