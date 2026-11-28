#!/bin/bash
# Pulls the latest approved scanner code from GitHub main into the folder this script runs from
# (the project folder the scheduled scanner uses). Merged pull requests go live on the next scan.
# Private files (keys/, ntfy topics, pushover.json, social/ caches) are never touched.
# Only copies if every script compiles and cams.json is valid; otherwise keeps the current code.
DEST="$(cd "$(dirname "$0")" && pwd)"; T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
git clone -q --depth 1 -b main https://github.com/eddiemo0915/Striper-watch.git "$T/r" 2>/dev/null || { echo "sync skipped: clone failed"; exit 0; }
S="$T/r/scanner"
for f in "$S"/*.py; do python3 -m py_compile "$f" 2>/dev/null || { echo "sync skipped: $(basename "$f") does not compile"; exit 0; }; done
for f in "$S"/*.js; do node --check "$f" 2>/dev/null || { echo "sync skipped: $(basename "$f") has a syntax error"; exit 0; }; done
python3 -c "import json,sys;c=json.load(open(sys.argv[1]));assert isinstance(c,list) and len(c)>50 and all('id' in x for x in c)" "$S/cams.json" 2>/dev/null || { echo "sync skipped: cams.json invalid"; exit 0; }
CH=""
for f in "$S"/*; do b=$(basename "$f"); [ -f "$f" ] || continue
  if ! cmp -s "$f" "$DEST/$b"; then cp "$f" "$DEST/$b"; CH="$CH $b"; fi; done
echo "sync ok:${CH:- no changes} ($(git -C "$T/r" log -1 --format=%h))"
