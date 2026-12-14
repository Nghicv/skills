# Web release

Put a commit of the web app into production on Vercel or Cloudflare, with a rollback path the owner has seen before
the deploy. Previews per pull request come from the host's git integration, never from release CI.

| Situation | Read |
| --- | --- |
| No runbook yet, choosing host and production trigger, CI wanted | `setup.md` |
| Deploy to production, staged promote, rollback | `deploy.md` |

The runbook records the host (`vercel` or `cloudflare`) and the production trigger:

| Trigger | Production deploy happens | Local release means |
| --- | --- | --- |
| `local` (default) | when the agent deploys from the owner's machine | `deploy.md` steps, then the local tag |
| `tag` | CI on `web/v*` (`release-<prefix>.yml`) | push the tag after approval; no local deploy |
| `main` (Vercel only) | Vercel's git integration on every push to `main` | nothing to deploy: verify the production deployment of the pushed commit, then tag |

After a successful local production deploy:

```sh
<release-skill-dir>/scripts/tag_local_release.sh --env-file <platform root>/.env web <version>
```

Version: the `version` in the web app's `package.json`, bumped and committed before the release. Use the tag prefix
from the runbook if it is not `web`.
