# Release runbook: __APP_NAME__ (__TYPE__)

Read by the `release` skill before every release of this platform. Values here override the skill's defaults.

## Where

| Key | Value |
| --- | --- |
| Platform root | `__PLATFORM_ROOT__` |
| Tag prefix | `__TAG_PREFIX__` |
| CI release tag | `__TAG_PREFIX__/v<version>` |
| Local release tag | `__TAG_PREFIX__/local/v<version>` |
| Default release mode | local |
| CI workflow | `__CI_WORKFLOW__` |
| Env file (local) | `__ENV_FILE__` |

## Ids

| What | Value |
| --- | --- |

## Secrets (names only)

| Name | Local `.env` | GitHub secret | What it is |
| --- | --- | --- | --- |

## Quirks
