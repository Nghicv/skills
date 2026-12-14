# Backend release (Cloudflare Workers + D1)

Deploy the API Worker with its D1 migrations applied first, through staging, with a rollback path recorded before
the deploy.

| Situation | Read |
| --- | --- |
| No runbook yet, staging missing, CI wanted | `setup.md` |
| Migrate, deploy, verify, roll back | `deploy.md` |

Order, every time: staging migrations → staging deploy → check → production restore point → production migrations →
production deploy → check → local tag.

After a successful production deploy:

```sh
<release-skill-dir>/scripts/tag_local_release.sh --env-file <platform root>/.env api <version>
```

Version: `version` in the API's `package.json`, bumped and committed before the release. Use the tag prefix from the
runbook if it is not `api`.
