# Striper Watch scanner capture. Usage: python3 scan.py [north|all]
# For every cam in the zone it tries, in order: several full-resolution live frames grabbed from the cam's own
# public page or player (grab.js), the operator's public snapshot picture, or the YouTube live picture.
# Prints one JSON object. Every cam is retried on every run.
import sys,os,subprocess,time,json,email.utils
from concurrent.futures import ThreadPoolExecutor
try: HERE=os.path.dirname(os.path.realpath(sys.argv[0])) or "/mnt/project-files/striper-watch"
except Exception: HERE="/mnt/project-files/striper-watch"
if not os.path.exists(HERE+"/cams.json"): HERE="/mnt/project-files/striper-watch"
os.chdir("/tmp")
zone=sys.argv[1] if len(sys.argv)>1 else "north"
out="/tmp/sw/%d"%time.time()
for d in ("small","img","live"): os.makedirs(out+"/"+d,exist_ok=True)
B="https://ccn-media.coastalcameranetwork.com/"
CAMS="""seabright|Sea Bright|N|sunba/skudinsurfcam/latest.jpg
donovans|Donovans Reef, Sea Bright|N|New_Jersey/donovans.stream/latest.jpg
navesink|Navesink River, Red Bank area|N|New_Jersey2/monmouthboatclub.stream/latest.jpg
monbeach|Monmouth Beach|N|sunba/monmouthbeachnj/latest.jpg
longbranch|Long Branch|N|New_Jersey/longbranch.stream/latest.jpg
deal|Deal|N|New_Jersey2/dealcasino.stream/latest.jpg
sharkriver|Shark River Inlet, Belmar|N|New_Jersey/kleins.stream/latest.jpg
belmarplaya|Belmar surf (Playa Bowls)|N|ptzcamera/playabowlsbelmar/latest.jpg
belmar|Belmar beach|N|New_Jersey/easternlinesbelmar.stream/latest.jpg
springlake|Spring Lake|N|New_Jersey/spring/latest.jpg
seagirt|Sea Girt|N|New_Jersey/seagirt.stream/latest.jpg
seagirt2|Sea Girt south|N|New_Jersey/seagirtsouth.stream/latest.jpg
squaninlet|Manasquan Inlet|N|sunba/manasquan/latest.jpg
ptcanal|Point Pleasant Canal|N|New_Jersey/ptcanal.stream/latest.jpg
bayhead|Bay Head|N|ptzcamera/bayhead/latest.jpg
dover|Dover Beaches, Toms River|N|New_Jersey/lavallettenorth.stream/latest.jpg
lavallette|Lavallette|N|sunba/lavallettesouth/latest.jpg
lavsurf|Lavallette surf cam|N|New_Jersey/lavallette.stream/latest.jpg
ortley|Ortley Beach|N|New_Jersey/ortleybeach.stream/latest.jpg
seasidehts|Seaside Heights|N|New_Jersey/sspark.stream/latest.jpg
seasidehts2|Seaside Heights (Casino Pier side)|N|New_Jersey/seasideheights.stream/latest.jpg
seasidepk|Seaside Park|N|New_Jersey/seasidepark.stream/latest.jpg
seasidepk2|Seaside Park south|N|sunba/sshoceanclub/latest.jpg
harveycedars|Harvey Cedars, Long Beach Island|S|New_Jersey/harveycedars.stream/latest.jpg
surfcity|Surf City, Long Beach Island|S|New_Jersey/surfcity/latest.jpg
shipbottom|Ship Bottom, Long Beach Island|S|sunba/driftingsands/latest.jpg
brigantine|Brigantine|S|New_Jersey2/brigantine-dock-a.stream/latest.jpg
ac|Atlantic City beach|S|New_Jersey/atlanticcity.stream/latest.jpg
greategg|Great Egg Harbor Bay, Somers Point|S|New_Jersey2/harbor-cove-south-basin-2.stream/latest.jpg
ocnj|Ocean City beach|S|New_Jersey/oceancity.stream/latest.jpg
ocnj11|Ocean City 11th Street|S|New_Jersey/oc11th.stream/latest.jpg
avalon|Avalon|S|New_Jersey/avalonnj.stream/latest.jpg
capemay|Cape May beach (Decatur St)|S|New_Jersey/capemaycabanas.stream/latest.jpg
cmcove|Cape May Cove|S|sunba/capemaycove/latest.jpg
cmharbor|Cape May Harbor|S|New_Jersey2/capemay-m-dock.stream/latest.jpg""".strip().split("\n")
SNAP={c.split("|")[0]:c.split("|")[3] for c in CAMS}
BROWSER={"asbury": "https://v.angelcam.com/iframe?v=oxrndg4dl8&autoplay=1", "asburybw": "https://v.angelcam.com/iframe?v=1elv9pnxy7&autoplay=1", "squanbeach": "https://surfchex.com/cams/manasquan-web-cam", "ptpleasant": "https://njbeachcams.com/beach-cams/point-pleasant/jenkinsons-beach-cam.php", "ibsp": "https://friendsofibsp.org/live-cams/oba1-beach-cam/", "acinlet": "https://attheshore.com/camera/absecon-lighthouse-looking-northeast-towards-absecon-inlet", "acsc": "https://attheshore.com/camera/atlantic-city-south-carolina-beach-east", "margatepier": "https://attheshore.com/camera/margate-fishing-pier-beach-and-surf-north", "avalonpier": "https://attheshore.com/camera/avalon-fishing-pier-ptz-east", "oc56": "https://attheshore.com/camera/56th-street-beach-looking-east", "strath": "https://attheshore.com/camera/strathmere-inland-waterway", "higbee": "https://attheshore.com/camera/higbee-beach-pano-cam-looking-east", "cmferry": "https://cdn.jwplayer.com/players/uPdLa13e-wHOfzSFM.html", "wwcrestsc": "https://www.surfchex.com/cams/wildwood-crest-nj/"}
IPCAM={"nwwbay":"5d49c2c217415","stoneharbor":"62f7d54b850ef","md_ocsurf":"5bd988a906219","md_bw":"626132b9cc6e6","md_plim":"5fe2149f54aa4","md_sunrise":"5c6e174c26aa7","md_wedge":"64cd331195662","md_assateague":"64d0e53d2dd21","md_inlet":"5bc60f4823631","md_baylizard":"610955caef608","md_fishcenter":"5cd40c932d4a5","md_sunsetmarina":"5cd40f29cfda4"}
NOVIEW={"cmconv":"its camera shows the street, not the water","longport":"its cameras show a playground and street, not the water","barnegat":"its stream shows a title card, not the water","brig12":"camera down, the city says it is temporarily unavailable"}
ALL=json.load(open(HERE+"/cams.json"))
for _c in ALL:
    if _c.get("ip"): IPCAM[_c["id"]]=_c["ip"]
    if _c.get("player"): BROWSER[_c["id"]]=_c["player"]
