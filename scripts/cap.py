"""Render a low-poly HTML page in headless Chrome and save a still PNG or a looping GIF.

Usage:
  python -I cap.py --html template.html --out OUT_DIR --mode still [--tex tex.json] [--name model]
  python -I cap.py --html template.html --out OUT_DIR --mode gif --frames 48 [--tex tex.json] [--size 540x720] [--ms 100]
  python -I cap.py --html page.html --out OUT_DIR --mode still --view front|side|34|back [--pitch 0.16]

--size sets BOTH the canvas aspect and the saved size: the page's "const W = 540 * SS, H = 720 * SS;" line is rewritten,
so a landscape object can use e.g. --size 720x540 without stretching. Pages without that line are only resized.
--view / --pitch are passed in the page hash (#still-48-side-0.25); the template reads them, your own page must too.
If Chrome produces no frames, its exit code and the last lines of its stderr are printed (sandboxes that block the
GPU process fail here: run the capture outside the sandbox, or deliver the page as unverified).

How it works:
  1. The page's "/*TEX*/{}" placeholder is replaced with the contents of --tex (data URIs) and written to OUT_DIR/<name>.html.
  2. Chrome runs headless with SwiftShader (no GPU needed) and --dump-dom; the page writes frames as
     "name|dataURI" lines into <pre id="capout">. Page hash: #still or #gif-<frames>.
  3. Frames are scaled down to --size (the page renders at 2x), so edges stay soft without post effects.
  4. GIF mode: the page renders frames+1 frames; the last must be pixel-identical to the first (seamless loop),
     then it is dropped. One shared palette is built from all frames, so colours do not flicker.
The Chrome process is started with a throwaway profile that is deleted afterwards; its PID is printed.
"""
import sys, os, io, re, json, base64, shutil, argparse, subprocess, tempfile
from PIL import Image, ImageChops


def find_chrome(arg):
    if arg:
        return arg
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    cands = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(n)
        if p: cands.insert(0, p)
    for c in cands:
        if os.path.exists(c):
            return c
    sys.exit("Chrome not found: pass --chrome or set CHROME_PATH")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["still", "gif"], default="still")
    ap.add_argument("--tex", help="tex.json from prep.py (optional; the template has a placeholder texture)")
    ap.add_argument("--name", default="model"); ap.add_argument("--frames", type=int, default=48)
    ap.add_argument("--size", default="540x720"); ap.add_argument("--ms", type=int, default=100)
    ap.add_argument("--chrome"); ap.add_argument("--timeout", type=int, default=540)
    ap.add_argument("--view", choices=["front", "side", "34", "back"], default="34"); ap.add_argument("--pitch", type=float)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    W, H = (int(v) for v in a.size.lower().split("x"))
    html = open(a.html, encoding="utf-8").read()
    if a.tex:
        html = html.replace("/*TEX*/{}", open(a.tex, encoding="utf-8").read())
    html, nsize = re.subn(r"const W = \d+ \* SS, H = \d+ \* SS;", "const W = %d * SS, H = %d * SS;" % (W, H), html, count=1)
    if not nsize and (W, H) != (540, 720):
        print("note: page has no 'const W = .. * SS, H = .. * SS;' line, --size only resizes the saved frames")
    page = os.path.abspath(os.path.join(a.out, a.name + ".html"))
    with open(page, "w", encoding="utf-8") as f:
        f.write(html)
    url = "file:///" + page.replace("\\", "/").lstrip("/") + ("#still" if a.mode == "still" else "#gif") + "-%d-%s" % (a.frames, a.view) + ("-%g" % a.pitch if a.pitch is not None else "")
    prof = tempfile.mkdtemp(prefix="lowpoly_chrome_")
    args = [find_chrome(a.chrome), "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-first-run",
            "--user-data-dir=" + prof, "--virtual-time-budget=120000", "--window-size=400,400", "--dump-dom", url]
    pr = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    print("chrome pid", pr.pid, flush=True)
    dom = err = ""
    try:
        so, se = pr.communicate(timeout=a.timeout)
        dom = so.decode("utf-8", "replace"); err = se.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        err = "TIMEOUT after %ds" % a.timeout
    finally:
        if pr.poll() is None:
            pr.kill()
        shutil.rmtree(prof, ignore_errors=True)
    m = re.search(r'<pre id="capout">(.*?)</pre>', dom, re.S)
    if not m:
        print("NO FRAMES, dom bytes", len(dom), "chrome exit code", pr.returncode); print(dom[-800:])
        print("--- chrome stderr (last lines) ---"); print("\n".join(err.strip().splitlines()[-12:])); sys.exit(1)
    frames = [Image.open(io.BytesIO(base64.b64decode(l.split(",", 1)[1]))).convert("RGB").resize((W, H), Image.LANCZOS)
              for l in m.group(1).split("\n") if "|" in l]
    if a.mode == "still":
        p = os.path.join(a.out, a.name + ".png"); frames[0].save(p); print("still", p, frames[0].size, os.path.getsize(p)); return
    n = len(frames) - 1
    if n != a.frames:
        print("WRONG FRAME COUNT: asked for", a.frames, "+1, page returned", len(frames)); sys.exit(1)
    seamless = ImageChops.difference(frames[0], frames[n]).getbbox() is None
    blank = [i for i, f in enumerate(frames) if max(f.convert("L").getextrema()) < 10 or min(f.convert("L").getextrema()) > 250]
    print("frames", len(frames), "first==last:", seamless, "blank:", blank)
    loop = frames[:n]
    cols = 12; strip = Image.new("RGB", (W // 4 * cols, H // 4 * ((n + cols - 1) // cols)), (255, 255, 255))
    for i, f in enumerate(loop):
        strip.paste(f.resize((W // 4, H // 4), Image.LANCZOS), ((i % cols) * (W // 4), (i // cols) * (H // 4)))
    strip.save(os.path.join(a.out, a.name + "_strip.png"))
    pal = strip.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for f in loop]
    p = os.path.join(a.out, a.name + ".gif")
    q[0].save(p, save_all=True, append_images=q[1:], loop=0, duration=a.ms, disposal=1, optimize=False)
    print("gif", p, (W, H), "frames", n, "bytes", os.path.getsize(p))
    if not seamless or blank:
        sys.exit(2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
