#!/usr/bin/env python3
# Striper Watch for friends: the bird scanner that runs on YOUR OWN copy (fork) of the project,
# on GitHub Actions, with YOUR OWN AI key and YOUR OWN alert topic. It never uses Eddie's keys or topics.
#
#   python3 scanner/friendscan.py gate     -> prints "run" or "skip: <why>" from myscan/settings.json
#   python3 scanner/friendscan.py scan OUT -> captures the cams (scan.py), asks your AI to score each cam,
#                                             writes OUT/feed.json, OUT/scanlog.json, OUT/state.json, sends alerts
#
# Secrets it reads (set them in your fork: Settings > Secrets and variables > Actions):
#   ANTHROPIC_API_KEY or OPENAI_API_KEY (whichever "provider" you picked), NTFY_TOPIC (your private alert topic),
#   optional PUSHOVER_TOKEN + PUSHOVER_USER. They are never printed or written to any file.
import base64, json, os, re, subprocess, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DEFAULTS = {"running": False, "intervalMin": 30, "until": "", "zone": "north", "provider": "anthropic", "model": "",
            "blitzAt": 7, "pushEveryScan": True, "startHourET": 6, "endHourET": 17, "maxCams": 60}
MODELS = {"anthropic": "claude-sonnet-5-5", "openai": "gpt-4.1"}


def settings():
    s = dict(DEFAULTS)
    try: s.update(json.load(open(os.path.join(ROOT, "myscan", "settings.json"))))
    except Exception as e: print("note: could not read myscan/settings.json (%s), using defaults" % e, file=sys.stderr)
    return s


def now(): return datetime.now(timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def et(t):  # US Eastern without needing tz data: EDT from 2nd Sun of March to 1st Sun of November
    y = t.year
    a = datetime(y, 3, 8 + (6 - datetime(y, 3, 8).weekday()) % 7, 7, tzinfo=timezone.utc)
    b = datetime(y, 11, 1 + (6 - datetime(y, 11, 1).weekday()) % 7, 6, tzinfo=timezone.utc)
    return t + timedelta(hours=-4 if a <= t < b else -5)
def parse(s):
    try: return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception: return None


def gate():
    s, t = settings(), now()
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch": return "run"
    if not s.get("running"): return "skip: scanning is off (running is false in myscan/settings.json)"
    u = parse(s.get("until")) if s.get("until") else None
    if u and t > u: return "skip: the stop time in settings has passed"
    h = et(t).hour
    if not (int(s.get("startHourET", 6)) <= h < int(s.get("endHourET", 17))): return "skip: outside your scan hours"
    try: last = parse(json.load(open(sys.argv[2] if len(sys.argv) > 2 else "log/state.json")).get("at"))
    except Exception: last = None
    if last and (t - last).total_seconds() < max(15, int(s.get("intervalMin", 30))) * 60 - 120:
        return "skip: last scan was less than %s minutes ago" % s.get("intervalMin")
    return "run"


PROMPT = """You are scoring one live beach, inlet or bay camera for striped bass "blitz" signs for a surf fisherman.
The pictures are frames from the same camera about 2.5 seconds apart (camera: %s). Look carefully at full size:
scan the water from the wash out to the horizon and the sky just above it. Birds are small dark or white specks
or short dashes, often strung along the horizon or clustered over one patch of water; whitewater streaks and sun
glitter are not birds. Birds that move between frames are real. Only count birds over or on the water.
Score 0-10: 0 no birds over water. 1-2 one to five scattered birds. 3-4 six to fifteen loose. 5-6 more than fifteen
spread along one area, or a smaller group clearly working one spot. 7-8 a dense flock working one patch. 9-10 a dense
flock diving close to the beach. Birds within casting range of the beach rank higher than birds far out, but many
birds far out still count. Count people fishing (holding or tending rods, rods in sand spikes), not surfers or walkers.
If an angler is clearly fighting or holding a fish (rod bent hard in more than one frame, fish on the sand), that is
FISH ON: score at least 8 and set "f": true. Count boats on the water (not docked): "b" fishing boats, "bp" party or
charter boats among them, "bn" a short boat note (sitting or moving, which way). If the picture is black, frozen or
unusable, score 0 with note "no usable picture".
Answer with ONLY one JSON object, no other text:
{"s": score, "c": approximate bird count, "n": "note of at most 12 words starting with the count and distance",
 "a": anglers, "b": boats, "bp": party boats, "bn": "boat note or empty", "f": false, "confirmed": true if birds show in more than one frame}"""


def shrink(path):
    o = path + ".ai.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", "scale='min(1568,iw)':-2", "-q:v", "4", o], capture_output=True)
    return open(o if os.path.exists(o) else path, "rb").read()


