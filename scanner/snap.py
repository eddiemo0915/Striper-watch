# Fast scan capture. Usage: python3 snap.py <outDir> [north|all]
# Downloads each cam's public "latest.jpg" snapshot (refreshed by the operator about every 5 minutes).
# Writes <outDir>/<id>.jpg for fresh snapshots and <outDir>/result.json {at, res:{id: "ok"|"stale <age>"|"none"}, need_browser:[ids]}.
import json,sys,os,subprocess,time,email.utils,datetime
from concurrent.futures import ThreadPoolExecutor
here=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1]; zone=sys.argv[2] if len(sys.argv)>2 else "all"
os.makedirs(out,exist_ok=True)
cams=json.load(open(os.path.join(here,"cams.json"))); snaps=json.load(open(os.path.join(here,"snaps.json")))
NORTH_LAST="seasidepk2"  # north zone = Sandy Hook down to Seaside Park / Island Beach
ids=[c["id"] for c in cams]
if zone=="north": ids=ids[:ids.index(NORTH_LAST)+1]
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
def one(i):
    s=(snaps.get(i) or {}).get("snaps") or []
    if not s: return i,"none"
    u=s[0]["url"]; f=os.path.join(out,i+".jpg")
    r=subprocess.run(["curl","-s","-m","20","-A",UA,"-D","-","-o",f,u+"?t=%d"%time.time()],capture_output=True,text=True).stdout
    lm=[l.split(":",1)[1].strip() for l in r.splitlines() if l.lower().startswith("last-modified:")]
    age=9e9
    if lm:
        try: age=time.time()-email.utils.parsedate_to_datetime(lm[0]).timestamp()
        except Exception: pass
    if " 200" not in r.splitlines()[0] or age>20*60:
        if os.path.exists(f): os.remove(f)
        return i,"stale %dh"%(age/3600) if age<9e8 else "none"
    return i,"ok %dm"%(age/60)
with ThreadPoolExecutor(12) as ex: res=dict(ex.map(one,ids))
need=[i for i,v in res.items() if not v.startswith("ok")]
json.dump({"at":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),"zone":zone,"res":res,"need_browser":need},open(os.path.join(out,"result.json"),"w"),indent=1)
print(json.dumps(res)); print("need_browser:"," ".join(need))
