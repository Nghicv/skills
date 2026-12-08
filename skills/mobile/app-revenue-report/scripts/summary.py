#!/usr/bin/env python3
"""Markdown summary of one month plus the year to date, for a chat message or task comment.

  python3 summary.py --config cfg.json --data data.json --month YYYY-MM [--costs costs.md] [--out summary.md]

Profit = net revenue (after store fees) − Google Ads − Meta Ads − manual costs (costs.py file).
The last line is machine-readable: `COSTS: closed` or `COSTS: open (closed through …)`. A cost file without a
closing line always counts as closed (the owner keeps costs current instead of closing each month).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_config, usd_rates  # noqa: E402
import costs as costs_mod  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--month", required=True, help="YYYY-MM, the month being reported")
    ap.add_argument("--costs")
    ap.add_argument("--out")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rep = cfg.get("report", {})
    loc = rep.get("local")
    data = json.load(open(a.data))
    year = a.month[:4]
    ms = [m for m in data["months"] if m["month"][:4] == year and m["month"] <= a.month]
    if not ms or ms[-1]["month"] != a.month:
        sys.exit(f"{a.month} not in {a.data}")
    closed = None
    if a.costs:
        c = costs_mod.load(a.costs)
        closed = c["closed_through"]
        pm = costs_mod.per_month(c, [m["month"] for m in ms], lambda mo: usd_rates(mo, cfg.get("fx_fallback")))
    else:
        pm = {m["month"]: {"usd": 0.0, "items": []} for m in ms}
    for m in ms:
        m["net"] = m["admob"] + m["play_net"] + m["asc_net"]
        m["gross"] = m["admob"] + m["play_gross"] + m["asc_gross"]
        m["other"] = pm[m["month"]]["usd"]
        m["items"] = pm[m["month"]]["items"]
        m["cost"] = m["gads"] + m["meta"] + m["other"]
        m["profit"] = m["net"] - m["cost"]

    def usd(v):
        return ("−$" if v < 0 else "$") + f"{abs(v):,.0f}"

    def vnd(v):
        if not loc:
            return ""
        x = v * loc["per_usd"] / (loc.get("unit") or 1)
        return f"{x:,.{loc.get('decimals', 1)}f}".replace(",", "X").replace(".", ",").replace("X", ".") + (loc.get("suffix") or "")

    def ml(mo):
        return f"{mo[5:]}/{mo[:4]}"

    cur = ms[-1]
    prev = ms[-2] if len(ms) > 1 else None
    L = [f"## {rep.get('title', 'App revenue')} — tháng {ml(a.month)}", ""]
    hdr = "| | USD |" + (" ≈ " + loc["code"] + " |" if loc else "") + (" Tháng trước |" if prev else "")
    L += [hdr, "|---|--:|" + ("--:|" if loc else "") + ("--:|" if prev else "")]

    def row(label, k, bold=False):
        v = cur[k]
        lab = f"**{label}**" if bold else label
        val = f"**{usd(v)}**" if bold else usd(v)
        s = f"| {lab} | {val} |"
        if loc:
            s += f" {vnd(v)} |"
        if prev:
            s += f" {usd(prev[k])} |"
        L.append(s)

    row("AdMob (mọi nguồn quảng cáo)", "admob")
    row("Google Play (sau phí)", "play_net")
    row("App Store (sau phí)", "asc_net")
    row("Thực nhận", "net", True)
    row("Google Ads", "gads")
    row("Meta Ads", "meta")
    row("Chi phí khác", "other")
    row("Tổng chi phí", "cost", True)
    row("Lãi / lỗ", "profit", True)
    if cur["items"]:
        L += ["", "Chi phí khác: " + " · ".join(f"{i['name']} ${i['usd']:,.2f}" for i in cur["items"])]

    L += ["", f"### Lũy kế {year} (T{int(ms[0]['month'][5:])}–T{int(a.month[5:])})", "",
          "| Tháng | Thực nhận | Ads | Chi phí khác | Tổng chi phí | Lãi / lỗ |" + (f" Lãi ≈ {loc['code']} |" if loc else ""),
          "|---|--:|--:|--:|--:|--:|" + ("--:|" if loc else "")]
    for m in ms + [{"month": "Tổng", **{k: sum(x[k] for x in ms) for k in ("net", "gads", "meta", "other", "cost", "profit")}}]:
        t = m["month"] == "Tổng"
        cells = [ml(m["month"]) if not t else "**Tổng**", usd(m["net"]), usd(m["gads"] + m["meta"]), usd(m["other"]),
                 usd(m["cost"]), usd(m["profit"])] + ([vnd(m["profit"])] if loc else [])
        if t:
            cells = [cells[0]] + [f"**{c}**" for c in cells[1:]]
        L.append("| " + " | ".join(cells) + " |")
    net, prof = sum(m["net"] for m in ms), sum(m["profit"] for m in ms)
    gross = sum(m["gross"] for m in ms)
    L += ["", f"Biên lãi lũy kế: {100 * prof / net:.0f}% · Doanh thu gộp lũy kế (trước phí store): {usd(gross)}"
          + (f" ≈ {vnd(gross)}" if loc else "")]

    notes = []
    for k, v in (data.get("status") or {}).items():
        if v.startswith("FAILED"):
            notes.append(f"⚠️ {k}: không lấy được số ({v[:150]})")
    pe = [ml(m["month"]) for m in ms if m.get("play_src") == "sales_estimate"]
    if pe:
        notes.append(f"Google Play {', '.join(pe)}: ước tính từ báo cáo doanh số, earnings chính thức chưa có.")
    ae = [ml(m["month"]) for m in ms if m.get("admob_src") == "ga4_estimate"]
    if ae:
        notes.append(f"AdMob {', '.join(ae)}: ước tính từ GA4 (AdMob API lỗi).")
    # No closing line at all = the owner does not track closing; only a line that lags behind counts as open.
    is_closed = closed is None or closed >= a.month
    if a.costs and not is_closed:
        notes.append(f"Chi phí khác tháng {ml(a.month)} chưa chốt (mới chốt đến {ml(closed)}): lãi có thể còn thay đổi.")
    if notes:
        L += ["", *("- " + n for n in notes)]
    L += ["", "COSTS: closed" if is_closed or not a.costs else f"COSTS: open (closed through {closed or 'none'})"]
    text = "\n".join(L) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
