"""Check a GIF (turnaround) or a still/wallpaper PNG before delivery.

Usage:
  python -I gifcheck.py model.gif [--bg 255,255,255] [--margin 20]
  python -I gifcheck.py still.png [--bg 255,255,255] [--margin 20]      (edge margins only, no loop check)
  python -I gifcheck.py wallpaper.png --wall [--bg 251,241,220 | --bggrad 252,244,226:248,235,210] [--top 0.32] [--bottom 0.10] [--side 40]

GIF: prints size, frame count, durations, loop flag, the content height fill range, and the closest the content comes
     to each edge over all frames. FAIL if any frame touches the margin (ears / tails / props clipped) or if the GIF
     does not loop forever.
--wall: content = pixels differing from the background by > 12 grey levels (flat --bg, or a vertical gradient
     --bggrad TOP:BOTTOM given as r,g,b:r,g,b). FAIL if anything sits in the top clock zone, the bottom home-indicator zone or the
     side margins.
"""
import sys, argparse
from PIL import Image, ImageChops, ImageSequence


def rgb(s):
    return tuple(int(v) for v in s.split(","))


def content_bbox(im, bg, thr=12):
    ref = Image.new("RGB", im.size, bg)
    return ImageChops.difference(im.convert("RGB"), ref).convert("L").point(lambda v: 255 if v > thr else 0).getbbox()


def gradient(size, top, bot):
    W, H = size; g = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / max(1, H - 1); g.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
    return g.resize((W, H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path"); ap.add_argument("--bg", default="255,255,255"); ap.add_argument("--bggrad")
    ap.add_argument("--margin", type=int, default=20); ap.add_argument("--wall", action="store_true")
    ap.add_argument("--top", type=float, default=0.32); ap.add_argument("--bottom", type=float, default=0.10)
    ap.add_argument("--side", type=int, default=40)
    a = ap.parse_args()
    im = Image.open(a.path); bad = []
    if a.wall:
        W, H = im.size
        if a.bggrad:
            t, b = a.bggrad.split(":"); ref = gradient(im.size, rgb(t), rgb(b))
        else:
            ref = Image.new("RGB", im.size, rgb(a.bg))
        diff = ImageChops.difference(im.convert("RGB"), ref).convert("L").point(lambda v: 255 if v > 12 else 0)
        zones = {"top": (0, 0, W, round(a.top * H)), "bottom": (0, round((1 - a.bottom) * H), W, H),
                 "left": (0, 0, a.side, H), "right": (W - a.side, 0, W, H)}
        bb = diff.getbbox()
        print("wall", im.size, "content bbox", bb, "width frac %.3f" % ((bb[2] - bb[0]) / W) if bb else "")
        for k, z in zones.items():
            clear = diff.crop(z).getbbox() is None; print("  zone", k, z, "clear" if clear else "NOT CLEAR")
            if not clear: bad.append(k)
    else:
        bg = rgb(a.bg); n = 0; durs = set(); fills = []; mins = [10 ** 9] * 4
        for fr in ImageSequence.Iterator(im):
            n += 1; durs.add(fr.info.get("duration")); bb = content_bbox(fr, bg)
            if not bb: bad.append("blank frame %d" % (n - 1)); continue
            fills.append((bb[3] - bb[1]) / im.size[1])
            for i, v in enumerate((bb[0], bb[1], im.size[0] - bb[2], im.size[1] - bb[3])):
                mins[i] = min(mins[i], v)
        still = (im.format != "GIF")           # a plain PNG/JPG still has no loop flag: only the edge margins are checked
        loop = 0 if still else im.info.get("loop")
        print("still" if still else "gif", im.size, "frames", n, "durations", sorted(d for d in durs if d is not None), "loop", loop)
        if fills: print("  height fill %.2f-%.2f" % (min(fills), max(fills)))
        print("  closest to edges (left, top, right, bottom):", mins)
        if min(mins) < a.margin: bad.append("content within %d px of an edge" % a.margin)
        if loop != 0: bad.append("loop is not 0 (forever)")
    print("RESULT", "PASS" if not bad else "FAIL " + "; ".join(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