def south(c): return c.get("z")=="S" or (c.get("z") is None and (c.get("region") in ("Atlantic","Cape May") or c["id"] in ("barnegat","holgate","harveycedars","surfcity","shipbottom")))
def st(c): return c.get("state","NJ")
# zone spec: comma/plus separated area tokens, optional ":ocean" or ":bay" water filter.
# tokens: all, nj, njnorth (legacy "north"), njsouth (legacy "south"), de, md. default "north".
_z=zone.lower().strip() or "north"
_water=None
if ":" in _z: _z,_water=_z.split(":",1); _water=_water.strip()
_parts=set(p for p in _z.replace("+",",").split(",") if p)
_parts={"north":"njnorth","south":"njsouth"}.get(p,p) if False else _parts  # noqa
_parts=set({"north":"njnorth","south":"njsouth"}.get(p,p) for p in _parts)
def inzone(c):
    if _water=="ocean" and c.get("water","ocean") not in ("ocean","inlet"): return False
    if _water=="bay" and c.get("water")!="bay": return False
    s=st(c)
    for p in _parts:
        if p=="all": return True
        if p=="nj" and s=="NJ": return True
        if p=="njnorth" and s=="NJ" and not south(c): return True
        if p=="njsouth" and s=="NJ" and south(c): return True
        if p=="de" and s=="DE": return True
        if p=="md" and s=="MD": return True
        if p=="va" and s=="VA": return True
        if p in ("ches","chesapeake") and c.get("region") in ("Chesapeake MD","Chesapeake VA"): return True
        if p=="debay" and c.get("region")=="Delaware Bay": return True
        if p=="ocmd" and c.get("region")=="Ocean City MD": return True
    return False
