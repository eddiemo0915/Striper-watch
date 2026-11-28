#!/bin/bash
# Pulls the latest approved scanner code from GitHub main into the folder this script runs from
# (the project folder the scheduled scanner uses). Merged pull requests go live on the next scan.
# Private files (keys/, ntfy topics, pushover.json, social/ caches) are never touched.
# Only copies if every script compiles and cams.json is valid; otherwise keeps the current code.
DEST="$(cd "$(dirname "$0")" && pwd)"; T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
if [ "${1:-}" = "published" ]; then [ -f "$DEST/dashboard.html" ] && sha256sum "$DEST/dashboard.html" | cut -c1-64 > "$DEST/dashboard-published.sha"; echo "dashboard recorded as published"; exit 0; fi
git clone -q --depth 1 -b main https://github.com/eddiemo0915/Striper-watch.git "$T/r" 2>/dev/null || { echo "sync skipped: clone failed"; exit 0; }
S="$T/r/scanner"
for f in "$S"/*.py; do python3 -m py_compile "$f" 2>/dev/null || { echo "sync skipped: $(basename "$f") does not compile"; exit 0; }; done
for f in "$S"/*.js; do node --check "$f" 2>/dev/null || { echo "sync skipped: $(basename "$f") has a syntax error"; exit 0; }; done
python3 -c "import json,sys;c=json.load(open(sys.argv[1]));assert isinstance(c,list) and len(c)>50 and all('id' in x for x in c)" "$S/cams.json" 2>/dev/null || { echo "sync skipped: cams.json invalid"; exit 0; }
CH=""
for f in "$S"/*; do b=$(basename "$f"); [ -f "$f" ] || continue
  if ! cmp -s "$f" "$DEST/$b"; then cp "$f" "$DEST/.$b.new" && mv -f "$DEST/.$b.new" "$DEST/$b"; CH="$CH $b"; fi; done  # mv, so a running copy of this script is never overwritten in place
echo "sync ok:${CH:- no changes} ($(git -C "$T/r" log -1 --format=%h))"
# Eddie's Claude dashboard: when an approved (merged) change to dashboard/striper-watch.html is newer than what the
# dashboard runs, stage it as dashboard.html and say so; the scanner run (RUN.md step 3) republishes the artifact.
# "bash sync.sh published" records the staged copy as published.
D="$T/r/dashboard/striper-watch.html"
if [ -f "$D" ]; then
  H=$(sha256sum "$D" | cut -c1-64)
  if [ "$H" != "$(cat "$DEST/dashboard-published.sha" 2>/dev/null)" ]; then
    python3 - "$D" "$T/js" <<'PY' && { cp "$D" "$DEST/dashboard.html"; echo "DASHBOARD UPDATE READY: approved changes $(git -C "$T/r" log -1 --format=%h -- dashboard/striper-watch.html) $(git -C "$T/r" log -1 --format=%s -- dashboard/striper-watch.html | cut -c1-80)"; } || echo "dashboard update skipped: its script has a syntax error"
import re,sys,subprocess
h=open(sys.argv[1]).read()
assert '<title>' in h and len(h)>20000
for i,js in enumerate(re.findall(r"<script>(.*?)</script>",h,re.S)):
    open(sys.argv[2]+str(i)+".js","w").write(js)
    assert subprocess.run(["node","--check",sys.argv[2]+str(i)+".js"],capture_output=True).returncode==0
PY
  fi
fi
