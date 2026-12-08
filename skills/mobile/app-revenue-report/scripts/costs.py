#!/usr/bin/env python3
"""Manual costs (everything without an API: tools, hosting, freelancers…) from a Markdown or JSON file.

  python3 costs.py --costs costs.md --from 2026-01 --to 2026-11 [--config cfg.json]   # print per-month USD

Markdown: any tables, recognised by their header row (column order is free, extra columns ignored):

  | Khoản | Số tiền | Tiền tệ | Từ tháng | Đến tháng |     recurring, per month (Đến tháng optional)
  | Tháng | Khoản | Số tiền | Tiền tệ |                   one-off, in that month

English headers work too (Item, Amount, Currency, From, To, Month). Currency defaults to USD. VND amounts
may use dots or commas as thousand separators. A line `Đã chốt đến tháng: YYYY-MM` (or `Closed through:`)
says the owner has entered every cost up to that month (optional: without it
no month is reported as open).

JSON: {"recurring": [{name, amount, currency, from, to}], "one_off": [{month, name, amount, currency}],
       "closed_through": "YYYY-MM"}
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import load_config, months, usd_rates  # noqa: E402

COLS = {"name": ("khoản", "khoan", "item", "name"), "amount": ("số tiền", "so tien", "amount"),
        "currency": ("tiền tệ", "tien te", "currency"), "from": ("từ tháng", "tu thang", "from"),
        "to": ("đến tháng", "den thang", "to"), "month": ("tháng", "thang", "month"),
        "note": ("ghi chú", "ghi chu", "note")}
MONTH = re.compile(r"^\d{4}-\d{2}$")


def _col(h):
    h = h.strip().lower()
    for k, names in COLS.items():
        if h in names:
            return k
    return None


def _amount(s, cur):
    s = s.strip().replace(" ", "")
    if not s:
        return 0.0
    if cur in ("VND", "JPY", "KRW", "IDR"):  # no minor unit: every separator is a thousands separator
        return float(re.sub(r"[^\d-]", "", s) or 0)
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s) or re.fullmatch(r"-?\d+,\d{1,2}", s):  # 1.234,56 / 12,99
        s = s.replace(".", "").replace(",", ".")
    return float(s.replace(",", ""))


def parse_markdown(text):
    out = {"recurring": [], "one_off": [], "closed_through": None}
    # Only a line that starts with the phrase counts: an example inside a sentence or a quote must not close a month.
    for m in re.finditer(r"^[ \t*_-]*(?:đã chốt đến tháng|da chot den thang|closed through)\**\s*[:：]\s*\**\s*(\S*)",
                         text, re.I | re.M):
        v = m.group(1).strip("*`")
        out["closed_through"] = v if MONTH.match(v) else None
    head = None
    for line in text.splitlines():
        line = line.strip()
        if not line:  # a stray blank line inside a table does not end it
            continue
        if not line.startswith("|"):
            head = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if head is None:
            head = [_col(c) for c in cells]
            if "amount" not in head or "name" not in head:
                head = None
                continue
            continue
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        row = {k: v for k, v in zip(head, cells) if k}
        if not row.get("name") or not row.get("amount"):
            continue
        cur = (row.get("currency") or "USD").upper()
        try:
            item = {"name": row["name"], "amount": _amount(row["amount"], cur), "currency": cur}
        except ValueError:
            print(f"warn: costs: cannot read amount {row['amount']!r} for {row['name']!r} — row skipped", file=sys.stderr)
            continue
        if "month" in head and MONTH.match(row.get("month", "")):
            out["one_off"].append({**item, "month": row["month"]})
        elif "from" in head:
            if not MONTH.match(row.get("from", "")):
                print(f"warn: costs: {row['name']!r} has no valid 'from' month — row skipped", file=sys.stderr)
                continue
            to = row.get("to", "")
            out["recurring"].append({**item, "from": row["from"], "to": to if MONTH.match(to) else None})
    return out


def load(path):
    text = open(os.path.expanduser(path), encoding="utf-8").read()
    if path.endswith(".json"):
        d = json.loads(text)
        d.setdefault("recurring", [])
        d.setdefault("one_off", [])
        d.setdefault("closed_through", None)
        return d
    return parse_markdown(text)


def per_month(costs, mos, fx):
    """{month: {"usd": total, "items": [{name, usd, amount, currency, kind}]}}"""
    out = {}
    for mo in mos:
        items = []
        for r in costs["recurring"]:
            if r["from"] <= mo and (not r.get("to") or mo <= r["to"]):
                items.append({**r, "kind": "recurring"})
        items += [{**o, "kind": "one_off"} for o in costs["one_off"] if o["month"] == mo]
        rates = fx(mo)
        for it in items:
            rate = rates.get(it["currency"])
            if not rate:
                print(f"warn: costs: no FX rate for {it['currency']} — add it to fx_fallback; {it['name']} counted as 0",
                      file=sys.stderr)
            it["usd"] = round(it["amount"] / rate, 2) if rate else 0.0
        out[mo] = {"usd": round(sum(i["usd"] for i in items), 2),
                   "items": [{k: i.get(k) for k in ("name", "usd", "amount", "currency", "kind")} for i in items]}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--costs", required=True)
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--config", help="for fx_fallback")
    a = ap.parse_args()
    fb = load_config(a.config).get("fx_fallback") if a.config else None
    c = load(a.costs)
    res = per_month(c, months(a.start, a.end), lambda mo: usd_rates(mo, fb))
    print(json.dumps({"closed_through": c["closed_through"], "months": res}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
