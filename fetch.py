import json, os, time, urllib.parse, urllib.request
UA = "HistoryClipsFetcher/1.0 (personal non-commercial project)"
API = "https://commons.wikimedia.org/w/api.php"
def get(url, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                ra = e.headers.get("Retry-After")
                time.sleep(float(ra) if ra and ra.isdigit() else 10 * (i + 1)); continue
            raise
import urllib.error
Q = json.load(open("queries.json"))
manifest = json.load(open("images/manifest.json")) if os.path.exists("images/manifest.json") else {}
for key, qs in Q.items():
    if manifest.get(key): continue
    out = []; seen = set()
    for q in qs:
        params = dict(action="query", format="json", generator="search", gsrsearch=q + " filetype:bitmap",
                      gsrnamespace="6", gsrlimit="4", prop="imageinfo", iiprop="url|size|mime", iiurlwidth="1920")
        try:
            data = json.loads(get(API + "?" + urllib.parse.urlencode(params)))
        except Exception as e:
            print("ERR search", key, e); continue
        pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        for p in pages[:2]:
            t = p["title"]
            if t in seen: continue
            ii = p.get("imageinfo", [{}])[0]
            if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"): continue
            url = ii.get("url") if (ii.get("width") or 9999) <= 3200 and ii.get("mime") != "image/tiff" else (ii.get("thumburl") or ii.get("url"))
            seen.add(t)
            os.makedirs(f"images/{key}", exist_ok=True)
            fn = f"images/{key}/{len(out)}.jpg"
            try:
                open(fn, "wb").write(get(url)); out.append(dict(file=fn, title=t, w=ii.get("width"), h=ii.get("height"), q=q))
            except Exception as e:
                print("ERR dl", key, t, e)
            time.sleep(4)
    manifest[key] = out
    print(key, len(out), flush=True)
    os.makedirs("images", exist_ok=True)
    json.dump(manifest, open("images/manifest.json", "w"), indent=1)
    done = sum(1 for v in manifest.values() if v)
    if done % 6 == 0:
        os.system('git add images && git commit -qm "partial" && git push -q || true')
os.makedirs("images", exist_ok=True)
json.dump(manifest, open("images/manifest.json", "w"), indent=1)
