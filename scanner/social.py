# Striper Watch social reports fetcher. Usage: python3 social.py [--force] [--hours N]
# Pulls recent public posts about NJ shore striped bass from every source that has a key, filters them hard
# (fresh, NJ place named, real fish or blitz talk, not a repost or an ad), and prints JSON:
#   {at, ran:[sources], skipped:{source:reason}, cost_est_usd, candidates:[...], rejected_counts:{reason:n}}
# Each candidate: {id, src, author, at (ISO UTC), age_min, text, url, img, place, cams:[camIds], kind, pts, flags:[...]}
# The scanner (an LLM) gives each candidate a final look (and its photo) before anything reaches the feed.
#
# Sources:
#   bluesky   free public search, always on
#   x         official X API v2 recent search, pay per post read ($0.005). Needs keys.x_bearer
#   instagram Apify apify/instagram-hashtag-scraper (~$0.0026/post). Needs keys.apify
#   facebook  Apify scraper_one/facebook-posts-search (~$0.005/post) + apify/facebook-posts-scraper for pages in social-config.json
#   reddit    Apify apify/reddit-scraper (~$0.004/post); reddit.com blocks cloud servers and no longer issues self-serve API keys
# Keys live in /mnt/project-files/striper-watch/keys/social.json {"x_bearer": "...", "apify": "..."}; never print them.
# Paid sources run at most every config.paidEveryMin minutes (default 60, about $0.35 per refresh); between runs the cached result is reused.
import sys, os, json, time, re, hashlib, subprocess, urllib.request, urllib.parse, io
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor

HERE = "/mnt/project-files/striper-watch"
STATE_DIR = HERE + "/social"
os.makedirs(STATE_DIR, exist_ok=True)
KEYS = {}
try: KEYS = json.load(open(HERE + "/keys/social.json"))
except Exception: pass
CFG = {"hours": 6, "paidEveryMin": 60, "igHashtags": ["njstripers", "njfishing", "jerseyshorefishing"],
       "fbQueries": ["striper NJ", "striped bass Jersey shore"], "fbPages": [], "fbPer": 10, "igPer": 3, "igSlice": 12, "redditPer": 5,
       "xQueries": None, "subreddits": ["surfcasting", "striperfishing", "jerseyshore"], "perSource": 15}
try: CFG.update(json.load(open(HERE + "/social-config.json")))
except Exception: pass
FORCE = "--force" in sys.argv
if "--hours" in sys.argv: CFG["hours"] = float(sys.argv[sys.argv.index("--hours") + 1])
NOW = datetime.now(timezone.utc)
CUTOFF = NOW - timedelta(hours=CFG["hours"])

# ---------------------------------------------------------------- places
CAMS = json.load(open(HERE + "/cams.json"))
# extra NJ spots that anglers name, mapped to the cam ids nearest them
EXTRA = {
 "sandy hook": ["highlands", "seabright"], "gunnison": ["highlands"], "plum island": ["highlands"], "raritan bay": ["highlands"],
 "atlantic highlands": ["highlands"], "keansburg": ["highlands"], "navesink": ["navesink"], "shrewsbury": ["navesink"],
 "sea bright": ["seabright", "donovans"], "monmouth beach": ["monbeach"], "long branch": ["longbranch"], "elberon": ["longbranch", "deal"],
 "deal": ["deal"], "allenhurst": ["deal", "asbury"], "asbury": ["asbury", "asburybw"], "ocean grove": ["asbury"], "bradley beach": ["asbury", "belmar"],
 "avon": ["sharkriver"], "shark river": ["sharkriver"], "belmar": ["belmar", "belmarplaya", "sharkriver"], "spring lake": ["springlake"],
 "sea girt": ["seagirt", "seagirt2"], "manasquan": ["squaninlet", "squanbeach"], "point pleasant": ["ptpleasant", "squaninlet"], "pt pleasant": ["ptpleasant", "squaninlet"],
 "bay head": ["bayhead"], "mantoloking": ["bayhead", "dover"], "normandy beach": ["dover"], "lavallette": ["lavallette", "lavsurf"], "ortley": ["ortley"],
 "seaside heights": ["seasidehts", "seasidehts2"], "seaside park": ["seasidepk", "seasidepk2"], "island beach": ["ibsp"], "ibsp": ["ibsp"],
 "barnegat inlet": ["barnegat"], "barnegat light": ["barnegat"], "lbi": ["harveycedars", "surfcity", "shipbottom"], "long beach island": ["harveycedars", "surfcity", "shipbottom"],
 "harvey cedars": ["harveycedars"], "surf city": ["surfcity"], "ship bottom": ["shipbottom"], "beach haven": ["shipbottom"], "holgate": ["holgate"],
 "brigantine": ["brigantine"], "absecon inlet": ["acinlet"], "atlantic city": ["ac", "acsc"], "ventnor": ["ventnor"], "margate": ["margatepier"], "longport": ["longport"],
 "ocean city": ["ocnj", "ocnj11", "oc56"], "corson": ["strath"], "strathmere": ["strath"], "sea isle": ["strath"], "townsends inlet": ["avalonpier"],
 "avalon": ["avalon", "avalonpier"], "stone harbor": ["stoneharbor"], "hereford inlet": ["nwwbay"], "wildwood": ["wildwood"], "cape may": ["capemay", "cmcove"],
 "higbee": ["higbee"], "cape may point": ["higbee"], "delaware bay": ["higbee"],
}
for c in CAMS:
    t = c["town"].lower().replace(" area", "")
    EXTRA.setdefault(t, [])
    if c["id"] not in EXTRA[t]: EXTRA[t].append(c["id"])
