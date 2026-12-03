#!/usr/bin/env python3
"""One-time AdMob API login (OAuth, read-only). The AdMob API rejects service accounts.

  python3 admob_login.py --client CLIENT.json --token OUT_TOKEN.json [--no-browser]

CLIENT.json: a Google OAuth *Desktop* client ({"installed": {...}} as downloaded, or flat
{"client_id", "client_secret"}); its Cloud project must have the AdMob API enabled.
Opens the consent page, catches the redirect on 127.0.0.1, and writes the refresh token to
OUT_TOKEN.json (chmod 600). Re-run only if the token is revoked.
"""
import argparse
import http.server
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
import webbrowser

SCOPE = "https://www.googleapis.com/auth/admob.readonly"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client", required=True)
    ap.add_argument("--token", required=True)
    ap.add_argument("--no-browser", action="store_true", help="print the URL instead of opening it")
    a = ap.parse_args()
    c = json.load(open(os.path.expanduser(a.client)))
    c = c.get("installed") or c.get("web") or c
    state = secrets.token_urlsafe(16)
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state and "code" in q:
                got["code"] = q["code"]
                msg = "AdMob login done. You can close this tab."
            else:
                msg = "Login failed: " + q.get("error", "state mismatch")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg.encode())

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": c["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    print("Open this URL and approve read-only AdMob access:\n" + url, file=sys.stderr)
    if not a.no_browser:
        webbrowser.open(url)
    srv.timeout = 300
    for _ in range(10):  # tolerate stray requests such as /favicon.ico
        srv.handle_request()
        if "code" in got:
            break
    else:
        sys.exit("no authorization code received")
    body = urllib.parse.urlencode({"code": got["code"], "client_id": c["client_id"], "client_secret": c["client_secret"],
                                   "redirect_uri": redirect, "grant_type": "authorization_code"}).encode()
    tok = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", data=body, timeout=60).read())
    if "refresh_token" not in tok:
        sys.exit("Google returned no refresh_token; revoke the app at myaccount.google.com/permissions and retry")
    path = os.path.expanduser(a.token)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"client_id": c["client_id"], "client_secret": c["client_secret"],
                   "refresh_token": tok["refresh_token"], "scope": SCOPE}, f)
    print(f"saved refresh token to {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
