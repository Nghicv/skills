#!/usr/bin/env python3
"""Render data.json (from collect.py) into one self-contained HTML report.

  python3 render.py --config cfg.json --data data.json --out report.html [--costs costs.md]

Reads the config's "report" section (title, local currency, notes) and "fx_fallback".
With --costs (see costs.py), manual costs come from that file and the page shows them read-only;
without it, the page seeds an editable cost list from report.other_costs (kept in the browser).
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_config, usd_rates  # noqa: E402
import costs as costs_mod  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "report.html")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--costs", help="Markdown or JSON cost file (costs.py format)")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rep_cfg = cfg.get("report", {})
    rep_cfg.setdefault("title", "App revenue")
    data = json.load(open(a.data))
    if not data.get("months"):
        sys.exit("data.json has no months")
    if a.costs:
        c = costs_mod.load(a.costs)
        mos = [m["month"] for m in data["months"]]
        pm = costs_mod.per_month(c, mos, lambda mo: usd_rates(mo, cfg.get("fx_fallback")))
        for m in data["months"]:
            m["other"] = pm[m["month"]]["usd"]
            m["other_items"] = pm[m["month"]]["items"]
        data["costs_file"] = {"closed_through": c["closed_through"]}
    data["config"] = rep_cfg
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # keep the JSON from closing <script>
    page = open(TEMPLATE, encoding="utf-8").read()
    page = page.replace("__TITLE__", html.escape(rep_cfg["title"])).replace("/*__REPORT__*/null", payload)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