cams=[c for c in ALL if inzone(c)]
def old(age): return ("%d min"%(age/60)) if age<7200 else ("%d hours"%(age/3600)) if age<172800 else ("%d days"%(age/86400))
def snap(c):  # operator snapshot: returns (age_seconds or None)
    f=out+"/"+c["id"]+".snap.jpg"
    r=subprocess.run(["curl","-s","-m","20","-A","Mozilla/5.0","-D","-","-o",f,B+SNAP[c["id"]]+"?t=%d"%time.time()],capture_output=True,text=True).stdout
    lm=[l.split(":",1)[1].strip() for l in r.splitlines() if l.lower().startswith("last-modified:")]
    try: age=time.time()-email.utils.parsedate_to_datetime(lm[0]).timestamp()
    except Exception: age=None
    return age if " 200" in (r.splitlines() or [""])[0] else None
def ytpic(c):
    f=out+"/"+c["id"]+".yt.jpg"
    r=subprocess.run(["curl","-s","-m","15","-o",f,"-w","%{http_code}","https://i.ytimg.com/vi/"+c["yt"]+"/maxresdefault_live.jpg?t=%d"%time.time()],capture_output=True,text=True).stdout
    return r.strip()=="200" and os.path.exists(f) and os.path.getsize(f)>8000
def live(c):  # full-resolution live frames from the cam's own page or player
    url=BROWSER.get(c["id"]) or (c["url"] if c["id"] in SNAP else None)
    if not url: return None
    try:
        o=subprocess.run(["node",HERE+"/grab.js",out+"/live",c["id"],url,"3"],capture_output=True,text=True,timeout=58,cwd="/tmp").stdout.strip().splitlines()
        msg=o[-1] if o else "no answer"
    except Exception: msg="timeout"
    f=out+"/live/"+c["id"]+".jpg"
    if msg.startswith("ok") and os.path.exists(f) and os.path.getsize(f)>6000: return "ok"
    if msg.startswith("ok"): return "blank picture"
    return msg
def ipcam(c):
    f=out+"/"+c["id"]+".ip.jpg"
    r=subprocess.run(["curl","-s","-L","-m","20","-A","Mozilla/5.0","-o",f,"-w","%{http_code}","https://ipcamlive.com/player/snapshot.php?alias="+IPCAM[c["id"]]],capture_output=True,text=True).stdout
    return r.strip()=="200" and os.path.exists(f) and os.path.getsize(f)>8000
_PX={**os.environ,"http_proxy":os.environ.get("HTTPS_PROXY",os.environ.get("https_proxy",""))}
def hlsgrab(c):  # public HLS stream: 3 frames about 2.5 s apart
    os.makedirs(out+"/live",exist_ok=True)
    pat=out+"/live/"+c["id"]+"_h%d.jpg"
    try: subprocess.run(["ffmpeg","-y","-loglevel","error",*(["-ca_file","/root/.ccr/ca-bundle.crt"] if os.path.exists("/root/.ccr/ca-bundle.crt") else []),"-rw_timeout","20000000","-i",c["hls"],"-vf","fps=0.4","-frames:v","3","-q:v","2",pat],capture_output=True,timeout=55,env=_PX)
    except Exception: pass
    fr=[pat%k for k in (1,2,3) if os.path.exists(pat%k) and os.path.getsize(pat%k)>6000]
    return fr
