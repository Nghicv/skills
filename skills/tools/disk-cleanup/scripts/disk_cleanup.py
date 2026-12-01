#!/usr/bin/env python3
"""disk_cleanup.py — safe, config-driven disk cleanup for dev machines running coding agents.

  disk_cleanup.py report                 # sizes of known heavy folders + safety class; deletes nothing
  disk_cleanup.py task <TASK-KEY>        # remove one task's scratch/build leftovers (e.g. ABC-52)
  disk_cleanup.py auto                   # threshold-driven: clean leftovers of finished tasks, warn, pause/resume agents
  add --dry-run to any mode to only print what would happen.

All machine-specific values come from a LOCAL config (never committed):
  $DISK_CLEANUP_CONFIG or ~/.config/disk-cleanup/config.json   (see config.example.json)

Safety rules (enforced in code, not just documented):
  * Only paths that resolve (realpath, symlinks followed) INSIDE a configured allow-root are ever deleted.
  * Anything inside a configured `protect` path is never deleted, even if it is inside an allow-root.
  * Network: only the optional task-tracker URL, and only if it points to 127.0.0.1 / localhost / ::1.
  * Reads no credentials; logs paths and sizes only.
Python 3.8+ standard library only.
"""
import argparse, datetime, fnmatch, glob, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

