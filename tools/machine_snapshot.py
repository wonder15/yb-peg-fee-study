#!/usr/bin/env python3
"""Snapshot machine state outside this project and diff two snapshots.

Usage (run with Apple's system Python; it writes no bytecode and imports no site packages):
    /usr/bin/python3 -B -I tools/machine_snapshot.py take NAME
    /usr/bin/python3 -B -I tools/machine_snapshot.py diff BEFORE AFTER

A snapshot records, for every entry under the watched roots: type, size, mode, mtime, owner and symlink target, plus a
SHA-256 for regular files in the hashed roots. It also records the OS, compiler and Python versions, the global git
config and the shell profiles. Snapshots are written to .snapshots/NAME.json.gz inside the project.
"""
import gzip
import hashlib
import json
import os
import platform
import stat
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP_DIR = os.path.join(ROOT, ".snapshots")
HOME = os.path.expanduser("~")

# (path, hash file contents?) Hashed roots are the ones that matter for the user's bit-reproducible project.
WATCHED = [
    ("/Library/Frameworks/Python.framework", True),
    ("/opt/homebrew", True),
    ("/usr/local", False),
    ("/Library/Developer/CommandLineTools", False),
    (os.path.join(HOME, ".local"), True),
    (os.path.join(HOME, ".cache"), True),
    (os.path.join(HOME, ".config"), True),
    (os.path.join(HOME, ".homebrew"), True),
    (os.path.join(HOME, ".cmake"), True),
    (os.path.join(HOME, ".matplotlib"), True),
    (os.path.join(HOME, ".npm"), False),
    (os.path.join(HOME, "Library/Caches/pip"), True),
    (os.path.join(HOME, "Library/Caches/Homebrew"), True),
    (os.path.join(HOME, "Library/Caches/com.apple.python"), True),
    (os.path.join(HOME, "Library/Caches/clang"), True),
    (os.path.join(HOME, "Library/Python"), True),
]
FILES = [os.path.join(HOME, f) for f in (".zshrc", ".zprofile", ".zshenv", ".bash_profile", ".profile", ".bashrc",
                                         ".gitconfig", ".python_history", ".condarc", ".pydistutils.cfg")]
FILES += ["/etc/paths", "/etc/zshrc", "/etc/zprofile", "/etc/gitconfig"]
COMMANDS = {
    "sw_vers": ["/usr/bin/sw_vers"],
    "uname": ["/usr/bin/uname", "-a"],
    "clang": ["/usr/bin/clang++", "--version"],
    "xcode_select": ["/usr/bin/xcode-select", "-p"],
    "python3.14": ["/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14", "-I", "-B", "-c",
                   "import sys,sysconfig;print(sys.version);print(sysconfig.get_platform())"],
    "git_global_config": ["/usr/bin/git", "config", "--global", "--list", "--show-origin"],
    "pkgutil_clt": ["/usr/sbin/pkgutil", "--pkg-info=com.apple.pkg.CLTools_Executables"],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def entry(path, do_hash):
    st = os.lstat(path)
    m = st.st_mode
    e = {"t": "l" if stat.S_ISLNK(m) else "d" if stat.S_ISDIR(m) else "f" if stat.S_ISREG(m) else "o",
         "m": stat.S_IMODE(m), "u": st.st_uid, "g": st.st_gid, "s": st.st_size if not stat.S_ISDIR(m) else 0,
         "mt": round(st.st_mtime, 3)}
    if e["t"] == "l":
        e["l"] = os.readlink(path)
    elif e["t"] == "f" and do_hash:
        try:
            e["h"] = sha256(path)
        except OSError as err:
            e["h"] = "unreadable:" + type(err).__name__
    return e


def walk(root, do_hash):
    out, errors = {}, 0
    if not os.path.lexists(root):
        return out, errors
    out[root] = entry(root, do_hash)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=lambda _: None):
        for name in dirnames + filenames:
            p = os.path.join(dirpath, name)
            try:
                out[p] = entry(p, do_hash)
            except OSError:
                errors += 1
    return out, errors


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={"PATH": "/usr/bin:/bin"})
        return {"rc": r.returncode, "out": r.stdout, "err": r.stderr}
    except Exception as err:  # noqa: BLE001 - recorded, not fatal
        return {"rc": None, "out": "", "err": repr(err)}


