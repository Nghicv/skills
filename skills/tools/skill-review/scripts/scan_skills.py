#!/usr/bin/env python3
"""scan_skills.py — read-only leak scan for Agent Skills (or any folder) before they are shared.

Finds: provider secrets and assigned credentials, credential files, personal machine paths,
real e-mail addresses, non-example bundle ids, internal hosts / private IPs, task-tracker keys,
the current machine's identity ($USER, home, git user.name/email, hostname) and every term in
a LOCAL denylist (company, app, people, domain names) that must never ship.

Denylist (never commit it): $SKILL_REVIEW_DENYLIST or ~/.config/skill-review/denylist.txt
  one term per line, '#' comments, 're:<regex>' for a regular expression.

Suppress a reviewed false positive with 'skill-review: allow' on the same line.

Exit codes: 0 clean, 1 findings at or above --fail-on, 2 usage error. Writes nothing.
"""
import argparse
import getpass
import json
import math
import os
import re
import socket
import subprocess
import sys

SEVERITIES = ["low", "medium", "high"]
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "build", "DerivedData", ".gradle", ".idea"}
MAX_BYTES = 2_000_000
ALLOW_MARK = re.compile(r"skill-review:\s*allow", re.I)
PLACEHOLDER = re.compile(
    r"example|sample|dummy|fake|placeholder|your[_-]?|xxx|changeme|redacted|<[^>]*>|\.\.\.|\*\*\*|"
    r"^\$|\$\{|\{\{|test[_-]?key|not[_-]?a[_-]?real",
    re.I,
)
DENYLIST_PATH = os.environ.get(
    "SKILL_REVIEW_DENYLIST", os.path.join(os.path.expanduser("~"), ".config", "skill-review", "denylist.txt")
)

