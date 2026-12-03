# Setup: config and credentials

One local config per developer account, outside any repo, `chmod 600`. Start from
`assets/config.example.json`. Every section is optional: a missing section is reported as
"skipped (not configured)" and its columns stay 0.

## Sources

| Section | Credential | Access it needs | Gives |
|---|---|---|---|
| `play` | Google service account JSON | Play Console → Users and permissions → invite the SA email with **View financial data** | earnings (exact, net of Google fee and withheld tax) per month; sales report estimate for a month whose earnings are not out yet |
| `asc` | App Store Connect API key (`.p8`, key id, issuer id) + vendor number | key role **Sales** (or Finance/Admin) | monthly sales summary: customer price (gross) and developer proceeds (net) |
| `admob` | OAuth refresh token from `scripts/admob_login.py` | the Google account that owns the AdMob account | estimated earnings per month, USD |
| `ga4` | Google service account JSON | GA4 property → Viewer for the SA email; Google Ads linked to the property | Google Ads cost per month; AdMob estimate when `admob` is absent or fails |
| `meta` | JSON file `{"token": ..., "ad_account_id": "act_..."}` | system-user token with `ads_read` | Meta Ads spend per month |

- `play.bucket`: Play Console → Download reports → Financial → "Copy Cloud Storage URI" (`pubsite_prod_rev_…`).
  `packages` empty = every app in the account.
- `asc.skus` empty = every app under the vendor number; else the app SKUs to keep.
- `admob.app_ids` empty = every app; else AdMob app ids (`ca-app-pub-…~…`).
- `fx_fallback`: units per 1 USD for currencies the ECB feed lacks (VND, NGN, PKR, EGP, …). A warning naming the
  currency means it needs a row here.
- `report.local`: optional second currency shown beside USD (`per_usd` rate, `unit` divisor, `suffix`).
  `home_country` (ISO code) adds the "domestic customers" column and the tax note.
  `other_costs` seeds the editable cost rows (the page keeps edits in the browser's localStorage).

## AdMob API login (once)

The AdMob API accepts only OAuth user credentials, never a service account.

1. In a Google Cloud project you own: enable **AdMob API**
   (`https://console.cloud.google.com/apis/library/admob.googleapis.com?project=<PROJECT>`), and have an OAuth
   client of type **Desktop app** (download its JSON). The consent screen may stay in Testing with your
   account as a test user.
2. `python3 scripts/admob_login.py --client <client.json> --token ~/.config/app-revenue-report/admob-token.json`
   opens the browser; sign in with the account that owns AdMob and approve read-only access.
3. Put the token path in `admob.token`. `collect.py` refreshes the access token itself.

Errors: `403 ... AdMob API has not been used in project` → step 1 not done on the client's project.
`access_denied` / app not verified → add your account as a test user on the consent screen.