def post(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    for k in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and k < 2: time.sleep(8 * (k + 1)); continue
            raise RuntimeError("AI service answered %s" % e.code)
    raise RuntimeError("AI service did not answer")


def ask(provider, model, name, frames):
    imgs = [base64.b64encode(shrink(f)).decode() for f in frames[:3]]
    text = PROMPT % name
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY") or ""
        if not key: raise RuntimeError("OPENAI_API_KEY secret is missing")
        content = [{"type": "text", "text": text}] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b, "detail": "high"}} for b in imgs]
        r = post("https://api.openai.com/v1/chat/completions", {"model": model, "max_completion_tokens": 400, "messages": [{"role": "user", "content": content}]},
                 {"authorization": "Bearer " + key})
        out = r["choices"][0]["message"]["content"]
    else:
        key = os.environ.get("ANTHROPIC_API_KEY") or ""
        if not key: raise RuntimeError("ANTHROPIC_API_KEY secret is missing")
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in imgs] + [{"type": "text", "text": text}]
        r = post("https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": 300, "messages": [{"role": "user", "content": content}]},
                 {"x-api-key": key, "anthropic-version": "2023-06-01"})
        out = "".join(x.get("text", "") for x in r.get("content", []))
    m = re.search(r"\{.*\}", out, re.S)
    v = json.loads(m.group(0)) if m else {}
    def num(k, hi=10**6):
        try: return max(0, min(hi, int(round(float(v.get(k) or 0)))))
        except Exception: return 0
    sc = {"s": num("s", 10), "c": num("c"), "n": str(v.get("n") or "")[:90], "a": num("a")}
    if num("b"): sc["b"] = num("b")
    if num("bp"): sc["bp"] = num("bp")
    if v.get("bn"): sc["bn"] = str(v["bn"])[:90]
    if v.get("f") is True: sc["f"] = True; sc["s"] = max(8, sc["s"])
    sc["_ok"] = v.get("confirmed") is True
    return sc


def ntfy(topic, title, msg, prio=None, click=None, actions=None, delay=None):
    h = {"Title": title}
    if prio: h["Priority"] = prio; h["Tags"] = "rotating_light"
    if click: h["Click"] = click
    if actions: h["Actions"] = actions
    if delay: h["Delay"] = delay
    try: urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/" + topic, data=msg.encode(), headers=h), timeout=15).read()
    except Exception as e: print("alert not sent: %s" % type(e).__name__)


def clean(t): return re.sub(r"[,;\"']", " ", t)[:110]


