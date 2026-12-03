"""Shared helpers: config, HTTP, Google service-account tokens, FX rates, month ranges."""
import calendar
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def load_config(path):
    with open(os.path.expanduser(path)) as f:
        return json.load(f)


def expand(p):
    return os.path.expanduser(p) if p else p


def http(url, headers=None, data=None, ok404=False):
    """GET/POST and return bytes. With ok404, a 404/410 (report not available) returns None."""
    req = urllib.request.Request(url, headers=headers or {}, data=data)
    try:
        return urllib.request.urlopen(req, timeout=90).read()
    except urllib.error.HTTPError as e:
        if ok404 and e.code in (404, 410):
            return None
        body = e.read().decode(errors="replace")[:400]
        raise RuntimeError(f"HTTP {e.code} {url.split('?')[0]}: {body}") from None


def months(start, end):
    """'YYYY-MM' .. 'YYYY-MM' inclusive."""
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    out = []
    while (y, m) <= (ey, em):
        out.append(f"{y}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def month_bounds(mo):
    y, m = map(int, mo.split("-"))
    return datetime.date(y, m, 1), datetime.date(y, m, calendar.monthrange(y, m)[1])


def google_sa_token(sa_path, scope):
    import jwt  # PyJWT + cryptography
    sa = json.load(open(expand(sa_path)))
    now = int(time.time())
    assertion = jwt.encode({"iss": sa["client_email"], "scope": scope, "aud": sa["token_uri"],
                            "iat": now, "exp": now + 3000}, sa["private_key"], algorithm="RS256")
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": assertion}).encode()
    return json.loads(http(sa["token_uri"], data=body))["access_token"]


_FX = {}


def usd_rates(mo, fallback):
    """Units of each currency per 1 USD, ECB mid-month rate (frankfurter); config fallback for the rest."""
    if mo not in _FX:
        day = f"{mo}-15"
        if day > datetime.date.today().isoformat():
            day = datetime.date.today().isoformat()
        try:
            r = json.loads(http(f"https://api.frankfurter.dev/v1/{day}?base=USD"))["rates"]
        except Exception as e:  # offline or API change: fall back entirely
            print(f"warn: FX lookup failed ({e}); using fx_fallback only", file=sys.stderr)
            r = {}
        r.update({k: v for k, v in (fallback or {}).items() if k not in r})
        r["USD"] = 1.0
        _FX[mo] = r
    return _FX[mo]


def warn(msg):
    print(f"warn: {msg}", file=sys.stderr)