CAM_IDS = {c["id"] for c in CAMS}
for k in list(EXTRA): EXTRA[k] = [i for i in EXTRA[k] if i in CAM_IDS]
PLACES = sorted(EXTRA, key=len, reverse=True)
# one search term per cam beach (and named spots near the cams), used by X queries and Instagram hashtags
SPOTS = [p for p in sorted({c["town"].lower().replace(" area", "") for c in CAMS} | {"sandy hook", "ibsp", "lbi", "barnegat inlet", "shark river", "holgate"}) if EXTRA.get(p)]
NJ_RE = re.compile(r"\b(nj|n\.j\.|new jersey|jersey shore|#?njfishing|#?njstripers|#?jerseyshore\w*)\b", re.I)
# places elsewhere that would make an unmarked post not-NJ ("deal" and "avon" also exist elsewhere, so they need NJ context)
ELSE_RE = re.compile(r"\b(montauk|long island|cape cod|rhode island|block island|martha'?s vineyard|nantucket|chesapeake|outer banks|obx|"
                     r"maryland|virginia|massachusetts|connecticut|maine|new hampshire|hudson river|california|oregon|lake \w+|reservoir)\b", re.I)
AMBIG = {"deal", "avon", "wildwood", "ocean city", "highlands", "atlantic city", "cape may", "ventnor", "margate", "avalon", "ocean grove"}

def place_of(text):
    low = text.lower()
    for p in PLACES:
        if re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", low) or ("#" + p.replace(" ", "")) in low.replace(" ", "#"):
            return p
    return None

# ---------------------------------------------------------------- content rules
FISH_RE = re.compile(r"\b(stripers?|striped bass|linesiders?|rockfish|bass blitz|blitz(ing)?|bunker|peanut bunker|sand ?eels?|bait ?balls?|birds (working|diving)|"
                     r"diving birds|gannets|keepers?|slot (fish|bass|sized)|over ?slot|cow bass|schoolies?|bass)\b", re.I)
STRONG_RE = re.compile(r"\b(blitz(ing)?|birds (working|diving|on)|diving birds|bait ?balls?|busting|crashing|on fire|fish on|landed|caught|keeper|slot|over ?slot|cow|"
                       r"\d{2}\s?(\"|in\b|inch|lb|lbs|pound))", re.I)
NOTFISH_RE = re.compile(r"\b(lawn|mower|candy striper|led|striping|pinstripe|pin stripe|stripper|bass guitar|bassist|bass drop|subwoofer|"
                        r"largemouth|smallmouth|lake|pond|recipe|restaurant|menu|for sale|giveaway|raffle|wholesale)\b", re.I)
