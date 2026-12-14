# Credentials already on this machine

Run this during setup, before asking the owner to create an API key, keystore, service account or login: they often
have one from another project. Nothing is reused without an explicit yes from the owner.

## 1. Scan

```sh
python3 <release-skill-dir>/scripts/find_credentials.py scan --kind android   # or ios, cloud, all
python3 <release-skill-dir>/scripts/find_credentials.py scan --root ~/Workspace --json
```

It searches the home folder (default) up to depth 8. It skips `Library`, build and dependency folders, and hidden
folders other than `.appstoreconnect`, `.private_keys`, `.keystores`, `.fastlane`, `.secrets`, `.keys` and
`.android`. It takes a few seconds. A file that a config points to is reported even when it lies outside the
search.

| Item | Shows |
| --- | --- |
| `keystore` | `.jks` / `.keystore` (not `debug.keystore`; names containing `debug` are marked), which configs use it |
| `service-account` | JSON with `"type": "service_account"`: `client_email`, `project_id`, which `.env` / `Appfile` uses it |
| `asc-key` | `AuthKey_<KEY_ID>.p8`: key id, issuer ids found next to it in `.env` files |
| `signing-config` | Gradle `*.properties` with `storeFile` / `keyAlias` / `KEYSTORE_*` keys |
| `env-file` | `.env`, `.env.*`, `credentials.env` with release variables (`*.example` skipped) |
| `matchfile` | fastlane match `git_url` (credentials in the URL redacted) and storage mode |
| `process-env` | release variables in the current environment |
| `cli-login` | whether `gh`, `wrangler`, `vercel` have a login on this machine (config file present) |

Values of variables whose name contains `PASSWORD`, `TOKEN`, `SECRET`, `PRIVATE`, `BASE64`, `P8` or `CONTENT` print
as `<set>`. Paths, aliases, key ids, issuer ids and service-account emails are printed: they identify a credential
but do not grant access.

## 2. Ask

Show the owner the candidates for this platform in a short table (path, id or email, the project that uses it now)
and ask which to use. Recommend by the rules below; when two candidates fit, say why you prefer one.

| Credential | Reuse for another app? |
| --- | --- |
| App Store Connect API key (`.p8`, key id, issuer id) | Yes, within the same team: the key is team-wide. Issuer id differs per team, so a key used by an app of another team is not a candidate. |
| match repo and `MATCH_PASSWORD` | Yes, within the same team (one match repo per team holds every app's profiles). |
| Play service account JSON | Yes, within the same Play developer account. The owner grants it access to the new app in Play Console → Users and permissions. A service account from an unrelated Google Cloud project (Firebase Admin, etc.) is not a Play account unless its email is invited in Play Console. |
| Upload keystore | New app: no; create one (`platforms/android/setup.md`). A shared upload key means one leak exposes every app. Existing app: only the keystore whose certificate matches Play Console → App integrity → Upload key certificate. |
| Keystore marked `debug` | Never for release. |
| `gh`, `wrangler`, `vercel` logins | Machine-wide; nothing to copy. CI tokens are separate GitHub secrets. |

Check that a keystore is the one Play expects without printing its password:

```sh
( set -a; . <env file that holds it>; keytool -list -v -keystore "$ANDROID_KEYSTORE_PATH" \
    -alias "$ANDROID_KEY_ALIAS" -storepass:env ANDROID_KEYSTORE_PASSWORD | grep -E 'SHA(1|256):' )
```

Compare the fingerprints with the upload key certificate in Play Console.

## 3. Use

- **Paths and ids** (keystore, `.p8`, JSON key, key id, issuer id, alias): write them into the new env file yourself.
- **Secret values** (passwords, `MATCH_PASSWORD`, tokens): copy them file to file so they never pass through the chat:

  ```sh
  python3 <release-skill-dir>/scripts/find_credentials.py copy --from <old>/fastlane/.env --to <new>/fastlane/.env \
      MATCH_PASSWORD ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD
  python3 <release-skill-dir>/scripts/find_credentials.py copy --from <old>/android/keystore.properties \
      --to <new>/android/fastlane/.env storePassword=ANDROID_KEYSTORE_PASSWORD keyPassword=ANDROID_KEY_PASSWORD
  ```

  `SRC=DEST` renames. It refuses a destination that git would track, a missing or empty source value, and a
  destination value that is already set (`--force` replaces it). It fills empty placeholders in place, appends the
  rest, and sets the file mode to 600.
- Never `cat`, `grep` or `echo` a secret file or variable to look at it. Never copy a `.p8`, keystore or JSON key
  into the repo; point at it where it is.
- Record in the runbook which credential the app uses (path, key id, service-account email), never the values.
