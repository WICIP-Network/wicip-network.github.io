#!/usr/bin/env python3
"""Copy WICIP session data and slides from this site into the personal site.

The WICIP site is the source copy. Each month, edit the session here, then run

    python3 scripts/sync_personal_site.py

to bring elisadamico.github.io up to date. It copies only:

  src/_data/wicipSessions.json, src/_data/wicipTranscripts.json
  src/assets/files/wicip/*.pdf

Link-preview images are not copied, since the ones here name wicipnetwork.org.
The script never commits. Review with `git -C ~/Developer/elisadamico.github.io diff --stat`,
then mark the meeting `done: true` in src/wicip.md there before committing.
"""
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PERSONAL = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "Developer/elisadamico.github.io"

PAIRS = [
    ("src/_data/wicipSessions.json", "src/_data/wicipSessions.json"),
    ("src/_data/wicipTranscripts.json", "src/_data/wicipTranscripts.json"),
]
PAIRS += [
    (f"src/assets/files/wicip/{p.name}", f"src/assets/files/wicip/{p.name}")
    for p in sorted((HERE / "src/assets/files/wicip").glob("*.pdf"))
]

if not (PERSONAL / "src/_data").is_dir():
    sys.exit(f"Personal site not found at {PERSONAL}")

changed = []
for src_rel, dst_rel in PAIRS:
    src, dst = HERE / src_rel, PERSONAL / dst_rel
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    changed.append(dst_rel)

if not changed:
    print("Personal site already up to date.")
else:
    print(f"Updated {len(changed)} file(s) in {PERSONAL}:")
    for c in changed:
        print("  ", c)
    subprocess.run(["git", "-C", str(PERSONAL), "status", "--short"])
    print("\nRemember: set done: true for the meeting in src/wicip.md, then commit and push.")