OLD_RE = re.compile(r"(#?\btbt\b|throwback|flashback|#?fbf\b|last (year|season|fall|spring|month|week)|years ago|back in (the day|\d{4})|"
                    r"\b(19|20)\d\d\b(?! ?(season|fall run))|memories|on this day|a while back|from the archives|repost|#regram|via @|credit:|📸 ?@)", re.I)
PROMO_RE = re.compile(r"\b(book (now|your)|charters? available|dm (us|me) to book|use code|discount|% off|sale|shop now|link in bio|tickets|webinar|seminar|podcast|episode|subscribe|youtube|new video|full video|vlog|memes?|#memes?|relatable|merch|pre-?order)\b", re.I)
NEWS_RE = re.compile(r"\b(regulation|regs|moratorium|asmfc|council|bill|lawsuit|study finds|according to)\b", re.I)

def year_mentions_old(text):
    for y in re.findall(r"\b(19\d\d|20\d\d)\b", text):
        if int(y) < NOW.year: return True
    return False

def judge(p):
    """returns (ok, reason, kind, pts, flags)"""
    t = p["text"] or ""
    flags = []
    if p.get("repost"): return False, "repost or share", None, 0, flags
    if p["at"] < CUTOFF: return False, "older than %gh" % CFG["hours"], None, 0, flags
    if p["at"] > NOW + timedelta(minutes=10): return False, "bad timestamp", None, 0, flags
    if NOTFISH_RE.search(t): return False, "not saltwater striper content", None, 0, flags
    if not FISH_RE.search(t): return False, "no fish or blitz content", None, 0, flags
    place = place_of(t + " " + (p.get("loc") or ""))
    nj = bool(NJ_RE.search(t + " " + (p.get("loc") or "")))
    if ELSE_RE.search(t + " " + (p.get("loc") or "")) and not nj: return False, "location outside NJ", None, 0, flags
    if not place and not nj: return False, "no NJ location", None, 0, flags
    if place in AMBIG and not nj and not re.search(r"\b(stripers?|striped bass|surf|jetty|inlet|bunker|blitz|birds)\b", t, re.I): return False, "place name ambiguous", None, 0, flags
    if OLD_RE.search(t) or year_mentions_old(t): return False, "reads as an old or reposted catch", None, 0, flags
    if PROMO_RE.search(t): return False, "ad or promotion", None, 0, flags
    if NEWS_RE.search(t) and not STRONG_RE.search(t): return False, "news or regulations, not a report", None, 0, flags
    kind = "report"
    if re.search(r"\b(blitz|birds (working|diving|on)|diving birds|busting|crashing|bait ?balls?)\b", t, re.I): kind = "blitz"
    elif STRONG_RE.search(t) or p.get("img"): kind = "catch"
    pts = {"blitz": 3, "catch": 2, "report": 1}[kind]
    age = (NOW - p["at"]).total_seconds() / 60
    if age <= 90: pts += 1
    if p.get("img"): pts += 1
    if place: pts += 1
    if not place: flags.append("no specific spot")
    if not p.get("img"): flags.append("no photo")
    p.update(place=place, cams=EXTRA.get(place, []) if place else [], kind=kind, age_min=int(age))
    return True, None, kind, pts, flags

