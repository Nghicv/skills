---
name: app-revenue-report
description: Use when the user wants an indie mobile app's revenue, costs or profit summarised per month across Google Play, App Store and AdMob — yearly revenue overview, profit/loss, ad spend vs revenue (ROAS), or monthly revenue figures needed for a tax declaration. Triggers on "doanh thu app", "tổng hợp doanh thu theo tháng", "lãi lỗ", "chi phí quảng cáo", "doanh thu năm nay", "revenue report", "P&L", "profit and loss", "khai thuế doanh thu".
---

# App revenue report

Pull monthly revenue (AdMob + Google Play + App Store) and costs (Google Ads, Meta Ads, manual
costs) from the official reports, then render one self-contained HTML page: summary cards, a
stacked revenue chart, revenue / cost / profit tables per year, editable "other costs", and notes
saying which numbers are exact and which are estimates. Every source is read-only.

Scripts live in `scripts/` next to this file; they need `python3` with `PyJWT` and `cryptography`.

## 1. Config

Find the user's config (ask for its path; a common home is `~/.config/app-revenue-report/<account>.json`).
None yet → copy `assets/config.example.json`, `chmod 600`, and fill the sections the user has
credentials for, following `references/setup.md`. Credentials stay out of every repo.

**Done when** the config exists and each source the user expects has its section filled.

## 2. Collect

```bash
python3 scripts/collect.py --config <cfg> --from YYYY-MM --to YYYY-MM --out <dir>/data.json
```

Default range: January of last year through the last finished month, so the report compares two
years. It prints one status line per source (`ok`, `skipped`, `FAILED: <error>`) and keeps going
when a source fails.

**Done when** every configured source shows `ok`, or each `FAILED` line is diagnosed with the user
(see the table below) and they accept a report without it.

| Status / symptom | Cause → fix |
|---|---|
| `play` HTTP 403 | service account lacks *View financial data* in Play Console |
| `asc` HTTP 400 "version parameter" | Apple changed report versions; the error names the valid one — update `get()` in `collect.py` |
| `asc` months all 0 before a date | no sales then, or reports older than Apple's retention (404/410 count as empty) |
| `admob` FAILED / skipped | no token yet → run the login in `references/setup.md`; until then GA4 supplies an estimate |
| `warn: no FX rate for XXX` | add `XXX` (units per USD) to `fx_fallback` and rerun |

## 3. Render and hand over

```bash
python3 scripts/render.py --config <cfg> --data <dir>/data.json --out <dir>/report.html [--costs costs.md] && open <dir>/report.html
```

Manual costs (tools, hosting, freelancers: anything without an API) come one of two ways:
- **Cost file** (`--costs`, format in the `costs.py` docstring): Markdown tables of recurring and one-off
  costs in USD or VND, plus a `Đã chốt đến tháng: YYYY-MM` line. The page shows them read-only. Use this
  whenever the report repeats (a monthly job) or someone else keeps the costs; the file can live anywhere
  the owner edits easily, such as a task-tracker document fetched before each run.
- **No file**: the page seeds an editable list from `report.other_costs`, saved in that browser only.

For a chat message or task comment instead of a page, `summary.py --month YYYY-MM [--costs …]` prints
Markdown tables: that month (with the previous month beside it) and every month of the year so far. Its
last line, `COSTS: closed` / `COSTS: open (…)`, says whether the owner has entered that month's costs;
an automated job strips it and posts the rest. The closing line is optional: owners who just keep
recurring costs current (enter once, edit on change) leave it out, and no month is ever `open`.

Write output to a scratch or user-chosen folder. The report holds personal financial figures:
keep it a local file and offer, in one line, to publish it privately if they want a link.

Summarise for the user in their language: net revenue and profit per year, growth, the biggest
cost, months that lose money, and every estimate (AdMob from GA4, Play month from the sales
report, other costs not entered).

**Done when** the HTML opens without console errors and the summary lists every estimate shown
in the page's notes.

## Numbers: what each column means

- **Thực nhận / net** = AdMob earnings + Play earnings after Google fee and withheld tax + Apple
  developer proceeds. **Gộp / gross** = before store fees. Profit = net − Google Ads − Meta − other costs.
- Play: earnings reports are exact; the latest month uses the sales report × the previous month's
  net/gross ratio until earnings publish (early next month).
- App Store: monthly summary (version `1_0`) when built, else daily reports (`1_1`) summed;
  converted at the mid-month ECB rate, so Apple's actual payment differs slightly.
- AdMob: API **mediation report** by ad source, so bidding partners (Meta Audience Network, Liftoff,
  Unity…) are included; the network report alone counts only the AdMob Network and undercounts by
  10–20 % when mediation is on. Only the AdMob Network share is paid by AdMob; each partner pays the
  developer separately. The API is the default; GA4 `totalAdRevenue` ÷ `ad_revenue_factor` is only
  the fallback. GA4 sees every ad source but drifts below AdMob over time (seen: 99 % of AdMob falling
  to 93 % within a year), so set the factor from a recent month where both exist, and say the figure
  is an estimate. GA4 also covers only the apps in that property.
- Google Ads cost comes from GA4, **one query per month**: a single query with `yearMonth` plus
  `advertiserAdCost` returns wrong, evenly spread values.
- Domestic-customer columns (`home_country`) and Play's withheld-tax lines show how much revenue a
  platform already taxed; foreign-customer revenue usually is not withheld and must be declared by the developer.

Not yet exercised against a live account: the `meta` monthly query's pagination beyond one page.
