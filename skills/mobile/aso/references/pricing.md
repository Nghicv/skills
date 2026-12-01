# Changing prices per country (App Store Connect API)

Raise or lower one territory's prices for a one-time IAP (lifetime) and auto-renewable
subscriptions, leaving every other country and every existing subscriber where they were.
All through `scripts/asc_prices.py`; it needs `pip3 install pyjwt cryptography` and an ASC API
key with App Manager rights in `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_PATH`.

```bash
S="$(ls -d ~/.claude/skills/aso/scripts ~/.agents/skills/aso/scripts 2>/dev/null | head -1)"
python3 $S/asc_prices.py show --bundle-id com.example.app --territory MEX
python3 $S/asc_prices.py plan --bundle-id com.example.app --territory MEX --pct 25          # dry run
python3 $S/asc_prices.py plan ... --price com.example.app.lifetime=549                    # exact price
python3 $S/asc_prices.py plan ... --apply --snapshot-dir <app repo>/aso/reports            # writes
```

Territory codes are ASC's three-letter ones (`MEX`, `DEU`, `JPN`). Without `--product` the script
takes every non-consumable IAP and every subscription; `--price` alone touches only the products
it names.

## How Apple prices work — the model behind every step

- **Price points, not numbers.** Each territory has a fixed ladder of customer prices per
  product. "+25 %" means *the nearest point to current × 1.25*; the script picks it and prints the
  real percentage. Customer prices include local VAT; each point also carries Apple's `proceeds`
  (subscriptions: `proceedsYear2`, the lower 15 % commission after a year), so quote those
  instead of computing them.
- **A one-time IAP has a base territory.** Every country without a manual price is
  *automatic*: Apple equalises it from the base. Changing the base price moves all of them. To
  change one country, give it a **manual price**; never touch the base for that.
- **A one-time IAP's schedule is replaced whole.** `POST /v1/inAppPurchasePriceSchedules`
  sends base territory + every manual price; any manual price left out of the body is deleted.
  The script re-reads and re-sends all of them.
- **A subscription price is one row per territory and date.** `POST /v1/subscriptionPrices`
  with `preserveCurrentPrice: true` keeps existing subscribers on their price at renewal; new
  buyers pay the new one from `startDate`.

## Steps

1. **Read.** `show` the territory. Note for each product the live price, manual vs automatic,
   the IAP's base territory and its manual prices, and any already-scheduled future sub price.
   *Done when* every product the owner named has a live price in that territory.
2. **Plan and get approval.** `plan` (dry run) with the owner's percentage or prices. Show the
   owner a table: product, current → new customer price, real % change, proceeds before → after,
   effective date, and whether existing subscribers keep their price. Converted amounts in
   another currency are estimates unless you looked up today's rate — say which.
   *Done when* the owner approved that table, including the start date and the preserve choice.
3. **Apply.** Re-run the same `plan` command with `--apply` and `--snapshot-dir` pointing at the
   app repo's `aso/reports/` (the before-snapshot is the rollback reference).
   *Done when* every POST returned 201.
4. **Verify.** The script prints, per IAP, the territories whose price changed (must be exactly
   the target) and, per subscription, the territory's rows (old price `preserved=True`, new price
   with its `startDate`). Re-run `show` if anything failed midway.
   *Done when* only the target territory changed and each sub shows both rows.
5. **Record and report.** Add a CHANGELOG line in the app repo (date, territory, old → new,
   effective dates, preserve choice). Tell the owner what is live now, what starts later, who
   keeps the old price, and the caveats below that apply.

## Gotchas (each one cost a failed call)

| Symptom | Cause | Fix |
|---|---|---|
| sub POST 409 `Initial price cannot be created again after subscription is approved` | no `startDate` = initial price | always send a `startDate` |
| sub POST 409 `a future date is expected, and must be on or after <date>` | a subscription change can never start today | earliest is tomorrow (the script's default); tell the owner "immediately" means tomorrow for subs |
| schedule POST 409 `ENTITY_ERROR.INCLUDED.INVALID_ID` | inline ids must be literally `${local-id}`, e.g. `${new}` | the script builds them; nothing changes on a rejected call |
| every country's lifetime price moved | the base territory's price was edited | restore from the before-snapshot; change countries as manual prices |
| `plan` skips a subscription: `a price is already scheduled` | a future price row already exists for that territory; a second one would stack | delete the planned price in ASC first, or wait until it starts |
| SSL handshake timeout | flaky network to the ASC API | GETs retry; never blindly retry a POST — re-read first |

A rejected POST changes nothing; confirm with `show` before resending.

## What "existing customers unaffected" does and does not cover

- **Preserved price** applies when a subscriber renews the *same* product. A subscriber who
  switches plan (weekly → annual) after the start date pays the new price. Keeping them on the
  old price needs a promotional offer — offer it, do not promise it.
- Lifetime buyers paid once; a price change never reaches them.
- `--no-preserve` moves existing subscribers too: Apple notifies them, and a large increase
  needs their consent or the subscription stops at renewal. Use only when the owner asks.

## Rolling back (not yet exercised — read the result carefully)

- **Subscription, before its start date:** delete the future price row in App Store Connect
  (Pricing and Availability → the territory's planned price).
- **One-time IAP:** run `plan` with `--price <productId>=<old price>` for that territory, or
  re-send the schedule without its manual price so it returns to automatic (ASC UI: remove the
  manual price). Compare against the before-snapshot.