# ---------------------------------------------------------------- helpers
def http_json(url, data=None, headers=None, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"User-Agent": "StriperWatch/1.0", "Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode())

def ts(s):
    if s is None: return None
    if isinstance(s, (int, float)): return datetime.fromtimestamp(s / (1000 if s > 1e11 else 1), timezone.utc)
    s = str(s).replace("Z", "+00:00")
    try: d = datetime.fromisoformat(s)
    except Exception:
        try: d = datetime.strptime(s, "%a %b %d %H:%M:%S %z %Y")
        except Exception: return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def post(src, pid, author, at, text, url, img=None, loc=None, repost=False):
    return {"id": src + ":" + str(pid), "src": src, "author": author, "at": at, "text": (text or "").strip()[:600], "url": url,
            "img": img, "loc": loc, "repost": repost}

def apify(actor, inp, timeout=170, cap=0.15):
    tok = KEYS["apify"]
    u = "https://api.apify.com/v2/acts/%s/run-sync-get-dataset-items?timeout=%d&maxTotalChargeUsd=%s" % (actor.replace("/", "~"), timeout - 10, cap)
    return http_json(u, inp, {"Authorization": "Bearer " + tok}, timeout=timeout)

# ---------------------------------------------------------------- sources
def src_bluesky():
    out = []
    for q in ["striper", "striped bass", "stripers", "bass blitz", "surf fishing", "surfcasting", "bunker"]:
        u = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode(
            {"q": q, "sort": "latest", "limit": 50, "since": CUTOFF.strftime("%Y-%m-%dT%H:%M:%SZ")})
        for x in http_json(u).get("posts", []):
            r = x["record"]; h = x["author"]["handle"]; rk = x["uri"].split("/")[-1]
            img = None
            e = x.get("embed") or {}
            if e.get("images"): img = e["images"][0].get("thumb")
            out.append(post("bluesky", x["uri"], h, ts(r.get("createdAt")), r.get("text"), "https://bsky.app/profile/%s/post/%s" % (h, rk), img,
                            repost=bool(r.get("embed", {}).get("record"))))
    return out, 0.0

def x_queries():
    if CFG.get("xQueries"): return CFG["xQueries"]
    base = "(striper OR stripers OR \"striped bass\" OR blitz OR bunker OR linesider) -is:retweet -is:reply lang:en"
    qs = [base + " (NJ OR \"new jersey\" OR \"jersey shore\" OR njfishing OR njstripers)"]
    cur = []
    for sp in SPOTS:
        term = '"%s"' % sp if " " in sp else sp
        if len(base) + len(" OR ".join(cur + [term])) + 4 > 500: qs.append(base + " (" + " OR ".join(cur) + ")"); cur = []
        cur.append(term)
    if cur: qs.append(base + " (" + " OR ".join(cur) + ")")
    return qs

def src_x():
    out = []; cost = 0.0
    st_f = STATE_DIR + "/x_since.json"
    try: since = json.load(open(st_f))
    except Exception: since = {}
    for i, q in enumerate(x_queries()):
        params = {"query": q, "max_results": min(100, max(10, CFG["perSource"])), "start_time": CUTOFF.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "tweet.fields": "created_at,author_id,referenced_tweets,attachments,geo", "expansions": "author_id,attachments.media_keys,geo.place_id",
                  "user.fields": "username,location", "media.fields": "url,preview_image_url,type", "place.fields": "full_name"}
        if since.get(str(i)): params.pop("start_time"); params["since_id"] = since[str(i)]
        d = http_json("https://api.x.com/2/tweets/search/recent?" + urllib.parse.urlencode(params), headers={"Authorization": "Bearer " + KEYS["x_bearer"]})
        users = {u["id"]: u for u in d.get("includes", {}).get("users", [])}
        media = {m["media_key"]: m for m in d.get("includes", {}).get("media", [])}
        places = {p["id"]: p for p in d.get("includes", {}).get("places", [])}
        for t in d.get("data", []):
            cost += 0.005
            u = users.get(t.get("author_id"), {})
            mk = (t.get("attachments") or {}).get("media_keys") or []
            img = next((media[k].get("url") or media[k].get("preview_image_url") for k in mk if k in media), None)
            pl = places.get((t.get("geo") or {}).get("place_id"), {}).get("full_name")
            rep = any(r["type"] in ("retweeted", "quoted") for r in t.get("referenced_tweets") or [])
            out.append(post("x", t["id"], "@" + u.get("username", "?"), ts(t["created_at"]), t["text"],
                            "https://x.com/%s/status/%s" % (u.get("username", "i"), t["id"]), img, pl, rep))
        if d.get("meta", {}).get("newest_id"): since[str(i)] = d["meta"]["newest_id"]
    json.dump(since, open(st_f, "w"))
    return out, cost

def src_instagram():
    tags = [re.sub(r"[^a-z]", "", sp) + "fishing" for sp in SPOTS]
    st_f = STATE_DIR + "/ig_rot.json"
    try: k = json.load(open(st_f))["k"]
    except Exception: k = 0
    sl = [tags[(k + i) % len(tags)] for i in range(min(CFG["igSlice"], len(tags)))]
    json.dump({"k": (k + len(sl)) % len(tags)}, open(st_f, "w"))
    items = apify("apify/instagram-hashtag-scraper", {"hashtags": CFG["igHashtags"] + sl, "resultsType": "posts", "resultsLimit": CFG["igPer"]}, cap=0.15)
    out = []
    for x in items:
        if not isinstance(x, dict) or not x.get("timestamp"): continue
        out.append(post("instagram", x.get("id") or x.get("shortCode"), "@" + str(x.get("ownerUsername", "?")), ts(x.get("timestamp")),
                        x.get("caption"), x.get("url") or ("https://www.instagram.com/p/%s/" % x.get("shortCode")), x.get("displayUrl"), x.get("locationName")))
    return out, 0.0026 * len(items)

def src_facebook():
    out = []; n = 0
    jobs = [("scraper_one/facebook-posts-search", {"query": q, "searchType": "latest", "resultsCount": CFG["fbPer"],
             "startDate": CUTOFF.strftime("%Y-%m-%d")}) for q in CFG["fbQueries"]]
    if CFG["fbPages"]:
        jobs.append(("apify/facebook-posts-scraper", {"startUrls": [{"url": u} for u in CFG["fbPages"]], "resultsLimit": 5,
                     "onlyPostsNewerThan": CUTOFF.strftime("%Y-%m-%dT%H:%M:%S")}))
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda j: apify(*j, cap=0.08), jobs))
    for items in res:
        for x in items:
            if not isinstance(x, dict): continue
            n += 1
            at = ts(x.get("timestamp") or x.get("time") or x.get("creation_time") or x.get("date"))
            if not at: continue
            a = x.get("user") or x.get("author") or {}
            a = a.get("name") if isinstance(a, dict) else (x.get("pageName") or a)
            med = [m for m in (x.get("attachments") or x.get("media") or []) if isinstance(m, dict)]
            img = x.get("image") or next((m.get("thumbnail") or m.get("photo_image", {}).get("uri") or (m.get("url") if m.get("type") == "photo" else None)
                                          for m in med if m.get("type") != "video" or m.get("thumbnail")), None)
            out.append(post("facebook", x.get("postId") or x.get("post_id") or x.get("url"), a or "?", at, x.get("postText") or x.get("text") or x.get("message"),
                            x.get("url") or x.get("postUrl") or x.get("facebookUrl"), img, None, bool(x.get("sharedPost") or x.get("shared_post"))))
    return out, 0.005 * n + 0.01 * len(jobs)

