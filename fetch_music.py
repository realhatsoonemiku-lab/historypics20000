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
M = json.load(open("music.json"))
os.makedirs("music", exist_ok=True)
MF = "music/manifest.json"
man = json.load(open(MF)) if os.path.exists(MF) else {}
def commit():
    json.dump(man, open(MF, "w"), indent=1)
    os.system('git add music && git commit -qm music && for i in 1 2 3 4 5; do git pull -q --rebase && git push -q && break; sleep 3; done')
for name in M["incompetech"]:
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
for key, qs in M["commons"].items():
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
            if t in seen or n >= 3: continue
            ii = p.get("imageinfo", [{}])[0]
            if (ii.get("size") or 0) > 90e6 or (ii.get("size") or 0) < 200e3: continue
            ln = 0
            for m in ii.get("metadata") or []:
                if m.get("name") in ("length", "playtime_seconds"):
                    try: ln = float(m["value"])
                    except Exception: pass
            seen.add(t); n += 1
            ext = t.rsplit(".", 1)[-1].lower()
            fn = f"music/{key}_{len(out)}.{ext}"
            try:
                open(fn, "wb").write(get(ii["url"]))
                out.append(dict(file=fn, title=t, size=ii.get("size"), length=ln, q=q))
            except Exception as e: print("ERR dl", t, e)
            time.sleep(4)
    man[key] = out; print(key, [(o["title"], o["length"]) for o in out], flush=True)
    commit()
