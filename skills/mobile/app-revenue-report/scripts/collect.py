#!/usr/bin/env python3
"""Collect monthly app revenue and costs into one JSON file (read-only on every source).

  python3 collect.py --config cfg.json --from 2025-01 --to 2026-11 --out data.json [--only play,asc,admob,ga4,meta]

Sources run only when their config section exists. Every amount is USD.
Per month: admob, play_net/play_gross/play_vn, asc_net/asc_gross/asc_vn, gads, meta,
plus *_src flags saying whether the number is exact or an estimate.
"""
import argparse
import collections
import csv
import datetime
import gzip
import io
import json
import os
import sys
import time
import urllib.parse
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import expand, google_sa_token, http, load_config, month_bounds, months, usd_rates, warn  # noqa: E402


# ---------------- Google Play (Cloud Storage reports bucket) ----------------
def play(cfg, mos, fx):
    p = cfg["play"]
    tok = google_sa_token(p["service_account"], "https://www.googleapis.com/auth/devstorage.read_only")
    hdr = {"Authorization": "Bearer " + tok}
    base = f"https://storage.googleapis.com/storage/v1/b/{p['bucket']}/o"
    names, page = [], ""
    while True:
        r = json.loads(http(f"{base}?maxResults=1000&fields=items(name),nextPageToken" + (f"&pageToken={page}" if page else ""), hdr))
        names += [i["name"] for i in r.get("items", [])]
        page = r.get("nextPageToken")
        if not page:
            break
    pk = set(p.get("packages") or [])

    def rows(name):
        blob = http(f"{base}/{urllib.parse.quote(name, safe='')}?alt=media", hdr)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            return list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig")))

    out, ratio = {}, None
    for mo in mos:
        ym = mo.replace("-", "")
        earn = [n for n in names if n.startswith(f"earnings/earnings_{ym}")]
        if earn:  # exact: what Google pays out, merchant currency
            d = collections.Counter()
            for name in earn:
                for r in rows(name):
                    pkg = r.get("Package ID") or r.get("Product id") or ""  # column renamed mid-2025
                    if pk and pkg not in pk:
                        continue
                    a = float(r["Amount (Merchant Currency)"].replace(",", "")) / fx(mo).get(r["Merchant Currency"], float("nan"))
                    t = r["Transaction Type"]
                    if t in ("Charge", "Charge refund", "Chargeback"):
                        d["gross"] += a
                        if r["Buyer Country"] == "VN":
                            d["vn"] += a
                    elif t == "Tax":
                        d["tax_withheld"] += a
                        if "viet" in (r.get("Tax Type") or "").lower():
                            d["vn_tax"] += a
                    d["net"] += a
            out[mo] = {"play_gross": d["gross"], "play_net": d["net"], "play_vn": d["vn"],
                       "play_tax_withheld": d["tax_withheld"], "play_vn_tax": d["vn_tax"], "play_src": "earnings"}
            if d["gross"]:
                ratio = d["net"] / d["gross"]
            continue
        sale = f"sales/salesreport_{ym}.zip"
        if sale in names:  # estimate: earnings for a month are published early the next month
            g = vn = 0.0
            for r in rows(sale):
                if (pk and r.get("Package ID") not in pk) or r.get("Financial Status") != "Charged":
                    continue
                a = float(r["Item Price"].replace(",", "")) / fx(mo).get(r["Currency of Sale"], float("nan"))
                if a == a:
                    g += a
                    vn += a if r.get("Country of Buyer") == "VN" else 0
            out[mo] = {"play_gross": g, "play_net": g * (ratio or 0.85), "play_vn": vn,
                       "play_tax_withheld": 0.0, "play_vn_tax": 0.0, "play_src": "sales_estimate"}
    return out