HOME = os.path.expanduser("~")
CFG_CACHE = {}
CONFIG = os.environ.get("DISK_CLEANUP_CONFIG", os.path.join(HOME, ".config", "disk-cleanup", "config.json"))
STATE_DIR = os.path.join(HOME, ".local", "state", "disk-cleanup")
LOG = os.path.join(STATE_DIR, "disk-cleanup.log")
STATE = os.path.join(STATE_DIR, "state.json")
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_KEY = re.compile(r"^[A-Za-z]{1,10}-\d{1,7}$")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: a local service must not be able to bounce requests to another host."""
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)

# Well-known heavy locations shown by `report` (never auto-deleted unless listed in config as cleanable).
KNOWN = [
    ("Xcode DerivedData", "~/Library/Developer/Xcode/DerivedData", "rebuildable — safe when no build is running"),
    ("iOS Simulator devices", "~/Library/Developer/CoreSimulator/Devices", "ASK — `xcrun simctl delete unavailable` is safe"),
    ("iOS DeviceSupport", "~/Library/Developer/Xcode/iOS DeviceSupport", "ASK — keep versions of devices you still use"),
    ("Android emulators (AVD)", "~/.android/avd", "ASK — each AVD is a user decision"),
    ("Android SDK", "~/Library/Android/sdk", "ASK — remove unused platforms/system-images via sdkmanager"),
    ("Gradle", "~/.gradle", "caches re-download — `caches/` safe when no build is running"),
    ("npm cache", "~/.npm", "safe — re-downloads"),
    ("CocoaPods cache", "~/Library/Caches/CocoaPods", "safe — re-downloads"),
    ("Claude Code transcripts", "~/.claude/projects", "ASK — conversation history"),
    ("Claude desktop VM bundles", "~/Library/Application Support/Claude/vm_bundles", "ASK — re-downloaded by the app when needed"),
    ("System temp (user)", "/private/tmp", "partly — only task scratch matched by config"),
]


def log(msg):
    os.makedirs(STATE_DIR, exist_ok=True)
    line = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def expand(p):
    return os.path.realpath(os.path.expanduser(p))


def load_config():
    if not os.path.exists(CONFIG):
        sys.exit(f"No config at {CONFIG}. Copy config.example.json there and edit it (chmod 600).")
    st = os.stat(CONFIG)
    if st.st_uid != os.getuid() or st.st_mode & 0o022:
        sys.exit(f"Refusing {CONFIG}: must be owned by you and not group/world-writable (chmod 600)")
    with open(CONFIG) as f:
        cfg = json.load(f)
    cfg["_allow"] = [expand(p) for p in cfg.get("allow_roots", [])]
    cfg["_protect"] = [expand(p) for p in cfg.get("protect", [])] + [HOME, "/", expand("~/.ssh"), expand("~/.config")]
    tr = cfg.get("task_tracker") or {}
    if tr.get("api"):
        host = urllib.parse.urlparse(tr["api"]).hostname
        if host not in LOOPBACK:
            sys.exit(f"task_tracker.api must be loopback (127.0.0.1/localhost), got {host!r} — refusing network access")
        if tr.get("kind") == "paperclip":
            for v in [tr.get("company_id", ""), tr.get("notify_project_id") or "00000000-0000-0000-0000-000000000000",
                      *cfg.get("pause_agents", [])]:
                if not SAFE_ID.match(str(v)):
                    sys.exit(f"Invalid id in config: {v!r} (letters, digits, - and _ only)")
    return cfg


def is_deletable(cfg, path):
    """Deletable only if the REAL path is strictly inside an allow-root and not inside any protected path.
    HOME and / are protected as exact paths only (allow-roots usually live under HOME)."""
    rp = os.path.realpath(path)
    for p in cfg["_protect"]:
        if rp == p:
            return False
        if p not in (HOME, "/") and rp.startswith(p + os.sep):
            return False
    return any(rp.startswith(a + os.sep) for a in cfg["_allow"])


def size_of(path):
    try:
        out = subprocess.run(["du", "-sk", path], capture_output=True, text=True, timeout=600).stdout.split()
        return int(out[0]) * 1024 if out else 0
    except Exception:
        return 0


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit in ("B", "KB") else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}PB"


def free_gb(cfg):
    return shutil.disk_usage(cfg.get("volume", "/")).free / 1024 ** 3


def remove(cfg, path, dry, why):
    if not os.path.lexists(path):
        return 0
    if not is_deletable(cfg, path):
        log(f"SKIP (not in allow-roots or protected) {path}")
        return 0
    n = size_of(path)
    if dry:
        log(f"DRY  {human(n):>8}  {path}  — {why}")
        return n
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
        log(f"DEL  {human(n):>8}  {path}  — {why}")
        return n
    except OSError as e:
        log(f"FAIL {path}: {e}")
        return 0


def in_use(path):
    """True if any process has files open under path (best effort, macOS/Linux)."""
    try:
        r = subprocess.run(["lsof", "+D", path], capture_output=True, text=True, timeout=120)
        return bool(r.stdout.strip())
    except Exception:
        return False


# ---------- task tracker (optional, loopback only) ----------
def tracker_get(cfg, path):
    tr = cfg["task_tracker"]
    req = urllib.request.Request(tr["api"].rstrip("/") + path, headers={"Accept": "application/json"})
    with _OPENER.open(req, timeout=15) as r:
        return json.load(r)


def tracker_send(cfg, method, path, body):
    tr = cfg["task_tracker"]
    req = urllib.request.Request(tr["api"].rstrip("/") + path, method=method, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with _OPENER.open(req, timeout=15) as r:
        return json.load(r)


def task_status(cfg, key):
    tr = cfg.get("task_tracker") or {}
    if tr.get("kind") != "paperclip":
        return None
    try:
        data = tracker_get(cfg, f"/companies/{tr['company_id']}/issues?q={urllib.parse.quote(key)}&limit=10")
        data = data.get("issues", data) if isinstance(data, dict) else data
        for it in data:
            if it.get("identifier", "").upper() == key.upper():
                return it.get("status")
    except Exception as e:
        log(f"task tracker unavailable ({type(e).__name__}) — treating {key} as unknown")
    return None


# ---------- candidates ----------
def task_key_of(cfg, path):
    m = re.search(cfg.get("task_key_regex", r"(?i)\b([a-z]{2,6})[-_]?(\d+)"), os.path.basename(path))
    if not m:
        return None
    return f"{m.group(1).upper()}-{m.group(2)}"


def scratch_items(cfg):
    items = []
    for pat in cfg.get("task_scratch_globs", []):
        items += glob.glob(os.path.expanduser(pat))
    return sorted(set(items))


def git_worktree_remove(path, dry):
    """Remove a git worktree properly (so `git worktree list` stays clean)."""
    gitfile = os.path.join(path, ".git")
    if not os.path.isfile(gitfile):
        return False
    try:
        main = os.path.realpath(open(gitfile).read().split("gitdir:", 1)[1].strip().split("/.git/worktrees/")[0])
    except Exception:
        return False
    roots = [expand(r) for r in CFG_CACHE.get("repo_roots", [])]
    if not any(main == r or main.startswith(r + os.sep) for r in roots):
        log(f"SKIP worktree {path}: its repo {main} is not under repo_roots — not running git there")
        return False
    if dry:
        log(f"DRY  git -C {main} worktree remove --force {path}")
        return True
    # Neutralise repo-controlled code paths (fsmonitor, hooks) — git runs with only these safe overrides.
    safe = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.untrackedCache=false", "-C", main]
    r = subprocess.run(safe + ["worktree", "remove", "--force", path], capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": HOME, "GIT_CONFIG_NOSYSTEM": "1"})
    if r.returncode == 0:
        log(f"DEL  worktree {path}")
        subprocess.run(safe + ["worktree", "prune"], capture_output=True,
                       env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": HOME, "GIT_CONFIG_NOSYSTEM": "1"})
        return True
    log(f"FAIL worktree remove {path}: {r.stderr.strip()[:200]}")
    return False


def worktree_items(cfg):
    out = []
    for root in cfg.get("worktree_roots", []):
        root = os.path.expanduser(root)
        if os.path.isdir(root):
            out += [os.path.join(root, d) for d in os.listdir(root)]
    return out


# ---------- modes ----------
def mode_task(cfg, key, dry):
    key = key.upper()
    freed = 0
    for path in scratch_items(cfg) + worktree_items(cfg):
        if task_key_of(cfg, path) != key:
            continue
        if in_use(path):
            log(f"BUSY {path} — files open, skipped")
            continue
        if path in worktree_items(cfg) and git_worktree_remove(path, dry):
            continue
        freed += remove(cfg, path, dry, f"leftover of {key}")
    log(f"task {key}: {'would free' if dry else 'freed'} {human(freed)}")


def mode_auto(cfg, dry):
    th = {"clean_gb": 20, "warn_gb": 12, "pause_gb": 8, "resume_gb": 20, **cfg.get("thresholds", {})}
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    free = free_gb(cfg)
    log(f"auto: free {free:.1f}GB (clean<{th['clean_gb']} warn<{th['warn_gb']} pause<{th['pause_gb']})")
    if free < th["clean_gb"]:
        keep_hours = cfg.get("unknown_task_keep_hours", 72)
        statuses = {}
        for path in scratch_items(cfg) + worktree_items(cfg):
            key = task_key_of(cfg, path)
            if not key:
                continue
            if key not in statuses:
                statuses[key] = task_status(cfg, key)
            st = statuses[key]
            old = time.time() - os.path.getmtime(path) > keep_hours * 3600 if os.path.lexists(path) else False
            if st in ("done", "cancelled") or (st is None and old):
                if in_use(path):
                    continue
                if path in worktree_items(cfg) and git_worktree_remove(path, dry):
                    continue
                remove(cfg, path, dry, f"{key} is {st or 'unknown+old'}")
        for pat in cfg.get("age_scratch_globs", []):
            hours = pat.get("older_than_hours", 72)
            for path in glob.glob(os.path.expanduser(pat["glob"])):
                if any(fnmatch.fnmatch(os.path.basename(path), x) for x in pat.get("exclude", [])):
                    continue
                if time.time() - os.path.getmtime(path) > hours * 3600 and not in_use(path):
                    remove(cfg, path, dry, f"older than {hours}h")
    free = free_gb(cfg)
    if free < th["warn_gb"]:
        safe_cleanup(cfg, dry)
        for cmd in cfg.get("cache_commands", []):
            log(f"{'DRY  ' if dry else 'RUN  '}{' '.join(cmd)}")
            if not dry:
                # launchd chạy với PATH tối giản → tìm lệnh ở cả các thư mục cài đặt thường gặp; lỗi một lệnh không được
                # chặn phần cảnh báo / tạm dừng agent phía sau.
                exe = shutil.which(cmd[0], path=os.pathsep.join([os.environ.get("PATH", ""), "/opt/homebrew/bin",
                                                                  "/usr/local/bin", os.path.expanduser("~/.local/bin")]))
                if not exe:
                    log(f"SKIP {cmd[0]}: không tìm thấy lệnh")
                    continue
                try:
                    subprocess.run([exe] + cmd[1:], capture_output=True, timeout=1800)
                except (OSError, subprocess.SubprocessError) as e:
                    log(f"FAIL {' '.join(cmd)}: {e}")
        free = free_gb(cfg)
        last = state.get("warned_at", 0)
        if time.time() - last > 6 * 3600 and not dry:
            notify(cfg, f"Ổ đĩa còn {free:.1f}GB", f"disk-cleanup: còn {free:.1f}GB trống trên {cfg.get('volume','/')}. "
                   "Chạy `disk_cleanup.py report` để xem mục lớn cần quyết định.")
            state["warned_at"] = time.time()
    agents = cfg.get("pause_agents", [])
    if state.get("paused"):
        # Board có thể đã resume tay → quên các agent không còn ở trạng thái paused, để lần sau vẫn dừng được.
        state["paused"] = [a for a in state["paused"] if agent_status(cfg, a) in ("paused", None)]
    if agents and free < th["pause_gb"] and not state.get("paused"):
        for a in agents:
            agent_ctl(cfg, a, "pause", dry)
        if not dry:
            state["paused"] = agents
            notify(cfg, f"Tạm dừng agent vì ổ còn {free:.1f}GB", f"disk-cleanup đã tạm dừng {len(agents)} agent; tự bật lại khi trống ≥ {th['resume_gb']}GB.")
    elif state.get("paused") and free >= th["resume_gb"]:
        for a in state["paused"]:
            agent_ctl(cfg, a, "resume", dry)
        if not dry:
            state["paused"] = []
    if not dry:
        os.makedirs(STATE_DIR, exist_ok=True)
        json.dump(state, open(STATE, "w"))
    log(f"auto: done, free {free_gb(cfg):.1f}GB")


def running_commands():
    try:
        return subprocess.run(["ps", "-Ao", "command="], capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return None


def safe_cleanup(cfg, dry):
    """Delete re-downloadable caches listed in `safe_cleanup` before resorting to pausing agents.
    Each entry: {"glob", "older_than_hours"?, "skip_if_running"?: [substr, may contain {name}]}. Paths must still be
    inside allow_roots; anything with open files is skipped."""
    procs = None
    for e in cfg.get("safe_cleanup", []):
        hours = e.get("older_than_hours", 0)
        for path in sorted(glob.glob(os.path.expanduser(e["glob"]))):
            name = os.path.basename(path)
            if hours and time.time() - os.path.getmtime(path) < hours * 3600:
                continue
            if e.get("skip_if_running"):
                procs = running_commands() if procs is None else procs
                if procs is None:
                    log(f"SKIP {path}: không đọc được danh sách tiến trình")
                    continue
                hit = next((p for p in e["skip_if_running"] if p.replace("{name}", name) in procs), None)
                if hit:
                    log(f"SKIP {path}: đang chạy {hit.replace('{name}', name)}")
                    continue
            if in_use(path):
                log(f"BUSY {path} — files open, skipped")
                continue
            remove(cfg, path, dry, "safe cache")


def agent_status(cfg, agent_id):
    if (cfg.get("task_tracker") or {}).get("kind") != "paperclip":
        return None
    try:
        return tracker_get(cfg, f"/agents/{agent_id}").get("status")
    except Exception:
        return None


def agent_ctl(cfg, agent_id, action, dry):
    if (cfg.get("task_tracker") or {}).get("kind") != "paperclip":
        return
    if dry:
        log(f"DRY  {action} agent {agent_id}")
        return
    try:
        tracker_send(cfg, "POST", f"/agents/{agent_id}/{action}", {})
        log(f"{action.upper()} agent {agent_id}")
    except Exception as e:
        log(f"FAIL {action} agent {agent_id}: {type(e).__name__}")


def notify(cfg, title, body):
    tr = cfg.get("task_tracker") or {}
    if tr.get("kind") != "paperclip" or not tr.get("notify", True):
        return
    # Một task cảnh báo duy nhất: nếu đã có task "💾 …" còn mở → đổi tiêu đề theo số mới + comment, không tạo task mới
    # (tránh danh sách task dài ra mỗi 6 giờ). Task đó đóng rồi thì lần sau mới tạo task mới.
    try:
        data = tracker_get(cfg, f"/companies/{tr['company_id']}/issues?limit=500")
        data = data.get("issues", data) if isinstance(data, dict) else data
        live = [i for i in data if i.get("title", "").startswith("💾 ") and i.get("status") not in ("done", "cancelled")]
        if live:
            iss = sorted(live, key=lambda i: i.get("createdAt", ""))[-1]
            tracker_send(cfg, "PATCH", f"/issues/{iss['id']}", {"title": f"💾 {title}"})
            tracker_send(cfg, "POST", f"/issues/{iss['id']}/comments", {"body": f"{time.strftime('%d/%m %H:%M')} — {body}"})
            return
        payload = {"title": f"💾 {title}", "description": body, "status": "todo", "priority": "high"}
        if tr.get("notify_project_id"):
            payload["projectId"] = tr["notify_project_id"]
        tracker_send(cfg, "POST", f"/companies/{tr['company_id']}/issues", payload)
    except Exception as e:
        log(f"notify failed: {type(e).__name__}")


def mode_report(cfg):
    print(f"Free on {cfg.get('volume', '/')}: {free_gb(cfg):.1f}GB\n")
    rows = []
    for label, p, note in KNOWN + [(x.get("label", x["path"]), x["path"], x.get("note", "")) for x in cfg.get("report_extra", [])]:
        path = os.path.expanduser(p)
        if os.path.exists(path):
            rows.append((size_of(path), label, path, note))
    leftovers = scratch_items(cfg) + worktree_items(cfg)
    rows.append((sum(size_of(p) for p in leftovers), f"Task leftovers ({len(leftovers)} items)", "task_scratch_globs + worktree_roots",
                 "`task <KEY>` / `auto` clean finished tasks"))
    for n, label, path, note in sorted(rows, reverse=True):
        print(f"{human(n):>9}  {label:<32} {note}")
    print(f"\nSwap: {subprocess.run(['sysctl', '-n', 'vm.swapusage'], capture_output=True, text=True).stdout.strip() if sys.platform == 'darwin' else 'n/a'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["report", "task", "auto"])
    ap.add_argument("key", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    CFG_CACHE.update(cfg)
    if a.mode == "report":
        mode_report(cfg)
    elif a.mode == "task":
        if not a.key or not SAFE_KEY.match(a.key):
            sys.exit("task mode needs a task key like ABC-52 (letters-digits)")
        mode_task(cfg, a.key, a.dry_run)
    else:
        mode_auto(cfg, a.dry_run)


if __name__ == "__main__":
    main()