# (rule id, severity, regex, value group or 0) — secrets: the value is redacted in output.
SECRET_RULES = [
    ("private-key", "high", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----", 0),
    ("aws-access-key", "high", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", 0),
    ("google-api-key", "high", r"\bAIza[0-9A-Za-z_\-]{35}\b", 0),
    ("google-oauth-secret", "high", r"\bGOCSPX-[A-Za-z0-9_\-]{20,}", 0),
    ("github-token", "high", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})", 0),
    ("gitlab-token", "high", r"\bglpat-[A-Za-z0-9_\-]{20,}", 0),
    ("slack-token", "high", r"\bxox[abprs]-[A-Za-z0-9-]{10,}", 0),
    ("slack-webhook", "high", r"hooks\.slack\.com/services/T[A-Za-z0-9]+/B[A-Za-z0-9]+/[A-Za-z0-9]+", 0),
    ("ai-api-key", "high", r"\bsk-(?:ant-|proj-|or-)?[A-Za-z0-9_\-]{24,}", 0),
    ("stripe-live-key", "high", r"\b[rs]k_live_[A-Za-z0-9]{16,}", 0),
    ("firebase-server-key", "high", r"\bAAAA[A-Za-z0-9_\-]{7}:[A-Za-z0-9_\-]{100,}", 0),
    ("telegram-bot-token", "high", r"\b\d{8,10}:AA[A-Za-z0-9_\-]{33}\b", 0),
    ("jwt", "high", r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}", 0),
    ("url-credentials", "high", r"\b[a-z][a-z0-9+.\-]*://[^/\s:@'\"]+:([^/\s:@'\"]{3,})@", 1),
    (
        "assigned-secret",
        "high",
        r"(?i)\b(?:api[_-]?key|secret|client[_-]?secret|token|access[_-]?token|password|passwd|"
        r"private[_-]?key|access[_-]?key)\b[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-+/=.]{12,})",
        1,
    ),
    ("assigned-password", "high", r"(?i)\b(?:password|passwd|pwd)\b[\"']?\s*[:=]\s*[\"']?([^\s\"'`,;]{6,})", 1),
    ("apple-issuer-id", "medium", r"(?i)issuer[^\n]{0,24}?\b([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b", 1),
    ("apple-key-file", "medium", r"\bAuthKey_([A-Z0-9]{10})\.p8\b", 1),
    ("apple-key-id", "medium", r"\b(?i:key[_ -]?id|kid)\b[\"']?[\s:=]+[\"']?((?=[A-Z]*\d)[A-Z0-9]{10})\b", 1),
    ("apple-team-id", "medium", r"(?i)\b(?:team[_ -]?id|DEVELOPMENT_TEAM)\b[\"']?\s*[:=]\s*[\"']?([A-Z0-9]{10})\b", 1),
]

# Coupling rules — the match is shown, it is the thing to generalise.
PUBLIC_EMAIL_DOMAINS = re.compile(
    r"(?:^|\.)(?:example\.(?:com|org|net)|example|test|invalid|localhost|users\.noreply\.github\.com)$", re.I
)
VENDOR_BUNDLE_PREFIX = re.compile(
    r"^(?:com\.(?:example|apple|google|android|facebook|squareup|github|microsoft|amazon|anthropic|openai)|"
    r"org\.(?:gradle|jetbrains|junit|apache|json|xml|w3)|io\.(?:flutter|ktor|reactivex)|androidx|"
    r"net\.(?:java|sf)|org\.example|com\.acme|dev\.example)(?:\.|$)",
    re.I,
)
PLACEHOLDER_USERS = {"you", "me", "user", "username", "name", "example", "runner", "shared", "admin", "jane", "john", "dev", "agent"}
TASK_KEY_IGNORE = {"UTF", "ISO", "SHA", "RFC", "CVE", "AES", "HTTP", "TLS", "SSL", "MD", "RGB", "ARGB", "GPT", "UUID", "ES", "HS", "RS", "PS", "IP", "X", "P", "ARM", "UI", "API", "IOS"}

COUPLING_RULES = [
    ("machine-path", "medium", r"(?:/Users/|/home/|[A-Za-z]:\\\\?Users\\\\?)([A-Za-z0-9._-]+)"),
    ("email", "medium", r"(?<![:/\w.%+\-])[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})\b"),
    ("bundle-id", "medium", r"(?<![\w./-])((?:com|vn|io|net|org|co|app|dev|me|ai)\.[a-z][a-z0-9_\-]*\.[a-z][a-z0-9_.\-]*[a-z0-9])(?![\w/-])"),
    ("internal-host", "medium", r"\b([a-z0-9][a-z0-9\-.]*\.(?:internal|corp|intranet|lan))\b"),
    ("private-ip", "medium", r"\b((?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2,3})\b"),
    ("workspace-path", "low", r"(~/(?:Workspace|Projects|Developer|Code|src|repos|work)/[A-Za-z0-9._\-/]+)"),
    ("task-key", "low", r"\b([A-Z]{2,}[A-Z0-9]{0,8})-(\d{1,6})\b"),
]

CREDENTIAL_FILES = re.compile(
    r"^(?:\.env(?:\.(?!example$|sample$|template$|dist$)[\w.-]+)?|.*\.(?:p8|p12|pfx|jks|keystore|mobileprovision|provisionprofile|"
    r"cer|der)|id_(?:rsa|dsa|ecdsa|ed25519)|\.netrc|\.pgpass|google-services\.json|GoogleService-Info\.plist|"
    r"credentials(?:\.json)?|service[-_]?account.*\.json|.*secret.*\.(?:json|ya?ml|txt)|.*\.pem|.*\.key)$",
    re.I,
)


def entropy(s):
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def redact(value):
    return value[:4] + "…" + f"({len(value)} chars)" if len(value) > 6 else "…"


def load_terms(path):
    terms = []
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("re:"):
                    terms.append(("deny-term", re.compile(line[3:], re.I)))
                elif len(line) >= 3:
                    terms.append(("deny-term", re.compile(r"(?<![\w])" + re.escape(line) + r"(?![\w])", re.I)))
    return terms


def git_config(key):
    try:
        out = subprocess.run(["git", "config", "--global", key], capture_output=True, text=True, timeout=5)
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def identity_terms():
    found = set()
    for value in (getpass.getuser(), git_config("user.name"), git_config("user.email"), socket.gethostname().split(".")[0]):
        value = (value or "").strip()
        if len(value) >= 4 and value.lower() not in PLACEHOLDER_USERS and value.lower() not in {"localhost", "root"}:
            found.add(value)
    return [("identity", re.compile(r"(?<![\w])" + re.escape(v) + r"(?![\w])", re.I)) for v in sorted(found)]


class Scanner:
    def __init__(self, terms, min_severity):
        self.terms = terms
        self.min_rank = SEVERITIES.index(min_severity)
        self.findings = []
        self.seen = set()
        self.secret_rules = [(r, s, re.compile(p), g) for r, s, p, g in SECRET_RULES]
        self.coupling_rules = [(r, s, re.compile(p)) for r, s, p in COUPLING_RULES]

    def add(self, severity, rule, where, line, shown):
        key = (where, line, shown.lower())
        if SEVERITIES.index(severity) >= self.min_rank and key not in self.seen:
            self.seen.add(key)
            self.findings.append({"severity": severity, "rule": rule, "where": where, "line": line, "match": shown})

    def scan_line(self, text, where, lineno):
        if ALLOW_MARK.search(text):
            return
        for rule, sev, rx, group in self.secret_rules:
            for m in rx.finditer(text):
                value = m.group(group)
                if PLACEHOLDER.search(value) or PLACEHOLDER.search(m.group(0)):
                    continue
                if rule == "assigned-password" and re.fullmatch(r"[A-Z0-9_]+", value):
                    continue
                if rule == "assigned-secret" and (re.fullmatch(r"[A-Z0-9_]+", value) or entropy(value) < 3.3):
                    continue
                self.add(sev, rule, where, lineno, redact(value))
        for rule, sev, rx in self.coupling_rules:
            for m in rx.finditer(text):
                value = m.group(1)
                if rule == "machine-path" and value.lower() in PLACEHOLDER_USERS:
                    continue
                if rule == "email" and (PUBLIC_EMAIL_DOMAINS.search(value) or m.group(0).startswith("git@")):
                    continue
                if rule == "bundle-id" and (VENDOR_BUNDLE_PREFIX.search(value) or PLACEHOLDER.search(value)):
                    continue
                if rule == "internal-host" and PLACEHOLDER.search(value):
                    continue
                if rule == "task-key" and value in TASK_KEY_IGNORE:
                    continue
                self.add(sev, rule, where, lineno, m.group(0))
        for rule, rx in self.terms:
            for m in rx.finditer(text):
                self.add("high", rule, where, lineno, m.group(0))

    def scan_file(self, path, display):
        name = os.path.basename(path)
        if CREDENTIAL_FILES.match(name):
            self.add("high", "credential-file", display, 0, name)
        try:
            if os.path.getsize(path) > MAX_BYTES:
                self.add("low", "skipped-large-file", display, 0, name)
                return
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            self.add("low", "unreadable", display, 0, str(e.strerror))
            return
        if b"\0" in data[:8192]:
            return
        for i, text in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
            self.scan_line(text, display, i)

    def scan_path(self, root):
        if os.path.isfile(root):
            self.scan_file(root, root)
            return
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for fn in sorted(filenames):
                full = os.path.join(dirpath, fn)
                if not os.path.islink(full):
                    self.scan_file(full, os.path.relpath(full))

    def scan_history(self, root):
        """Scan lines ever added under root in git history: a deleted secret is still published."""
        base = root if os.path.isdir(root) else os.path.dirname(root) or "."
        cmd = ["git", "-c", "core.fsmonitor=false", "-C", base, "log", "-p", "--all", "--no-color", "--no-ext-diff",
               "--format=@@commit %h", "--", os.path.abspath(root)]
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=120)
        except (OSError, subprocess.SubprocessError) as e:
            self.add("low", "history-unavailable", root, 0, str(e))
            return
        if out.returncode != 0:
            self.add("low", "history-unavailable", root, 0, out.stderr.strip()[:120])
            return
        commit, fname = "?", "?"
        for text in out.stdout.splitlines():
            if text.startswith("@@commit "):
                commit = text.split()[1]
            elif text.startswith("+++ b/"):
                fname = text[6:]
            elif text.startswith("+") and not text.startswith("+++"):
                self.scan_line(text[1:], f"history {commit}:{fname}", 0)