def src_reddit():
    items = apify("apify/reddit-scraper", {"scrapeMode": "posts", "communityNames": CFG["subreddits"], "communitySort": "new",
                  "communityTimeFilter": "day", "maxPostsPerCommunity": CFG["redditPer"], "includeNsfw": False}, cap=0.05)
    out = []
    for x in items:
        if not isinstance(x, dict): continue
        at = ts(x.get("createdAt") or x.get("created_utc") or x.get("created"))
        if not at: continue
        out.append(post("reddit", x.get("id") or x.get("url"), "u/" + str(x.get("username") or x.get("author") or "?"), at,
                        (x.get("title") or "") + " " + (x.get("body") or x.get("selftext") or ""), x.get("url") or x.get("permalink"),
                        x.get("thumbnailUrl") or x.get("imageUrl"), x.get("communityName") or x.get("subreddit"), bool(x.get("crosspostParent"))))
    return out, 0.004 * len(items)

# ---------------------------------------------------------------- image repost check (tiny average hash)
SEEN_F = STATE_DIR + "/seen.json"
try: SEEN = json.load(open(SEEN_F))
except Exception: SEEN = {"img": {}, "text": {}}

IMG_DIR = "/tmp/sw/social/%d" % time.time()
def ahash(url, save=None):
    try:
        raw = subprocess.run(["curl", "-s", "-L", "-m", "15", "-A", "Mozilla/5.0", url], capture_output=True, timeout=20).stdout
        if len(raw) < 500: return None
        if save:
            os.makedirs(IMG_DIR, exist_ok=True); open(save, "wb").write(raw)
        g = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-vf", "scale=8:8,format=gray", "-f", "rawvideo", "pipe:1"],
                           input=raw, capture_output=True, timeout=20).stdout
        if len(g) != 64: return None
        m = sum(g) / 64
        return "".join("1" if b > m else "0" for b in g)
    except Exception: return None

def near(h, seen):
    for k, v in seen.items():
        if sum(a != b for a, b in zip(h, k)) <= 4: return v
    return None