def scan(outdir):
    s, t = settings(), now()
    provider = "openai" if str(s.get("provider")).lower() == "openai" else "anthropic"
    model = s.get("model") or MODELS[provider]
    zone = str(s.get("zone") or "north")
    if os.environ.get("ZONE_OVERRIDE"): zone = os.environ["ZONE_OVERRIDE"]
    os.makedirs(outdir, exist_ok=True)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scanner", "scan.py"), zone], capture_output=True, text=True, timeout=900)
    cap = json.loads(r.stdout.strip().splitlines()[-1])
    cams = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "scanner", "cams.json")))}
    ids = list(cap["images"])[: int(s.get("maxCams", 60))]
    scores, errs = {}, []
    def one(cid):
        try: return cid, ask(provider, model, cams.get(cid, {}).get("name", cid), cap["images"][cid])
        except Exception as e: errs.append(str(e)); return cid, None
    with ThreadPoolExecutor(4) as ex:
        for cid, sc in ex.map(one, ids):
            if sc: scores[cid] = sc
    skip = dict(cap["skip"])
    for cid in ids:
        if cid not in scores: skip[cid] = "AI could not score it this run"
    counts = {}
    for v in skip.values():
        k = "camera down" if v.startswith("camera down") else v; counts[k] = counts.get(k, 0) + 1
    name = lambda cid: cams.get(cid, {}).get("name", cid)
    url = lambda cid: cams.get(cid, {}).get("url", "")
    rank = sorted(scores, key=lambda c: (-scores[c]["s"], -scores[c]["c"], -scores[c]["a"]))
    top = [{"id": c, "name": name(c), "s": scores[c]["s"], "n": scores[c]["n"], "url": url(c)} for c in rank[:3]]
    anglers = sum(v["a"] for v in scores.values()); boats = sum(v.get("b", 0) for v in scores.values())
    tm = et(t).strftime("%I:%M%p").lstrip("0")
    fish = [c for c in rank if scores[c].get("f")]
    best = [c for c in rank if scores[c]["s"] > 0][:3]
    parts = [tm]
    if fish: parts.append("FISH ON: " + name(fish[0]))
    parts.append(("BIRDS: " + ", ".join("%s %d/10" % (name(c), scores[c]["s"]) for c in best)) if best and scores[best[0]]["s"] >= 3
                 else "quiet" + (", best %s %d/10" % (name(best[0]), scores[best[0]]["s"]) if best else ""))
    if anglers: parts.append("Anglers: %d" % anglers)
    if boats: parts.append("Boats: %d" % boats)
    parts.append("Scanned %d of %d" % (len(scores), cap["total"]))
    summary = ". ".join(parts)[:200]
    if errs and not scores: summary = tm + ". Scan failed: " + errs[0][:120]
    pub = {c: {k: v for k, v in sc.items() if not k.startswith("_")} for c, sc in scores.items()}
    nxt = iso(t + timedelta(minutes=max(15, int(s.get("intervalMin", 30))))) if s.get("running") else None
    feed = {"at": iso(t), "zone": zone, "total": cap["total"], "next": nxt, "scores": pub, "offline": cap["offline"],
            "skipCounts": counts, "social": {"at": None, "items": [], "ran": False}}
    entry = {"at": iso(t), "zone": zone, "scanned": len(scores), "total": cap["total"], "summary": summary, "top": top,
             "anglers": anglers, "boats": boats, "notScanned": counts}
    try: items = json.load(open(os.path.join(outdir, "scanlog.json"))).get("items", [])
    except Exception: items = []
    for f, d in (("feed.json", feed), ("scanlog.json", {"items": [entry] + items[:299]}),
                 ("state.json", {"at": iso(t), "msg": summary[:140], "model": model})):
        txt = json.dumps(d, separators=(",", ":"))
        if re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|sk-[A-Za-z0-9]{8}|sk-ant-", txt): print("refused to write %s: looks like private info" % f); continue
        open(os.path.join(outdir, f), "w").write(txt)
    print(summary)
    if errs: print("AI errors this run: %d (first: %s)" % (len(errs), errs[0][:160]))
    topic = (os.environ.get("NTFY_TOPIC") or "").strip()
    if not topic: print("no NTFY_TOPIC secret, so no phone alerts were sent"); return
    links = "; ".join("view, %s, %s" % (clean(x["name"])[:30], x["url"]) for x in top if x["url"].startswith("https://"))
    T = int(s.get("blitzAt", 7))
    hot = [c for c in rank if scores[c].get("f") or (scores[c]["s"] >= T and scores[c]["_ok"])]
    if hot:
        c = hot[0]; title = ("FISH ON " if scores[c].get("f") else "BLITZ ") + clean(name(c)) + " %d/10" % scores[c]["s"]
        for d in (0, 30, 60, 90, 120, 150):
            ntfy(topic, title, clean(scores[c]["n"]) or "birds working", "urgent", url(c) or None, links or None, "%ds" % d if d else None)
        pt, pu = os.environ.get("PUSHOVER_TOKEN"), os.environ.get("PUSHOVER_USER")
        if pt and pu:
            data = urllib.parse.urlencode({"token": pt, "user": pu, "priority": 2, "retry": 30, "expire": 600, "sound": "siren",
                                           "title": title, "message": clean(scores[c]["n"]) or "birds working"}).encode()
            try: urllib.request.urlopen("https://api.pushover.net/1/messages.json", data=data, timeout=15).read()
            except Exception as e: print("pushover not sent: %s" % type(e).__name__)
    elif s.get("pushEveryScan", True):
        ntfy(topic, "Striper Watch", summary, None, top[0]["url"] if top and top[0]["url"].startswith("https://") else None, links or None)


if __name__ == "__main__":
    import urllib.parse
    if len(sys.argv) > 1 and sys.argv[1] == "gate": print(gate())
    elif len(sys.argv) > 2 and sys.argv[1] == "scan": scan(sys.argv[2])
    else: print(__doc__ or "usage: friendscan.py gate|scan OUTDIR")
