#!/usr/bin/env python3
"""Read and change one territory's IAP / subscription prices through the App Store Connect API.

    asc_prices.py show     --bundle-id <bundle> --territory MEX
    asc_prices.py plan     --bundle-id <bundle> --territory MEX --pct 25 [--product <productId>]...
                           [--price <productId>=<customerPrice>]... [--sub-start YYYY-MM-DD]
                           [--no-preserve] [--snapshot-dir DIR] [--apply]
    asc_prices.py snapshot --bundle-id <bundle> --product <productId> --out before.json

`plan` is a dry run unless --apply is given. Auth: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH (.p8).
"""
import argparse, datetime, json, os, sys, time, urllib.error, urllib.request

try:
    import jwt  # PyJWT, needs `cryptography` for ES256
except ImportError:
    sys.exit("Needs PyJWT + cryptography: pip3 install pyjwt cryptography")

BASE = "https://api.appstoreconnect.apple.com"
SUB_TYPE = "AUTO_RENEWABLE"


def token():
    missing = [v for v in ("ASC_KEY_ID", "ASC_ISSUER_ID", "ASC_KEY_PATH") if not os.environ.get(v)]
    if missing:
        sys.exit(f"Set {', '.join(missing)} (App Store Connect API key: id, issuer, .p8 path)")
    with open(os.path.expanduser(os.environ["ASC_KEY_PATH"])) as f:
        key = f.read()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1200,
                       "aud": "appstoreconnect-v1"}, key, algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"]})


HEADERS = {}