# ---------------- App Store Connect (Sales and Trends API) ----------------
def asc(cfg, mos, fx):
    import jwt
    a = cfg["asc"]
    key = open(expand(a["key_path"])).read()

    def get(freq, date):
        now = int(time.time())
        tok = jwt.encode({"iss": a["issuer_id"], "iat": now, "exp": now + 900, "aud": "appstoreconnect-v1"},
                         key, algorithm="ES256", headers={"kid": a["key_id"], "typ": "JWT"})
        q = urllib.parse.urlencode({"filter[frequency]": freq, "filter[reportDate]": date, "filter[reportSubType]": "SUMMARY",
                                    "filter[reportType]": "SALES", "filter[vendorNumber]": a["vendor_number"],
                                    # MONTHLY only accepts version 1_0; DAILY accepts 1_1
                                    "filter[version]": "1_0" if freq == "MONTHLY" else "1_1"})
        b = http("https://api.appstoreconnect.apple.com/v1/salesReports?" + q,
                 {"Authorization": "Bearer " + tok, "Accept": "application/a-gzip"}, ok404=True)
        return gzip.decompress(b).decode() if b else None

    skus = set(a.get("skus") or [])
    out = {}
    for mo in mos:
        R = fx(mo)
        d = collections.Counter()

        def add(text):
            for r in csv.DictReader(io.StringIO(text), delimiter="\t"):
                if skus and not ({r.get("SKU"), r.get("Parent Identifier")} & skus):
                    continue
                u = int(r["Units"] or 0)
                price, proc = float(r["Customer Price"] or 0), float(r["Developer Proceeds"] or 0)
                if not price and not proc:
                    continue
                g = u * price / R.get(r["Customer Currency"], float("nan"))
                n = u * proc / R.get(r["Currency of Proceeds"], float("nan"))
                if g != g or n != n:
                    warn(f"asc {mo}: no FX rate for {r['Customer Currency']}/{r['Currency of Proceeds']} — add it to fx_fallback")
                    continue
                d["gross"] += g
                d["net"] += n
                if r.get("Country Code") == "VN":
                    d["vn"] += g

        t = get("MONTHLY", mo)
        src = "monthly"
        if t:
            add(t)
        else:  # current month or monthly not built yet: sum daily reports (kept ~1 year)
            src = "daily"
            day, last = month_bounds(mo)
            while day <= min(last, datetime.date.today()):
                t = get("DAILY", day.isoformat())
                if t:
                    add(t)
                day += datetime.timedelta(days=1)
        out[mo] = {"asc_gross": d["gross"], "asc_net": d["net"], "asc_vn": d["vn"], "asc_src": src}
    return out


# ---------------- AdMob API (OAuth user token from admob_login.py) ----------------
def admob(cfg, mos, fx):
    c = cfg["admob"]
    if not os.path.exists(expand(c["token"])):
        raise RuntimeError(f"no token at {c['token']} — run scripts/admob_login.py (GA4 estimate used instead)")
    tokf = json.load(open(expand(c["token"])))
    body = urllib.parse.urlencode({"client_id": tokf["client_id"], "client_secret": tokf["client_secret"],
                                   "refresh_token": tokf["refresh_token"], "grant_type": "refresh_token"}).encode()
    tok = json.loads(http("https://oauth2.googleapis.com/token", data=body))["access_token"]
    hdr = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}
    pub = c.get("publisher_id") or json.loads(http("https://admob.googleapis.com/v1/accounts", hdr))["account"][0]["publisherId"]
    s, _ = month_bounds(mos[0])
    _, e = month_bounds(mos[-1])
    e = min(e, datetime.date.today())
    spec = {"reportSpec": {"dateRange": {"startDate": {"year": s.year, "month": s.month, "day": 1},
                                         "endDate": {"year": e.year, "month": e.month, "day": e.day}},
                           "dimensions": ["MONTH", "AD_SOURCE"], "metrics": ["ESTIMATED_EARNINGS"],
                           "localizationSettings": {"currencyCode": "USD"}}}
    if c.get("app_ids"):
        spec["reportSpec"]["dimensionFilters"] = [{"dimension": "APP", "matchesAny": {"values": c["app_ids"]}}]
    # mediationReport, not networkReport: networkReport counts only the AdMob Network and misses bidding
    # partners (Meta Audience Network, Liftoff, Unity…), which pay the developer separately.
    res = json.loads(http(f"https://admob.googleapis.com/v1/accounts/{pub}/mediationReport:generate", hdr, json.dumps(spec).encode()))
    out = collections.defaultdict(lambda: {"admob": 0.0, "admob_network": 0.0, "ad_sources": {}, "admob_src": "api"})
    for item in res:
        row = item.get("row")
        if not row:
            continue
        m = row["dimensionValues"]["MONTH"]["value"]  # YYYYMM
        src = row["dimensionValues"]["AD_SOURCE"].get("displayLabel") or "Other"
        v = int(row["metricValues"]["ESTIMATED_EARNINGS"].get("microsValue", 0)) / 1e6
        d = out[f"{m[:4]}-{m[4:]}"]
        d["admob"] += v
        d["ad_sources"][src] = round(d["ad_sources"].get(src, 0) + v, 2)
        if src == "AdMob Network":
            d["admob_network"] += v
    return dict(out)


