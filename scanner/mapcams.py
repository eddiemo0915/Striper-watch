# Builds snaps.json: cam id -> list of candidate public snapshot URLs (Coastal Camera Network "latest.jpg"), by reading each cam's own page.
import json,re,subprocess,html,sys
from concurrent.futures import ThreadPoolExecutor
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
def get(u):
    try: return subprocess.run(["curl","-sL","-m","25","-A",UA,u],capture_output=True,text=True,errors="ignore").stdout
    except Exception: return ""
def head(u):
    o=subprocess.run(["curl","-sI","-m","15","-A",UA,u],capture_output=True,text=True).stdout
    st=o.split("\n")[0]; lm=re.search(r"(?i)last-modified: (.*)",o)
    return ("200" in st), (lm.group(1).strip() if lm else "")
cams=json.load(open("cams.json"))
def one(c):
    if "njbeachcams.com" not in c["url"]: return c["id"],[],"other-site"
    h=html.unescape(get(c["url"])).replace("\\/","/")
    for fr in re.findall(r'https://njbeachcams\.com/beach-cams/[^"\' ]+\.php',h)[:2]:
        h+=html.unescape(get(fr)).replace("\\/","/")
    # the main player block comes first on the page; nearby-cam thumbnails come later
    m3=re.findall(r'https://[a-z0-9-]+\.cdn\.coastalcameranetwork\.com/([^"\' ]+?)/(?:index|playlist|chunklist)\.m3u8',h)
    posters=re.findall(r'"poster":"(https://ccn-media\.coastalcameranetwork\.com/[^"]+?latest\.jpg)"',h)
    cands=[]
    for p in m3[:1]: cands.append("https://ccn-media.coastalcameranetwork.com/"+p+"/latest.jpg")
    for p in posters[:1]:
        if p not in cands: cands.append(p)
    ok=[]
    for u in cands:
        good,lm=head(u)
        if good: ok.append({"url":u,"lm":lm})
    yt=re.findall(r'youtube(?:-nocookie)?\.com/embed/([A-Za-z0-9_-]{11})',h)
    other=[x for x in re.findall(r'<iframe[^>]+src="([^"]+)"',h) if not re.search(r'njbeachcams|google|facebook|about:',x)][:3]
    return c["id"],ok,{"m3u8":m3[:1],"yt":yt[:1],"iframes":other}
with ThreadPoolExecutor(8) as ex: rows=list(ex.map(one,cams))
out={i:{"snaps":ok,"info":info} for i,ok,info in rows}
json.dump(out,open("snaps.json","w"),indent=1)
for i,ok,info in rows: print(i, [(s["url"].split(".com/")[1],s["lm"][5:25]) for s in ok], "" if ok else info)