def call(method, path, body=None):
    if not HEADERS:
        HEADERS.update({"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    url = path if path.startswith("http") else BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=HEADERS)
    # Retry network failures on GET only: a POST that timed out may still have been applied.
    for attempt in range(3 if method == "GET" else 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if method != "GET" or attempt == 2:
                sys.exit(f"{method} {url}: {e}. "
                         + ("Re-read the prices before retrying." if method != "GET" else ""))
            time.sleep(3 * (attempt + 1))


def get_all(path):
    """GET with pagination; returns (data, included)."""
    data, inc = [], []
    while path:
        status, r = call("GET", path)
        if status >= 400:
            sys.exit(f"GET {path} -> {status}\n{json.dumps(r, indent=1)[:1500]}")
        page = r.get("data", [])
        data += page if isinstance(page, list) else [page]
        inc += r.get("included", [])
        path = r.get("links", {}).get("next")
    return data, inc


def rel_id(obj, name):
    return obj["relationships"][name]["data"]["id"]


def today():
    return datetime.date.today().isoformat()


def effective(prices):
    """The price live today: latest startDate <= today (None = since forever), not ended."""
    t = today()
    live = [p for p in prices if (p["start"] or "") <= t and (p.get("end") or "9999") > t]
    return max(live, key=lambda p: p["start"] or "", default=None)


# --- products -----------------------------------------------------------------------------

def products(bundle_id, wanted):
    apps, _ = get_all(f"/v1/apps?filter[bundleId]={bundle_id}")
    if not apps:
        sys.exit(f"No app with bundle id {bundle_id}")
    app = apps[0]["id"]
    out = []
    iaps, _ = get_all(f"/v1/apps/{app}/inAppPurchasesV2?limit=200")
    for i in iaps:
        a = i["attributes"]
        named = a["productId"] in wanted
        if named or (not wanted and a["inAppPurchaseType"] == "NON_CONSUMABLE"):
            out.append({"id": i["id"], "productId": a["productId"], "type": a["inAppPurchaseType"],
                        "state": a.get("state")})
    groups, _ = get_all(f"/v1/apps/{app}/subscriptionGroups?limit=200")
    for g in groups:
        subs, _ = get_all(f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=200")
        for s in subs:
            a = s["attributes"]
            if not wanted or a["productId"] in wanted:
                out.append({"id": s["id"], "productId": a["productId"], "type": SUB_TYPE,
                            "period": a.get("subscriptionPeriod"), "state": a.get("state")})
    unknown = set(wanted) - {p["productId"] for p in out}
    if unknown:
        sys.exit(f"Unknown product ids: {', '.join(sorted(unknown))}")
    return out


def iap_prices(iap_id, territory=None):
    """Every price row of a one-time IAP's schedule, optionally for one territory."""
    flt = f"&filter[territory]={territory}" if territory else ""
    rows = []
    for kind in ("manualPrices", "automaticPrices"):
        data, inc = get_all(f"/v1/inAppPurchasePriceSchedules/{iap_id}/{kind}"
                            f"?include=inAppPurchasePricePoint,territory&limit=200{flt}")
        pts = {x["id"]: x["attributes"] for x in inc if x["type"] == "inAppPurchasePricePoints"}
        for p in data:
            pp = rel_id(p, "inAppPurchasePricePoint")
            rows.append({"territory": rel_id(p, "territory"), "manual": kind == "manualPrices",
                         "start": p["attributes"].get("startDate"), "end": p["attributes"].get("endDate"),
                         "point": pp, **pts.get(pp, {})})
    return rows


def sub_prices(sub_id, territory):
    data, inc = get_all(f"/v1/subscriptions/{sub_id}/prices?filter[territory]={territory}"
                        "&include=subscriptionPricePoint&limit=200")
    pts = {x["id"]: x["attributes"] for x in inc}
    return [{"start": p["attributes"].get("startDate"), "preserved": p["attributes"].get("preserved"),
             **pts.get(rel_id(p, "subscriptionPricePoint"), {})} for p in data]


def price_points(product, territory):
    path = (f"/v1/subscriptions/{product['id']}/pricePoints" if product["type"] == SUB_TYPE
            else f"/v2/inAppPurchases/{product['id']}/pricePoints")
    data, _ = get_all(f"{path}?filter[territory]={territory}&limit=200")
    return sorted(({"id": p["id"], **p["attributes"]} for p in data), key=lambda p: float(p["customerPrice"]))


def nearest(points, target):
    """Closest price point; a tie goes to the higher one."""
    return min(points, key=lambda p: (abs(float(p["customerPrice"]) - target), -float(p["customerPrice"])))


def snapshot(iap_id):
    return {r["territory"]: [r["customerPrice"], "manual" if r["manual"] else "auto"]
            for r in iap_prices(iap_id) if effective([r])}


# --- commands -----------------------------------------------------------------------------

def cmd_show(a):
    for p in products(a.bundle_id, a.product):
        print(f"{p['productId']}  {p['type']} {p.get('period') or ''} {p['state']}")
        if p["type"] == SUB_TYPE:
            for r in sub_prices(p["id"], a.territory):
                print(f"   start={r['start']} preserved={r['preserved']} price={r['customerPrice']} "
                      f"proceeds={r.get('proceeds')} year2={r.get('proceedsYear2')}")
        else:
            _, base = call("GET", f"/v1/inAppPurchasePriceSchedules/{p['id']}/baseTerritory")
            manual = [r for r in iap_prices(p["id"]) if r["manual"]]
            print(f"   base territory: {base.get('data', {}).get('id')}; manual: "
                  + ", ".join(f"{r['territory']} {r['customerPrice']}" for r in manual))
            for r in iap_prices(p["id"], a.territory):
                print(f"   {a.territory} {'manual' if r['manual'] else 'auto'} start={r['start']} "
                      f"end={r['end']} price={r['customerPrice']} proceeds={r.get('proceeds')}")


def build_plan(a):
    overrides = dict(x.split("=", 1) for x in a.price)
    plan = []
    for p in products(a.bundle_id, a.product + list(overrides)):
        rows = sub_prices(p["id"], a.territory) if p["type"] == SUB_TYPE else iap_prices(p["id"], a.territory)
        cur = effective(rows)
        if not cur:
            print(f"skip {p['productId']}: no live price in {a.territory}")
            continue
        scheduled = [r for r in rows if (r["start"] or "") > today()]
        if scheduled:
            when = ", ".join("%s from %s" % (r["customerPrice"], r["start"]) for r in scheduled)
            print(f"skip {p['productId']}: a price is already scheduled in {a.territory} ({when}); "
                  "remove it in ASC first or wait until it starts")
            continue
        old = float(cur["customerPrice"])
        target = float(overrides[p["productId"]]) if p["productId"] in overrides else old * (1 + a.pct / 100)
        pt = nearest(price_points(p, a.territory), target)
        new = float(pt["customerPrice"])
        if new == old:
            print(f"skip {p['productId']}: nearest point equals the current price {old}")
            continue
        plan.append({**p, "old": cur, "target": target, "point": pt})
        print(f"{p['productId']:<45} {old:>9g} -> target {target:>9.2f} -> point {new:>9g} "
              f"({(new / old - 1) * 100:+.1f}%)  proceeds {cur.get('proceeds')} -> {pt.get('proceeds')}")
    return plan


def apply_sub(item, a, start):
    body = {"data": {"type": "subscriptionPrices",
                     "attributes": {"preserveCurrentPrice": a.preserve, "startDate": start},
                     "relationships": {
                         "subscription": {"data": {"type": "subscriptions", "id": item["id"]}},
                         "subscriptionPricePoint": {"data": {"type": "subscriptionPricePoints",
                                                             "id": item["point"]["id"]}},
                         "territory": {"data": {"type": "territories", "id": a.territory}}}}}
    status, r = call("POST", "/v1/subscriptionPrices", body)
    print(f"  {item['productId']}: POST subscriptionPrices start={start} -> {status}")
    if status >= 400:
        print("  " + json.dumps(r.get("errors", r))[:600])
    for row in sub_prices(item["id"], a.territory):
        print(f"    now: start={row['start']} preserved={row['preserved']} price={row['customerPrice']}")


def schedule_body(item, territory):
    """Whole replacement schedule: same base, every existing manual price, the new territory now."""
    _, base = call("GET", f"/v1/inAppPurchasePriceSchedules/{item['id']}/baseTerritory")
    base = base["data"]["id"]
    if base == territory:
        sys.exit(f"{territory} is the base territory; changing it re-equalises every automatic country.")
    keep = [r for r in iap_prices(item["id"]) if r["manual"] and r["territory"] != territory]
    rows = [(f"${{p{i}}}", r["point"], r["start"], r["end"]) for i, r in enumerate(keep)]
    rows.append(("${new}", item["point"]["id"], None, None))
    inc = [{"type": "inAppPurchasePrices", "id": lid,
            "attributes": {"startDate": s, "endDate": e},
            "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": item["id"]}},
                              "inAppPurchasePricePoint": {"data": {"type": "inAppPurchasePricePoints",
                                                                   "id": pp}}}}
           for lid, pp, s, e in rows]
    body = {"data": {"type": "inAppPurchasePriceSchedules", "relationships": {
        "inAppPurchase": {"data": {"type": "inAppPurchases", "id": item["id"]}},
        "baseTerritory": {"data": {"type": "territories", "id": base}},
        "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": r[0]} for r in rows]}}},
        "included": inc}
    return base, keep, body


