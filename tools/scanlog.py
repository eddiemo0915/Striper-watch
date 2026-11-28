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
