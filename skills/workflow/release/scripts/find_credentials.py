#!/usr/bin/env python3
"""Find release credentials already on this machine, and copy env values between files without printing them.

scan: lists keystores, Play service accounts, App Store Connect keys, fastlane/.env files, Matchfiles, release
variables in the process environment and CLI logins. Secret values are never printed: variables whose name looks
secret show `<set>`; service-account JSON shows its email and project only.

copy: copies variables from one env file to another git-ignored env file, value bytes untouched.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PRUNE = {
    "node_modules", "build", ".build", "DerivedData", "Pods", "Carthage", "vendor", "dist", "out", "target",
    ".next", ".open-next", ".wrangler", ".vercel", ".gradle", ".git", ".svn", "Library", "Applications",
    "Movies", "Music", "Pictures", "go", "venv", ".venv", "__pycache__", "intermediates", "tmp",
}
HIDDEN_ALLOWED = {".appstoreconnect", ".private_keys", ".keystores", ".fastlane", ".secrets", ".keys", ".android"}
SECRET_WORDS = ("PASSWORD", "TOKEN", "SECRET", "PRIVATE", "BASE64", "P8", "CONTENT")
RELEASE_VAR = re.compile(
    r"KEYSTORE|KEY_ALIAS|KEY_PASSWORD|PLAY_|JSON_KEY|SUPPLY_|ASC_|APP_STORE|APPSTORE|ISSUER_ID|"
    r"^MATCH_|FASTLANE_|CLOUDFLARE_|VERCEL_|HOMEBREW_TAP"
)
SIGNING_PROP = re.compile(
    r"^(store_?file|store_?password|key_?alias|key_?password)$|^[A-Z_]*(KEYSTORE|STORE_FILE|STORE_PASSWORD|KEY_ALIAS)[A-Z_]*$",
    re.I,
)
SA_NAME = re.compile(r"service|account|play|google|api|key|credential|supply|fastlane", re.I)
ASSIGN = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
KINDS = {
    "android": {"keystore", "service-account", "signing-config", "env-file", "process-env"},
    "ios": {"asc-key", "matchfile", "env-file", "process-env"},
    "cloud": {"cli-login", "env-file", "process-env"},
}
CLI_CONFIGS = {
    "gh": [".config/gh/hosts.yml"],
    "wrangler": ["Library/Preferences/.wrangler/config/default.toml", ".wrangler/config/default.toml",
                 ".config/.wrangler/config/default.toml"],
    "vercel": ["Library/Application Support/com.vercel.cli/auth.json", ".local/share/com.vercel.cli/auth.json",
               ".vercel/auth.json"],
}


def is_secret(name: str) -> bool:
    upper = name.upper()
    return any(word in upper for word in SECRET_WORDS)


def unquote(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return re.sub(r"\s+#.*$", "", value)


def shown(name: str, value: str) -> str:
    if not value:
        return "<empty>"
    return "<set>" if is_secret(name) else value


def parse_env(path: Path) -> dict[str, str]:
    values = {}
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return values
    for line in lines:
        match = ASSIGN.match(line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


def resolve(value: str, base: Path) -> str:
    expanded = os.path.expanduser(os.path.expandvars(unquote(value)))
    path = Path(expanded)
    if not path.is_absolute():
        path = base / path
    try:
        return str(path.resolve())
    except OSError:
        return str(path)


def is_env_file(path: Path) -> bool:
    name = path.name
    if name.endswith(".example") or name.endswith(".sample") or name.endswith(".template"):
        return False
    return name == ".env" or name.startswith(".env.") or name == "credentials.env"


def walk(roots: list[Path], max_depth: int):
    seen = set()
    for root in roots:
        root = root.resolve()
        base_depth = len(root.parts)
        for current, dirs, files in os.walk(root, followlinks=False):
            here = Path(current)
            if here in seen:
                dirs[:] = []
                continue
            seen.add(here)
            if len(here.parts) - base_depth >= max_depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs if d not in PRUNE and (not d.startswith(".") or d in HIDDEN_ALLOWED)]
            for name in files:
                yield here / name


def collect(roots: list[Path], max_depth: int) -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {
        "keystore": [], "json": [], "p8": [], "env": [], "matchfile": [], "properties": [], "appfile": [],
    }
    for path in walk(roots, max_depth):
        name = path.name
        lower = name.lower()
        if lower.endswith((".jks", ".keystore")) and lower != "debug.keystore":
            found["keystore"].append(path)
        elif lower.endswith(".p8"):
            found["p8"].append(path)
        elif lower.endswith(".json") and (SA_NAME.search(name) or "fastlane" in path.parts):
            found["json"].append(path)
        elif is_env_file(path):
            found["env"].append(path)
        elif name == "Matchfile":
            found["matchfile"].append(path)
        elif name == "Appfile":
            found["appfile"].append(path)
        elif lower.endswith(".properties"):
            found["properties"].append(path)
    return found


def env_items(env_paths: list[Path]) -> tuple[list[dict], dict[str, list[str]]]:
    items, refs = [], {}
    for path in sorted(env_paths):
        values = {k: v for k, v in parse_env(path).items() if RELEASE_VAR.search(k)}
        if not values:
            continue
        items.append({"kind": "env-file", "path": str(path),
                      "vars": {k: shown(k, unquote(v)) for k, v in values.items()}})
        for name, raw in values.items():
            if unquote(raw) and not is_secret(name):
                refs.setdefault(resolve_near(raw, env_bases(path)), []).append(f"{path}:{name}")
    return items, refs


def env_bases(env_file: Path) -> list[Path]:
    return [env_file.parent, env_file.parent.parent]


def resolve_near(value: str, bases: list[Path]) -> str:
    candidates = [resolve(value, base) for base in bases]
    return next((c for c in candidates if Path(c).exists()), candidates[0])


def subdirs(folder: Path) -> list[Path]:
    try:
        return sorted(p for p in folder.iterdir() if p.is_dir() and not p.name.startswith("."))
    except OSError:
        return []


def signing_items(prop_paths: list[Path], refs: dict[str, list[str]]) -> list[dict]:
    items = []
    for path in sorted(prop_paths):
        values = {k: unquote(v) for k, v in parse_env(path).items() if SIGNING_PROP.search(k)}
        if not values:
            continue
        items.append({"kind": "signing-config", "path": str(path),
                      "vars": {k: shown(k, v) for k, v in values.items()}})
        for name, value in values.items():
            if value and re.search(r"file", name, re.I):
                target = resolve_near(value, [path.parent, *subdirs(path.parent)])
                refs.setdefault(target, []).append(f"{path}:{name}")
    return items


def appfile_refs(appfiles: list[Path], refs: dict[str, list[str]]) -> None:
    for path in sorted(appfiles):
        text = path.read_text(errors="replace")
        key = re.search(r"""json_key_file\s*\(?\s*["']([^"']+)["']""", text)
        if not key:
            continue
        package = re.search(r"""package_name\s*\(?\s*["']([^"']+)["']""", text)
        label = f"{path}:json_key_file" + (f" ({package.group(1)})" if package else "")
        refs.setdefault(resolve_near(key.group(1), [path.parent.parent, path.parent]), []).append(label)


def service_account(path: Path) -> dict | None:
    try:
        if path.stat().st_size > 32_000:
            return None
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("type") != "service_account":
        return None
    return {"client_email": data.get("client_email", ""), "project_id": data.get("project_id", "")}


def issuer_ids(key_path: str, env_paths: list[Path]) -> list[str]:
    out = []
    for path in env_paths:
        values = parse_env(path)
        for name, raw in values.items():
            if name.endswith("_KEY_PATH") and resolve_near(raw, env_bases(path)) == key_path:
                issuer = unquote(values.get(name[: -len("_KEY_PATH")] + "_ISSUER_ID", ""))
                if issuer and issuer not in out:
                    out.append(issuer)
    return out


def redact_url(url: str) -> str:
    return re.sub(r"^(\w+://)[^/@]+@", r"\1<redacted>@", url)


def matchfile_item(path: Path) -> dict:
    text = path.read_text(errors="replace")
    url = re.search(r"""git_url\s*\(?\s*["']([^"']+)["']""", text)
    storage = re.search(r"""storage_mode\s*\(?\s*["']([^"']+)["']""", text)
    return {"kind": "matchfile", "path": str(path), "git_url": redact_url(url.group(1)) if url else "",
            "storage_mode": storage.group(1) if storage else "git"}


def with_referenced(paths: list[Path], refs: dict[str, list[str]], suffixes: tuple[str, ...]) -> list[Path]:
    merged = {p.resolve() for p in paths}
    merged |= {Path(r) for r in refs if r.lower().endswith(suffixes) and Path(r).is_file()}
    return sorted(merged)


def file_items(found: dict[str, list[Path]], refs: dict[str, list[str]]) -> list[dict]:
    items = []
    for path in with_referenced(found["keystore"], refs, (".jks", ".keystore")):
        items.append({"kind": "keystore", "path": str(path), "debug": "debug" in path.name.lower(),
                      "referenced_by": refs.get(str(path.resolve()), [])})
    for path in with_referenced(found["json"], refs, (".json",)):
        identity = service_account(path)
        if identity:
            items.append({"kind": "service-account", "path": str(path), **identity,
                          "referenced_by": refs.get(str(path.resolve()), [])})
    for path in with_referenced(found["p8"], refs, (".p8",)):
        key_id = re.sub(r"^AuthKey_|\.p8$", "", path.name)
        items.append({"kind": "asc-key", "path": str(path), "key_id": key_id,
                      "issuer_ids": issuer_ids(str(path.resolve()), found["env"]),
                      "referenced_by": refs.get(str(path.resolve()), [])})
    items.extend(matchfile_item(path) for path in sorted(found["matchfile"]))
    return items


def process_env_item() -> dict:
    values = {k: shown(k, v) for k, v in sorted(os.environ.items()) if RELEASE_VAR.search(k)}
    return {"kind": "process-env", "vars": values}


def cli_items(home: Path) -> list[dict]:
    return [{"kind": "cli-login", "tool": tool, "logged_in": any((home / p).is_file() for p in paths)}
            for tool, paths in CLI_CONFIGS.items()]


def scan(roots: list[Path], kind: str, max_depth: int) -> dict:
    found = collect(roots, max_depth)
    env_list, refs = env_items(found["env"])
    signing = signing_items(found["properties"], refs)
    appfile_refs(found["appfile"], refs)
    items = file_items(found, refs) + signing + env_list + [process_env_item()] + cli_items(Path.home())
    if kind != "all":
        items = [item for item in items if item["kind"] in KINDS[kind]]
    return {"roots": [str(r) for r in roots], "items": items}


def print_text(report: dict) -> None:
    print("roots: " + ", ".join(report["roots"]))
    for item in report["items"]:
        kind = item["kind"]
        if kind in ("env-file", "signing-config"):
            print(f"\n[{kind}] {item['path']}")
            for name, value in item["vars"].items():
                print(f"  {name}={value}")
        elif kind == "process-env":
            print("\n[process-env]" + ("" if item["vars"] else " (no release variables)"))
            for name, value in item["vars"].items():
                print(f"  {name}={value}")
        elif kind == "cli-login":
            print(f"[cli-login] {item['tool']}: {'logged in' if item['logged_in'] else 'not logged in'}")
        else:
            print(f"\n[{kind}] {item['path']}")
            for key, value in item.items():
                if key in ("kind", "path") or value in ("", [], False):
                    continue
                print(f"  {key}: {', '.join(value) if isinstance(value, list) else value}")


def ensure_ignored(dest: Path) -> None:
    probe = dest.parent
    while not probe.exists():
        probe = probe.parent
    inside = subprocess.run(["git", "-C", str(probe), "rev-parse", "--is-inside-work-tree"],
                            capture_output=True, text=True)
    if inside.returncode != 0:
        return
    tracked = subprocess.run(["git", "-C", str(probe), "ls-files", "--error-unmatch", str(dest)], capture_output=True)
    ignored = subprocess.run(["git", "-C", str(probe), "check-ignore", "-q", "--no-index", str(dest)])
    if tracked.returncode == 0 or ignored.returncode != 0:
        sys.exit(f"{dest} is not git-ignored; add it to .gitignore first")


def copy(src: Path, dest: Path, names: list[str], force: bool) -> None:
    source = parse_env(src)
    pairs = []
    for spec in names:
        src_name, _, dest_name = spec.partition("=")
        dest_name = dest_name or src_name
        if not unquote(source.get(src_name, "")):
            sys.exit(f"{src_name} is missing or empty in {src}")
        pairs.append((src_name, dest_name))
    ensure_ignored(dest)
    lines = dest.read_text().splitlines() if dest.exists() else []
    for src_name, dest_name in pairs:
        index = next((i for i, line in enumerate(lines)
                      if (m := ASSIGN.match(line)) and m.group(1) == dest_name), None)
        if index is not None and unquote(ASSIGN.match(lines[index]).group(2)) and not force:
            sys.exit(f"{dest_name} already has a value in {dest}; pass --force to replace it")
        new_line = f"{dest_name}={source[src_name]}"
        if index is None:
            lines.append(new_line)
        else:
            lines[index] = new_line
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write("\n".join(lines) + "\n")
    os.chmod(dest, 0o600)
    for src_name, dest_name in pairs:
        print(f"copied {src_name} -> {dest}:{dest_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    scan_p = sub.add_parser("scan")
    scan_p.add_argument("--root", action="append", type=Path, help="folder to search (repeatable; default ~)")
    scan_p.add_argument("--kind", choices=["all", "android", "ios", "cloud"], default="all")
    scan_p.add_argument("--max-depth", type=int, default=8)
    scan_p.add_argument("--json", action="store_true")
    copy_p = sub.add_parser("copy")
    copy_p.add_argument("--from", dest="src", type=Path, required=True)
    copy_p.add_argument("--to", dest="dest", type=Path, required=True)
    copy_p.add_argument("--force", action="store_true")
    copy_p.add_argument("names", nargs="+", metavar="VAR[=DEST_VAR]")
    args = parser.parse_args()
    if args.command == "copy":
        copy(args.src.expanduser(), args.dest.expanduser().absolute(), args.names, args.force)
        return
    report = scan([r.expanduser() for r in (args.root or [Path.home()])], args.kind, args.max_depth)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text(report)


if __name__ == "__main__":
    main()
