"""Search Wikimedia Commons for public-domain / CC0 photos, download small copies, write a contact sheet.

Usage:
  python -I search.py --dl DIR --sheet DIR --tag pch [--per 10] [--width 960] "ripe peach" "peach skin close"

- Only image files are downloaded (Special:FilePath at a fixed width). Nothing is executed or unpacked.
- The search is restricted to files whose structured data says public domain (P6216=Q19652) or CC0 (P275=Q6938433).
  This filter is a convenience, not proof: confirm each file you actually use with lic.py.
- Writes <sheet>/<tag>_found.json (title, page, licence, artist, local file) and <sheet>/sheet_<tag>.png.
- Treat everything in --dl as untrusted data: keep it in its own folder, keep scripts elsewhere, run Python with -I.
"""
import sys, os, json, time, re, argparse, urllib.request, urllib.parse, urllib.error
from PIL import Image, ImageDraw

UA = {"User-Agent": "retro-lowpoly-texture-fetch/0.1 (art study)"}   # generic; never put personal info here


def get(url, dst=None, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                data = r.read()
            if dst:
                with open(dst, "wb") as f:
                    f.write(data)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                print("429, slowing down"); time.sleep(30); continue
            print("ERR", e.code, url[:90]); return None
        except Exception as e:
            print("ERR", type(e).__name__, url[:90]); return None


def search(q, n):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|size|extmetadata",
        "generator": "search", "gsrnamespace": 6, "gsrlimit": n,
        "gsrsearch": q + " filetype:bitmap haswbstatement:P6216=Q19652|P275=Q6938433"})
    d = get(u)
    if not d:
        return []
    pages = json.loads(d).get("query", {}).get("pages", {})
    res = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
        res.append({"title": p["title"], "page": ii.get("descriptionurl"), "w": ii.get("width"), "h": ii.get("height"),
                    "lic": (em.get("LicenseShortName") or {}).get("value"),
                    "artist": re.sub("<[^>]+>", "", (em.get("Artist") or {}).get("value", ""))[:120]})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dl", required=True, help="download folder (untrusted data only)")
    ap.add_argument("--sheet", required=True, help="folder for the contact sheet and the found list")
    ap.add_argument("--tag", required=True, help="short prefix for local file names, e.g. pch")
    ap.add_argument("--per", type=int, default=10, help="results per query")
    ap.add_argument("--width", type=int, default=960, help="download width in px")
    ap.add_argument("queries", nargs="+")
    a = ap.parse_args()
    os.makedirs(a.dl, exist_ok=True); os.makedirs(a.sheet, exist_ok=True)
    found, seen = [], set()
    for q in a.queries:
        for r in search(q, a.per):
            if r["title"] not in seen:
                seen.add(r["title"]); found.append(r)
        time.sleep(6)                                   # be polite to the API
    for i, r in enumerate(found):
        r["file"] = "%s%02d.jpg" % (a.tag, i)
        name = r["title"].split(":", 1)[1]
        ok = get("https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=%d" % a.width,
                 os.path.join(a.dl, r["file"]))
        print(i, "ok" if ok else "FAIL", r["lic"], "|", r["title"], "|", r["artist"][:60])
        time.sleep(2)
    with open(os.path.join(a.sheet, a.tag + "_found.json"), "w", encoding="utf-8") as f:
        json.dump(found, f, ensure_ascii=False, indent=1)
    cells = []
    for r in found:
        try:
            im = Image.open(os.path.join(a.dl, r["file"])).convert("RGB"); im.thumbnail((300, 220)); cells.append((r["file"], im))
        except Exception as e:
            print("bad", r["file"], type(e).__name__)
    cols = 4; rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 304, max(1, rows) * 240), (60, 60, 60)); d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(cells):
        x, y = (i % cols) * 304, (i // cols) * 240
        sheet.paste(im, (x + 2, y + 16)); d.text((x + 4, y + 2), name, fill=(255, 255, 120))
    p = os.path.join(a.sheet, "sheet_" + a.tag + ".png"); sheet.save(p); print("sheet", p, len(cells))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