# ---------------- GA4 (ad revenue fallback + Google Ads cost) ----------------
def ga4(cfg, mos, fx, want_ad_revenue):
    g = cfg["ga4"]
    tok = google_sa_token(g["service_account"], "https://www.googleapis.com/auth/analytics.readonly")
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{g['property_id']}:runReport"
    hdr = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}
    factor = float(g.get("ad_revenue_factor", 0.96))
    out = {}
    for mo in mos:
        s, e = month_bounds(mo)
        rng = [{"startDate": s.isoformat(), "endDate": e.isoformat()}]
        # One query per month: combining yearMonth with advertiserAdCost returns wrong, evenly spread numbers.
        cost = json.loads(http(url, hdr, json.dumps({"dateRanges": rng, "dimensions": [{"name": "sessionGoogleAdsCampaignName"}],
                                                       "metrics": [{"name": "advertiserAdCost"}], "limit": 1000}).encode()))
        d = {"gads": sum(float(r["metricValues"][0]["value"]) for r in cost.get("rows", []))}
        if want_ad_revenue:
            rev = json.loads(http(url, hdr, json.dumps({"dateRanges": rng, "metrics": [{"name": "totalAdRevenue"}]}).encode()))
            v = sum(float(r["metricValues"][0]["value"]) for r in rev.get("rows", []))
            d.update({"admob": v / factor, "admob_src": "ga4_estimate"})
        out[mo] = d
    return out


# ---------------- Meta Ads (Marketing API, monthly spend) ----------------
def meta(cfg, mos, fx):
    m = cfg["meta"]
    tk = json.load(open(expand(m["token_file"])))
    acc = m.get("ad_account_id") or tk["ad_account_id"]
    g = "https://graph.facebook.com/v21.0"
    info = json.loads(http(f"{g}/{acc}?fields=currency&access_token={tk['token']}"))
    s, _ = month_bounds(mos[0])
    _, e = month_bounds(mos[-1])
    q = urllib.parse.urlencode({"time_range": json.dumps({"since": s.isoformat(), "until": min(e, datetime.date.today()).isoformat()}),
                                "time_increment": "monthly", "fields": "spend", "level": "account", "limit": 100,
                                "access_token": tk["token"]})
    url, out = f"{g}/{acc}/insights?{q}", {}
    while url:
        r = json.loads(http(url))
        for row in r.get("data", []):
            mo = row["date_start"][:7]
            rate = fx(mo).get(info["currency"])
            if not rate:
                warn(f"meta: no FX rate for {info['currency']} — add it to fx_fallback")
                continue
            out[mo] = {"meta": float(row.get("spend", 0)) / rate}
        url = r.get("paging", {}).get("next")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--from", dest="start", required=True, help="YYYY-MM")
    ap.add_argument("--to", dest="end", required=True, help="YYYY-MM")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", help="comma list of sources")
    a = ap.parse_args()
    cfg = load_config(a.config)
    mos = months(a.start, a.end)
    fx = lambda mo: usd_rates(mo, cfg.get("fx_fallback"))  # noqa: E731
    only = set(a.only.split(",")) if a.only else None
    data = {mo: {"month": mo} for mo in mos}
    status = {}

    def run(name, fn, *extra):
        if name not in cfg or (only and name not in only):
            status[name] = "skipped (not configured)" if name not in cfg else "skipped (--only)"
            return
        try:
            res = fn(cfg, mos, fx, *extra)
            for mo, d in res.items():
                if mo in data:
                    data[mo].update(d)
            status[name] = f"ok ({len(res)} months)"
        except Exception as e:  # keep the other sources; report the failure
            status[name] = f"FAILED: {e}"
        print(f"{name}: {status[name]}", file=sys.stderr)

    run("play", play)
    run("asc", asc)
    run("admob", admob)
    run("ga4", ga4, not status.get("admob", "").startswith("ok"))
    run("meta", meta)
    for d in data.values():
        for k in ("admob", "admob_network", "play_gross", "play_net", "play_vn", "asc_gross", "asc_net", "asc_vn", "gads", "meta",
                  "play_tax_withheld", "play_vn_tax"):
            d[k] = round(d.get(k, 0.0), 2)
    json.dump({"generated": datetime.datetime.now().isoformat(timespec="minutes"), "range": [a.start, a.end],
               "status": status, "months": list(data.values())}, open(a.out, "w"), indent=1)
    print(f"wrote {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