def take(name):
    t0 = time.time()
    snap = {"name": name, "taken": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "host": platform.node(),
            "commands": {k: run(v) for k, v in COMMANDS.items()}, "files": {}, "roots": {}}
    for f in FILES:
        snap["files"][f] = entry(f, True) if os.path.lexists(f) else None
    for root, do_hash in WATCHED:
        entries, errors = walk(root, do_hash)
        snap["roots"][root] = {"hashed": do_hash, "errors": errors, "entries": entries}
        print(f"  {len(entries):>8} entries  hash={'yes' if do_hash else 'no ':3}  {root}", flush=True)
    os.makedirs(SNAP_DIR, exist_ok=True)
    path = os.path.join(SNAP_DIR, f"{name}.json.gz")
    with gzip.open(path, "wt") as f:
        json.dump(snap, f)
    n = sum(len(r["entries"]) for r in snap["roots"].values())
    print(f"snapshot {name}: {n} entries in {time.time() - t0:.0f} s -> {path}")


def load(name):
    with gzip.open(os.path.join(SNAP_DIR, f"{name}.json.gz"), "rt") as f:
        return json.load(f)


def show(label, items, ea, eb):
    for p in items[:40]:
        detail = ""
        if label == "~":
            keys = [k for k in set(ea[p]) | set(eb[p]) if ea[p].get(k) != eb[p].get(k)]
            detail = "  (" + ", ".join(sorted(keys)) + ")"
        print(f"      {label} {p}{detail}")
    if len(items) > 40:
        print(f"      ... {len(items) - 40} more {label}")


def diff(a_name, b_name):
    a, b = load(a_name), load(b_name)
    print(f"diff {a_name} ({a['taken']}) -> {b_name} ({b['taken']})")
    changes = 0
    for k in sorted(set(a["commands"]) | set(b["commands"])):
        ca, cb = a["commands"].get(k), b["commands"].get(k)
        if ca != cb:
            changes += 1
            print(f"[command output changed] {k}\n  before: {ca}\n  after:  {cb}")
    for f in sorted(set(a["files"]) | set(b["files"])):
        if a["files"].get(f) != b["files"].get(f):
            changes += 1
            print(f"[file] {f}\n  before: {a['files'].get(f)}\n  after:  {b['files'].get(f)}")
    for root in sorted(set(a["roots"]) | set(b["roots"])):
        ea = a["roots"].get(root, {}).get("entries", {})
        eb = b["roots"].get(root, {}).get("entries", {})
        added, removed = sorted(set(eb) - set(ea)), sorted(set(ea) - set(eb))
        modified = sorted(p for p in set(ea) & set(eb) if ea[p] != eb[p])
        content = [p for p in modified if ea[p].get("h") != eb[p].get("h") or ea[p].get("s") != eb[p].get("s")]
        n = len(added) + len(removed) + len(modified)
        changes += n
        status = "UNCHANGED" if n == 0 else (f"{len(added)} added, {len(removed)} removed, "
                                             f"{len(modified)} modified ({len(content)} content)")
        print(f"{status:>60}  {root}")
        show("+", added, ea, eb)
        show("-", removed, ea, eb)
        show("~", modified, ea, eb)
    print("RESULT:", "no changes outside the project" if changes == 0 else f"{changes} change(s) outside the project")
    return 0 if changes == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "take":
        take(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "diff":
        sys.exit(diff(sys.argv[2], sys.argv[3]))
    else:
        sys.exit(__doc__)

