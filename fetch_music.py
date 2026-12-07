import json, os, time, urllib.parse, urllib.request, urllib.error, subprocess
UA = "HistoryClipsFetcher/1.0 (personal non-commercial project)"
API = "https://commons.wikimedia.org/w/api.php"
def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                print("429 wait", flush=True); time.sleep(20 * (i + 1)); continue
            raise
import sys
M = json.load(open("music.json"))
SH, NSH = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
os.makedirs("music", exist_ok=True)
MF = f"music/manifest_{SH}.json" if NSH > 1 else "music/manifest.json"
man = json.load(open(MF)) if os.path.exists(MF) else {}
if os.path.exists("music/manifest.json"):
    for k_, v_ in json.load(open("music/manifest.json")).items():
        if v_: man.setdefault(k_, v_)
def commit():
    json.dump(man, open(MF, "w"), indent=1)
    os.system('git add music && git commit -qm music && for i in 1 2 3 4 5; do git pull -q --rebase && git push -q && break; sleep 3; done')
for ii_, name in enumerate(M["incompetech"]):
    if SH != 0: break
    key = "km_" + name.lower().replace(" ", "_").replace("-", "")
    if man.get(key): continue
    url = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + urllib.parse.quote(name) + ".mp3"
    try:
        b = get(url); fn = f"music/{key}.mp3"; open(fn, "wb").write(b)
        man[key] = [dict(file=fn, title=name, size=len(b))]
    except Exception as e:
        print("ERR", name, e); man[key] = []
    print(key, len(man[key]), flush=True); time.sleep(2)
commit()
for ki_, (key, qs) in enumerate(M["commons"].items()):
    if ki_ % NSH != SH: continue
    if man.get(key): continue
    out = []; seen = set()
    for q in qs:
        params = dict(action="query", format="json", generator="search", gsrsearch=q + " filetype:audio",
                      gsrnamespace="6", gsrlimit="8", prop="imageinfo", iiprop="url|size|mime|metadata")
        time.sleep(3)
        try: data = json.loads(get(API + "?" + urllib.parse.urlencode(params)))
        except Exception as e: print("ERR search", key, e); continue
        pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        print("search", q, len(pages), [p["title"] for p in pages][:8], flush=True)
        n = 0
        for p in pages:
            t = p["title"]
            if t in seen or n >= 2 or len(out) >= 3: continue
            ii = p.get("imageinfo", [{}])[0]
            if (ii.get("size") or 0) > 45e6 or (ii.get("size") or 0) < 200e3: continue
            ln = 0
            for m in ii.get("metadata") or []:
                if m.get("name") in ("length", "playtime_seconds"):
                    try: ln = float(m["value"])
                    except Exception: pass
            seen.add(t); n += 1
            ext = t.rsplit(".", 1)[-1].lower()
            fn = f"music/{key}_{len(out)}.{ext}"
            rc = subprocess.run(["curl", "-sSfL", "--retry", "6", "--retry-delay", "30", "--retry-all-errors", "--max-time", "900", "-A", UA, "-o", fn, ii["url"]]).returncode
            if rc != 0 or not os.path.exists(fn) or os.path.getsize(fn) < 100000:
                print("ERR dl", t, rc, flush=True)
                if os.path.exists(fn): os.remove(fn)
                time.sleep(15); continue
            try:
                out.append(dict(file=fn, title=t, size=ii.get("size"), length=ln, q=q))
            except Exception as e: print("ERR dl", t, e)
            time.sleep(4)
    man[key] = out; print(key, [(o["title"], o["length"]) for o in out], flush=True)
    commit()