# ---------------------------------------------------------------- main
def main():
    ran, skipped, posts, cost = [], {}, [], 0.0
    cache_f = STATE_DIR + "/paid_cache.json"
    try: cache = json.load(open(cache_f))
    except Exception: cache = {"at": 0, "posts": []}
    paid_due = FORCE or time.time() - cache.get("at", 0) >= CFG["paidEveryMin"] * 60
    srcs = {"bluesky": (src_bluesky, True, None)}
    srcs["x"] = (src_x, bool(KEYS.get("x_bearer")), "no X API key yet")
    for s, f in (("instagram", src_instagram), ("facebook", src_facebook), ("reddit", src_reddit)):
        srcs[s] = (f, bool(KEYS.get("apify")), "no Apify key yet")
    jobs = {}; fresh_paid = []
    with ThreadPoolExecutor(5) as ex:
        for name, (fn, ok, why) in srcs.items():
            if not ok: skipped[name] = why; continue
            if name != "bluesky" and not paid_due: ran.append(name + " (cached)"); continue
            jobs[name] = ex.submit(fn)
        for name, fut in jobs.items():
            try:
                ps, c = fut.result(timeout=200); posts += ps; cost += c; ran.append(name)
                if name != "bluesky": fresh_paid += ps
            except Exception as e:
                skipped[name] = "error: " + re.sub(r"(Bearer|token=)\S+", "", str(e))[:120]
    if paid_due and fresh_paid is not None and any(n != "bluesky" for n in ran):
        json.dump({"at": time.time(), "posts": [dict(p, at=p["at"].isoformat() if p["at"] else None) for p in fresh_paid]}, open(cache_f, "w"))
    elif not paid_due:
        for p in cache.get("posts", []):
            p = dict(p); p["at"] = ts(p["at"]); posts.append(p)
    # judge
    rej, cands, seen_ids = {}, [], set()
    for p in posts:
        if not p.get("at"): rej["no timestamp"] = rej.get("no timestamp", 0) + 1; continue
        if p["id"] in seen_ids: continue
        seen_ids.add(p["id"])
        ok, why, kind, pts, flags = judge(p)
        if not ok: rej[why] = rej.get(why, 0) + 1; continue
        # same text posted before by anyone (copy-paste reposts)
        th = hashlib.sha1(re.sub(r"\W+", "", p["text"].lower())[:200].encode()).hexdigest()[:16]
        first = SEEN["text"].get(th)
        if first and first["id"] != p["id"]:
            rej["same text posted before"] = rej.get("same text posted before", 0) + 1; continue
        SEEN["text"].setdefault(th, {"id": p["id"], "at": p["at"].isoformat()})
        p.update(pts=pts, flags=flags)
        cands.append(p)
    # photo reuse check on candidates only (cheap)
    for n, p in enumerate(cands[:20]):
        if not p.get("img"): continue
        f = "%s/%d.jpg" % (IMG_DIR, n)
        h = ahash(p["img"], f)
        if os.path.exists(f): p["img_file"] = f
        if not h: continue
        prev = SEEN["img"].get(h) or near(h, SEEN["img"])
        if prev and prev["id"] != p["id"]:
            p["flags"].append("photo seen before in %s post from %s" % (prev["src"], prev["at"][:16]))
            p["pts"] = max(0, p["pts"] - 3); p["repost_photo"] = True
        else: SEEN["img"].setdefault(h, {"id": p["id"], "src": p["src"], "at": p["at"].isoformat()})
    # prune state older than 30 days
    old = (NOW - timedelta(days=30)).isoformat()
    for k in ("img", "text"): SEEN[k] = {a: b for a, b in SEEN[k].items() if b["at"] >= old}
    json.dump(SEEN, open(SEEN_F, "w"))
    cands.sort(key=lambda p: (-p["pts"], p["age_min"]))
    for p in cands:
        p["at"] = p["at"].strftime("%Y-%m-%dT%H:%M:%SZ"); p.pop("repost", None)
    print(json.dumps({"at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "hours": CFG["hours"], "ran": ran, "skipped": skipped,
                      "cost_est_usd": round(cost, 3), "candidates": cands[:15], "rejected_counts": rej}, indent=1))

main()
