#!/usr/bin/env python3
# Usage: python3 pubfeed.py <dir holding scan.json and social.json>
# Publishes a PUBLIC, read-only copy of the latest scan (bird scores, notes, report points, offline cams)
# and kept social reports, so the public wall can show the dashboard to friends without Claude.
# Tries git (feed.json on the "log" branch); if this session cannot push, uploads the file to the public
# ntfy relay topic as an attachment, and the scanlog GitHub Action folds it into log/feed.json.
# Never include keys, emails, phone numbers, notify settings or private asset ids.
import json, sys, os, re, subprocess, tempfile
URL = "https://github.com/eddiemo0915/Striper-watch.git"
HERE = os.path.dirname(os.path.realpath(__file__))
src = sys.argv[1]
def load(n):
    try:
        d = json.load(open(os.path.join(src, n)))
        return d.get("data", d) if isinstance(d, dict) else {}
    except Exception: return {}
scan, soc = load("scan.json"), load("social.json")
S = {}
for cid, v in (scan.get("scores") or {}).items():
    if isinstance(v, dict):
        S[cid] = {k: v[k] for k in ("s", "n", "a", "b", "bp", "bn", "r", "rn") if k in v}
skip = {}
for r in (scan.get("skip") or {}).values():
    skip[r] = skip.get(r, 0) + 1
items = []
for x in (soc.get("items") or [])[:40]:
    if not isinstance(x, dict): continue
    y = {k: x.get(k) for k in ("id", "src", "author", "at", "text", "place", "cams", "kind", "conf", "why")}
    for k in ("url", "img"):
        if isinstance(x.get(k), str) and x[k].startswith("https://"): y[k] = x[k]
    items.append(y)
feed = {"at": scan.get("at"), "zone": scan.get("zone"), "total": scan.get("total"), "next": scan.get("next"),
        "scores": S, "offline": scan.get("offline") or [], "skipCounts": skip,
        "social": {"at": soc.get("at"), "items": items, "ran": soc.get("ran")}}
txt = json.dumps(feed, separators=(",", ":"))
if re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|\b\d{10}\b|apikey|api_key|bearer", txt, re.I):
    print("refused: feed looks like it holds private info"); sys.exit(1)
d = tempfile.mkdtemp(prefix="swfeed")
def g(*a): return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True)
ok = False
r = subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", "log", URL, d], capture_output=True, text=True)
if r.returncode == 0:
    open(os.path.join(d, "feed.json"), "w").write(txt)
    g("add", "feed.json")
    g("-c", "user.name=striper-watch-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", "Feed " + str(feed["at"]))
    ok = g("push", "-q", "origin", "log").returncode == 0
subprocess.run(["rm", "-rf", d])
if ok: print("ok"); sys.exit(0)
t = open(os.path.join(HERE, "ntfy-log-topic.txt")).read().strip()
r = subprocess.run(["curl", "-s", "-m", "30", "-o", "/dev/null", "-w", "%{http_code}", "-T", "-", "-H", "Title: feed",
                    "-H", "Filename: feed.json", "https://ntfy.sh/" + t], input=txt, capture_output=True, text=True)
print("ok (relay)" if r.stdout.strip() == "200" else "failed: relay " + r.stdout)