def apply_iap(item, a):
    base, keep, body = schedule_body(item, a.territory)
    print(f"  {item['productId']}: base {base}, re-sending {len(keep)} manual prices + {a.territory} now")
    if not a.apply:
        return
    before = snapshot(item["id"])
    os.makedirs(a.snapshot_dir, exist_ok=True)
    path = os.path.join(a.snapshot_dir, f"{item['productId']}-before.json")
    with open(path, "w") as f:
        json.dump(before, f, indent=0, sort_keys=True)
    status, r = call("POST", "/v1/inAppPurchasePriceSchedules", body)
    print(f"  POST inAppPurchasePriceSchedules -> {status}  (before: {path})")
    if status >= 400:
        print("  " + json.dumps(r.get("errors", r))[:600])
    after = snapshot(item["id"])
    diff = {t: (before.get(t), after.get(t)) for t in set(before) | set(after) if before.get(t) != after.get(t)}
    print(f"  territories changed: {diff or 'none'}")
    if set(diff) - {a.territory}:
        print("  WARNING: territories other than the target changed — restore from the before file.")


def cmd_plan(a):
    plan = build_plan(a)
    start = a.sub_start or (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    print(f"\nSubscriptions start {start}, existing subscribers "
          f"{'keep their price' if a.preserve else 'move to the new price (Apple notifies them)'}; "
          "one-time purchases change immediately.")
    if not a.apply:
        print("Dry run — nothing sent. Re-run with --apply after the owner approves.")
    for item in plan:
        if item["type"] == SUB_TYPE:
            if a.apply:
                apply_sub(item, a, start)
        else:
            apply_iap(item, a)


def cmd_snapshot(a):
    (p,) = products(a.bundle_id, [a.product])
    snap = snapshot(p["id"])
    with open(a.out, "w") as f:
        json.dump(snap, f, indent=0, sort_keys=True)
    print(f"{len(snap)} territories -> {a.out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("show", "plan", "snapshot"):
        s = sub.add_parser(name)
        s.add_argument("--bundle-id", required=True)
        if name != "snapshot":
            s.add_argument("--territory", required=True, help="ASC territory code, e.g. MEX, DEU")
            s.add_argument("--product", action="append", default=[], help="productId; repeat (default: "
                           "all non-consumables + all subscriptions)")
    p = sub.choices["plan"]
    p.add_argument("--pct", type=float, default=0, help="change in percent, e.g. 25 or -10")
    p.add_argument("--price", action="append", default=[], help="<productId>=<customer price>, overrides --pct")
    p.add_argument("--sub-start", help="subscription start date (default and earliest: tomorrow)")
    p.add_argument("--no-preserve", dest="preserve", action="store_false",
                   help="move existing subscribers to the new price too")
    p.add_argument("--snapshot-dir", default=".", help="where the before-snapshot of one-time IAPs goes")
    p.add_argument("--apply", action="store_true", help="send the changes (default is a dry run)")
    s = sub.choices["snapshot"]
    s.add_argument("--product", required=True)
    s.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "plan" and not a.pct and not a.price:
        ap.error("plan needs --pct or --price")
    {"show": cmd_show, "plan": cmd_plan, "snapshot": cmd_snapshot}[a.cmd](a)


if __name__ == "__main__":
    main()
