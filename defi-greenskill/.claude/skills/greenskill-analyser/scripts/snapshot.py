#!/usr/bin/env python3
"""GreenSkill snapshot: back up files before an optimisation attempt, restore ONLY those files on rejection.

Does not use git stash/reset/checkout, so the developer's other uncommitted work is never touched.
Refuses to restore a file that changed after the attempt was applied by someone else (hash check),
unless --force is given.

  python snapshot.py save    --attempt 1 src/orders.py src/util.py   # before editing
  python snapshot.py applied --attempt 1                             # after editing (records new hashes)
  python snapshot.py restore --attempt 1                             # candidate rejected -> put originals back
  python snapshot.py list
State lives in .greenskill/snapshots/<attempt>/ under the current directory (override with --root).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["save", "applied", "restore", "list"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--attempt", default="1")
    ap.add_argument("--root", default=".", help="project root (default: current directory)")
    ap.add_argument("--force", action="store_true", help="restore even if files changed after the attempt")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    base = root / ".greenskill" / "snapshots"
    snap = base / str(a.attempt)
    manifest_path = snap / "manifest.json"

    if a.action == "list":
        for m in sorted(base.glob("*/manifest.json")):
            d = json.loads(m.read_text(encoding="utf-8"))
            print(f"attempt {m.parent.name}: {len(d['files'])} file(s), saved {d['saved_at']}, state {d['state']}")
        return 0

    if a.action == "save":
        if not a.files:
            ap.error("save needs the files the attempt will modify")
        if manifest_path.exists():
            ap.error(f"attempt {a.attempt} already exists; pick another --attempt id")
        snap.mkdir(parents=True)
        files = {}
        for f in a.files:
            src = (root / f).resolve()
            rel = src.relative_to(root).as_posix()
            entry = {"existed": src.exists(), "original_sha256": sha(src)}
            if src.exists():
                dst = snap / "files" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            files[rel] = entry
        manifest_path.write_text(json.dumps({"saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "state": "saved",
                                             "files": files}, indent=2), encoding="utf-8")
        print(f"saved {len(files)} file(s) for attempt {a.attempt}")
        return 0

    if not manifest_path.exists():
        ap.error(f"no snapshot for attempt {a.attempt}")
    man = json.loads(manifest_path.read_text(encoding="utf-8"))

    if a.action == "applied":
        for rel, e in man["files"].items():
            e["applied_sha256"] = sha(root / rel)
        man["state"] = "applied"
        manifest_path.write_text(json.dumps(man, indent=2), encoding="utf-8")
        changed = [r for r, e in man["files"].items() if e["applied_sha256"] != e["original_sha256"]]
        print(f"attempt {a.attempt}: {len(changed)} file(s) modified: {', '.join(changed) or 'none'}")
        return 0

    # restore
    conflicts = []
    for rel, e in man["files"].items():
        current = sha(root / rel)
        expected = e.get("applied_sha256", current)
        if current != expected:
            conflicts.append(rel)
    if conflicts and not a.force:
        print("refusing to restore: these files changed after the attempt was applied (someone else's edits?): "
              + ", ".join(conflicts) + "\nre-run with --force to overwrite them anyway", file=sys.stderr)
        return 3
    for rel, e in man["files"].items():
        target = root / rel
        if e["existed"]:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(snap / "files" / rel, target)
        elif target.exists():
            target.unlink()  # file was created by the attempt
        if sha(target) != e["original_sha256"]:
            print(f"ERROR: {rel} could not be restored exactly", file=sys.stderr)
            return 4
    man["state"] = "restored"
    manifest_path.write_text(json.dumps(man, indent=2), encoding="utf-8")
    print(f"restored {len(man['files'])} file(s) of attempt {a.attempt} to their original content (hash-verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
