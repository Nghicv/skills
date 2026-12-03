#!/usr/bin/env python3
"""Render data.json (from collect.py) into one self-contained HTML report.

  python3 render.py --config cfg.json --data data.json --out report.html

Reads only the config's "report" section (title, local currency, other costs, notes).
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_config  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "report.html")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rep_cfg = load_config(a.config).get("report", {})
    rep_cfg.setdefault("title", "App revenue")
    data = json.load(open(a.data))
    if not data.get("months"):
        sys.exit("data.json has no months")
    data["config"] = rep_cfg
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # keep the JSON from closing <script>
    page = open(TEMPLATE, encoding="utf-8").read()
    page = page.replace("__TITLE__", html.escape(rep_cfg["title"])).replace("/*__REPORT__*/null", payload)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
