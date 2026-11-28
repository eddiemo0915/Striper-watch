# Folds scan-log entries posted to the public ntfy relay topic into scanlog.json (newest first, last 300).
import json, sys, urllib.request
topic, path = sys.argv[1], sys.argv[2]
try: items = json.load(open(path))["items"]
except Exception: items = []
raw = urllib.request.urlopen(f"https://ntfy.sh/{topic}/json?poll=1&since=24h", timeout=30).read().decode()
seen = {x.get("at") for x in items}
for line in raw.splitlines():
    try:
        m = json.loads(line)
        if m.get("event") != "message": continue
        e = json.loads(m["message"])
        if not isinstance(e, dict) or not isinstance(e.get("at"), str) or e["at"] in seen: continue
        e = {k: e[k] for k in ("at","zone","scanned","total","summary","note","top","anglers","boats","notScanned") if k in e}
        if isinstance(e.get("top"), list):
            e["top"] = [{k: c.get(k) for k in ("id","name","s","n","url")} for c in e["top"][:3] if isinstance(c, dict)]
        items.append(e); seen.add(e["at"])
    except Exception: pass
items.sort(key=lambda x: x.get("at",""), reverse=True)
json.dump({"items": items[:300]}, open(path, "w"), separators=(",", ":"))

# Optional 3rd arg: path of feed.json. Folds the newest "feed" attachment (public dashboard data) into it.
if len(sys.argv) > 3:
    fpath = sys.argv[3]
    try: cur = json.load(open(fpath)).get("at") or ""
    except Exception: cur = ""
    best = None
    for line in raw.splitlines():
        try:
            m = json.loads(line)
            if m.get("event") == "message" and m.get("title") == "feed" and (m.get("attachment") or {}).get("url", "").startswith("https://ntfy.sh/file/"):
                if best is None or m["time"] > best["time"]: best = m
        except Exception: pass
    if best:
        try:
            f = json.loads(urllib.request.urlopen(best["attachment"]["url"], timeout=30).read().decode())
            keep = {k: f.get(k) for k in ("at", "zone", "total", "next", "scores", "offline", "skipCounts", "social")}
            if isinstance(keep["at"], str) and keep["at"] > cur and isinstance(keep["scores"], dict):
                json.dump(keep, open(fpath, "w"), separators=(",", ":"))
        except Exception as ex: print("feed fold failed:", ex)
