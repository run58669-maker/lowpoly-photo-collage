"""Print licence, author and page for Wikimedia Commons files, and optionally save a credits JSON.

Usage:
  python -I lic.py "File:Some photo.jpg" "File:Other.jpg" [--json credits.json]

Use the output as the source of truth for the delivery's texture table.
  - Public domain / CC0: fine to use.
  - CC BY / CC BY-SA: usable only if the author and licence are listed in the delivery.
  - Any other licence (NC, ND, "all rights reserved", unknown, empty): do not use the file.
"""
import sys, json, re, time, argparse, urllib.request, urllib.parse

UA = {"User-Agent": "retro-lowpoly-texture-fetch/0.1 (art study)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("titles", nargs="+", help='Commons titles, e.g. "File:Ripe peaches.jpg"')
    ap.add_argument("--json", help="write a credits list here")
    a = ap.parse_args()
    rows = []
    for t in a.titles:
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "format": "json", "titles": t, "prop": "imageinfo", "iiprop": "url|extmetadata|user"})
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read())
        for p in d["query"]["pages"].values():
            if "imageinfo" not in p:
                print(t, "\n  NOT FOUND"); continue
            ii = p["imageinfo"][0]; em = ii.get("extmetadata", {})
            g = lambda k: re.sub("<[^>]+>", "", (em.get(k) or {}).get("value", "")).strip()[:200]
            row = {"title": t, "page": ii["descriptionurl"], "artist": g("Artist"), "uploader": ii.get("user"),
                   "license": g("LicenseShortName"), "usage": g("UsageTerms"), "credit": g("Credit")}
            rows.append(row)
            print(t, "\n  page:", row["page"], "\n  artist:", row["artist"], "\n  uploader:", row["uploader"],
                  "\n  license:", row["license"], "|", row["usage"], "\n  credit:", row["credit"])
        time.sleep(6)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print("saved", a.json)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