def imggrab(c):
    f=out+"/"+c["id"]+".img.jpg"
    r=subprocess.run(["curl","-s","-L","-m","20","-A","Mozilla/5.0","-o",f,"-w","%{http_code}",c["img"]],capture_output=True,text=True).stdout
    return r.strip()=="200" and os.path.exists(f) and os.path.getsize(f)>8000
def work(c):
    cid=c["id"]
    if cid in NOVIEW: return cid,None,None,NOVIEW[cid]
    if c.get("hls"):
        fr=hlsgrab(c)
        if fr: return cid,fr,"live video, %d frames"%len(fr),None
        if not c.get("img"): return cid,None,None,"camera down or not playing (stream did not answer)"
    if c.get("img"): return (cid,[out+"/"+cid+".img.jpg"],"operator still picture",None) if imggrab(c) else (cid,None,None,"camera down, no picture")
    if cid in IPCAM: return (cid,[out+"/"+cid+".ip.jpg"],"operator snapshot picture",None) if ipcam(c) else (cid,None,None,"camera down, no picture")
    age=snap(c) if cid in SNAP else None; l=live(c)
    if l=="ok":
        fr=[out+"/live/"+cid+x+".jpg" for x in ("","_b","_c") if os.path.exists(out+"/live/"+cid+x+".jpg")]
        return cid,fr,"live video, %d frames"%len(fr),None
    if age is not None and age<20*60: return cid,[out+"/"+cid+".snap.jpg"],"still picture %d min old (live video did not play)"%(age/60),None
    if c.get("yt") and ytpic(c): return cid,[out+"/"+cid+".yt.jpg"],"YouTube live picture",None
    if c.get("yt"): return cid,None,None,"camera down, its YouTube stream is not live"
    if cid in SNAP: return cid,None,None,("camera down, last picture %s old"%old(age) if age is not None else "camera down, no picture")
    if l=="blank picture": return cid,None,None,"camera down, its player shows a blank picture"
    if l is not None: return cid,None,None,"camera down or not playing (%s)"%l
    return cid,None,None,"player the scanner cannot read yet"
with ThreadPoolExecutor(5) as ex: res=list(ex.map(work,cams))
name={c["id"]:c["name"] for c in ALL}
images={}; src={}; skip={}
for cid,fr,how,why in res:
    if not fr: skip[cid]=why; continue
    outs=[]
    for k,f in enumerate(fr):
        o=out+"/img/"+cid+("" if k==0 else "_"+"abcd"[k])+".jpg"
        r=subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f,"-vf","scale='min(1920,iw)':-2,drawtext=text='%s':x=12:y=12:fontsize=34:fontcolor=yellow:box=1:boxcolor=black@0.6"%cid,"-q:v","3",o],capture_output=True)
        if r.returncode!=0: subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f,"-q:v","3",o],capture_output=True)
        if os.path.exists(o): outs.append(o)
    if not outs: skip[cid]="picture could not be processed"; continue
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",outs[0],"-vf","scale=640:-2","-q:v","5",out+"/small/"+cid+".jpg"],capture_output=True)
    images[cid]=outs; src[cid]=how
for c in ALL:
    if c["id"] not in images and c["id"] not in skip: skip[c["id"]]="not in the selected scan area, switched off"
counts={}
for v in skip.values():
    k="camera down" if v.startswith("camera down") else v; counts[k]=counts.get(k,0)+1
print(json.dumps({"dir":out,"images":images,"source":src,"fresh":{k:name[k] for k in images},"url":{c["id"]:c["url"] for c in ALL if c["id"] in images},"offline":[k for k,v in skip.items() if v.startswith("camera down")],"total":len(ALL),"scanned":len(images),"skip":skip,"skip_counts":counts}))