def main():
    ap = argparse.ArgumentParser(description="Read-only leak scan for Agent Skills before sharing.")
    ap.add_argument("paths", nargs="*", default=["."], help="skill folders or files (default: .)")
    ap.add_argument("--denylist", default=DENYLIST_PATH, help="local term list (default: %(default)s)")
    ap.add_argument("--no-identity", action="store_true", help="skip $USER / git identity / hostname terms")
    ap.add_argument("--history", action="store_true", help="also scan lines ever added in git history")
    ap.add_argument("--min-severity", choices=SEVERITIES, default="medium", help="lowest severity shown")
    ap.add_argument("--fail-on", choices=SEVERITIES, default="high", help="exit 1 at or above this severity")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    for p in args.paths:
        if not os.path.exists(p):
            print(f"error: no such path: {p}", file=sys.stderr)
            return 2
    terms = load_terms(args.denylist) + ([] if args.no_identity else identity_terms())
    scanner = Scanner(terms, args.min_severity)
    for p in args.paths:
        scanner.scan_path(p)
        if args.history:
            scanner.scan_history(p)

    order = {s: i for i, s in enumerate(reversed(SEVERITIES))}
    findings = sorted(scanner.findings, key=lambda f: (order[f["severity"]], f["where"], f["line"]))
    denylist_note = args.denylist if os.path.isfile(args.denylist) else f"none ({args.denylist} missing)"
    if args.json:
        print(json.dumps({"denylist": denylist_note, "findings": findings}, ensure_ascii=False, indent=2))
    else:
        for f in findings:
            loc = f"{f['where']}:{f['line']}" if f["line"] else f["where"]
            print(f"{f['severity'].upper():6} {f['rule']:20} {loc}  {f['match']}")
        counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
        print(f"\n{counts['high']} high, {counts['medium']} medium, {counts['low']} low · denylist: {denylist_note}")
    fail_rank = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(f["severity"]) >= fail_rank for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
