"""Crop downloaded photos into tiny textures and write tex.json (name -> PNG data URI) plus an x4 preview.

Usage:
  python -I prep.py --src DOWNLOAD_DIR --crops crops.json --out tex.json [--preview tex_preview.png]

crops.json:
  {
    "skin":  {"src": "pch24.jpg", "box": [320, 430, 470, 510], "size": [64, 36], "flatten": true, "rgb": [1.36, 1.42, 0.9]},
    "blush": {"src": "pch18.jpg", "box": [20, 250, 150, 400],  "size": [32, 32], "feather": true, "gain": 1.15},
    "leaf":  {"src": "pch24.jpg", "box": [770, 330, 880, 660], "size": [24, 72], "rotate": 90, "gain": 1.55}
  }
Options per entry (applied in this order):
  box [l,t,r,b] crop in source pixels      size [w,h] output size (LANCZOS)
  rotate deg     mirror (append a mirrored copy to the right, for seamless wrap)
  flatten        even out brightness row by row (same gain on R,G,B, hue unchanged)
  gain k         multiply R,G,B by k
  rgb [r,g,b]    per-channel colour grade (this changes the photo's colour: report it in the delivery)
  blur r         Gaussian blur radius in texture pixels (usually not needed; tiny size + linear filtering already softens)
  feather        soft oval alpha mask, for decals such as blush
"""
import sys, os, io, json, base64, argparse
from PIL import Image, ImageOps, ImageFilter


def mirror2(im):
    w, h = im.size
    out = Image.new("RGB", (w * 2, h)); out.paste(im, (0, 0)); out.paste(ImageOps.mirror(im), (w, 0)); return out


def flatten(t):
    w, h = t.size; px = t.load()
    lum = [sum(0.299 * px[x, y][0] + 0.587 * px[x, y][1] + 0.114 * px[x, y][2] for x in range(w)) / w for y in range(h)]
    tgt = sum(lum) / h
    for y in range(h):
        g = tgt / max(1.0, lum[y])
        for x in range(w):
            px[x, y] = tuple(min(255, round(ch * g)) for ch in px[x, y])
    return t


def feather(t):
    w, h = t.size; m = Image.new("L", (w, h))
    m.putdata([max(0, min(255, int(255 * (1.0 - ((((x + .5) / w - .5) / .5) ** 2 + (((y + .5) / h - .5) / .5) ** 2)) * 1.6)))
               for y in range(h) for x in range(w)])
    t = t.convert("RGBA"); t.putalpha(m); return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True); ap.add_argument("--crops", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--preview")
    a = ap.parse_args()
    cfg = json.load(open(a.crops, encoding="utf-8"))
    cache, tex = {}, {}
    for k, c in cfg.items():
        if c["src"] not in cache:
            cache[c["src"]] = Image.open(os.path.join(a.src, c["src"])).convert("RGB")
        t = cache[c["src"]].crop(tuple(c["box"])).resize(tuple(c["size"]), Image.LANCZOS)
        if c.get("rotate"): t = t.rotate(c["rotate"], expand=True)
        if c.get("mirror"): t = mirror2(t)
        if c.get("flatten"): t = flatten(t)
        if c.get("gain"): t = t.point(lambda v, g=c["gain"]: min(255, round(v * g)))
        if c.get("rgb"):
            ch = t.convert("RGB").split()
            t = Image.merge("RGB", [b.point(lambda v, f=f: min(255, round(v * f))) for b, f in zip(ch, c["rgb"])])
        if c.get("blur"): t = t.filter(ImageFilter.GaussianBlur(c["blur"]))
        if c.get("feather"): t = feather(t)
        tex[k] = t
    def uri(im):
        b = io.BytesIO(); im.save(b, "PNG"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    with open(a.out, "w") as f:
        json.dump({k: uri(v) for k, v in tex.items()}, f)
    if a.preview:
        W = sum(v.size[0] * 4 + 8 for v in tex.values()); H = max(v.size[1] * 4 for v in tex.values())
        sh = Image.new("RGB", (W, H), (90, 90, 90)); x = 0
        for v in tex.values():
            v = v.convert("RGB"); sh.paste(v.resize((v.size[0] * 4, v.size[1] * 4), Image.NEAREST), (x, 0)); x += v.size[0] * 4 + 8
        sh.save(a.preview)
    print("tex", a.out, {k: v.size for k, v in tex.items()})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
