---
name: lowpoly-photo-collage
description: Use when the user wants a low-poly / ローポリ / PS1-style / photo-textured collage object, mascot or character, a turnaround GIF of it, or a phone wallpaper with it — built in three.js with small real-photo textures.
---

# Low-poly photo collage

Build small low-poly models wrapped in tiny, slightly soft crops of real photos; render stills, a seamless turnaround GIF, or a wallpaper.
Scripts are in `scripts/`, a runnable starting page is `assets/template.html`. Run every script with `python -I` and pass paths as arguments.

## 1. Style rules

- **Summarise the silhouette first, then add faces.** Block the object out of 1–5 primitives that already read correctly as a silhouette; add segments only where the outline needs them. Typical budgets (triangles):
  - round fruit / ball / head: sphere 8×6 (≈80) to 16×10 (≈290)
  - small body: sphere 10×7 (≈120); limbs: 4-sided tapered cylinder (≈16 each)
  - flat leaf / ear / petal: a curved grid 12×5 with thickness (≈250 incl. both sides and rim), or a 4-segment ShapeGeometry (≈10)
  - box / book / phone: 12; cup / can: 6–8-sided cylinder; tiny props (fruit segment, pebble): 8×5 (≈70)
  - a whole character: ≈ 800–1200. If it reads only with more, the shape idea is wrong — re-summarise instead of subdividing.
- **Deform primitives with parameters instead of sculpting.** E.g. a superquadric head: `y' = sign(y)|y|^headPow`, `r' = r^headPow · (1 − headBulge·y')`, then scale `[1.08, 0.864, 1.0]` for a round, slightly wide oval. `headPow` 0.85 flattens the poles without points; `headBulge` 0.13 moves the widest ring below the middle. Expose such numbers in one `P` object and tune them by screenshot.
- **Textures are real photos, small and soft.** Crop a clean region, shrink it hard, magnify with linear filtering and no mipmaps. Sizes that worked:
  - **One crop covers one whole part, stretched once. Never tile.** Each surface shows a single copy of its photo crop (`ClampToEdgeWrapping`, repeat (1, 1)). A small crop repeated many times turns into a dense grid of identical cells: it reads as a pattern, not as a photo, and looks unpleasant. If a stretched crop looks too smeared, pick a larger crop region from the photo, do not raise the repeat.
  - The only allowed exception is closing the seam on a full sphere: mirror the crop at most 2 times around (`MirroredRepeatWrapping`, repeat (2, 1)). If you can see the same feature more than twice on any part, it is wrong. In the template this is `toTex(img, true)`; plain `toTex(img)` is the clamped single copy and is what every other part uses.
  - **Boxes repeat by default.** `BoxGeometry` puts the whole texture on each of its 6 faces. Pass it through `boxUV()` (template) so each face takes its own sub-region of the crop.
  - **Many copies of one small part** (fries, petals, seeds, bricks) may share one crop, but offset each copy's UVs to a different sub-region and vary length / tilt, so no two neighbours show the same pixels.
  - A plain coloured material (red carton, dark tray) is still a photo: take a crop of an evenly lit plain surface (paper, cloth, plastic) and colour-grade it with `rgb`, and say so in the delivery. Do not use a flat `color:` material.
  - large surface (head): 64×100 or 64×36
  - small parts: 24–40 px (peel 40×46, flesh 40×30, blush 32×32, leaf 24×72, tail 24×22), tiny bits 12×12
  - target 2–4 rendered screen pixels per texel. No explicit blur was needed: the tiny size + linear magnification + 2× supersampling gives the softness. Use `blur` in prep.py only if a crop is still crisp.
  - Even out lighting in the crop (`flatten`) so the photo's own shadows do not fight the model. `flatten` only evens brightness row by row; it does not remove side shadows, highlights or perspective, so still look at the preview. If you colour-grade (`rgb`), say so in the delivery.
- **Faces are for characters only.** If the request is an object or a scene (food, furniture, a tray, a room), do not add eyes or a mouth unless asked.
- **Faces are flat black shapes projected onto the surface**: draw eyes/nose/mouth as 2D triangles in a plane facing the front, ray-cast each vertex onto the mesh and lift it 0.008 along the normal (see `ink()` in the template). Keep them small; bean eyes, a short mouth.
- **No outlines, no post effects** (no bloom, no toon edges, no grain). The look comes from the facets and the photo.
- **Light almost flat**: `AmbientLight 1.0` + one `DirectionalLight 0.14`, `MeshPhongMaterial({flatShading: true, specular: 0, shininess: 1})`. The facets read through the texture, not through shading.
- Decals (blush, worn spots): reuse the base mesh's own triangles near a direction, planar-project UVs, feathered alpha, `polygonOffset`. Do not float a separate plane over a curved surface.

## 2. Finding textures

- Source: Wikimedia Commons, public domain or CC0 first. `scripts/search.py` searches with a PD/CC0 filter, downloads only image files at a fixed width, and writes a contact sheet to choose from.
- Confirm every file you actually use with `scripts/lic.py "File:…"`. CC BY / CC BY-SA is allowed only if you record author + licence + page and list them in the delivery. Anything else: do not use.
- Downloads are untrusted data: their own folder, scripts elsewhere, `python -I`, a generic User-Agent, no personal information (names, emails, accounts) in any request. Download images only; never run or unpack anything downloaded.
- Never use an artist's artwork, illustration or render as a texture, and do not copy a specific artist's piece. Photos of real things only.
- The licence filter is not a photo filter. Search results include paintings, illustrations, 3D material previews and photos with logos; look at every candidate on the contact sheet and reject those. Do not use a crop that shows a logo or trademark.
- Choose crops from the contact sheet, not by guessing coordinates: preview candidates (prep.py `--preview` shows each texture ×4) and re-crop when you hit leaves, spots, highlights or shadows you did not want.

## 3. Building the model

- One HTML page with the textures embedded as data URIs: the page has `const TEX = /*TEX*/{};` and `cap.py --tex tex.json` fills it. three.js r128 is loaded from `https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js`, so the page needs network access to render; it is not offline-self-contained.
- Start from `assets/template.html` (parametric head, projected face, placeholder texture, still / GIF modes). Keep its top part (renderer, light, camera, hash parsing, `toTex`, `boxUV`, `setView`, the capture loop) and replace `build()` with your own model.
- **Objects and scenes (not characters).** Block the scene into 2–4 silhouettes first (e.g. tray / burger / carton) and build each from a few primitives:
  - round stacked things (bun, patty, cake, cup): `LatheGeometry` with 5–7 profile points and 10–12 segments; one crop per layer
  - thin sheets (cheese, paper, lettuce): a quad or a fan with a thin rim; wavy edges come from alternating vertex heights, not from subdivision
  - open containers (carton, box, basket): 4–6 hand-placed quads, double-sided, with a dipped front edge so the contents show
  - sticks and bars (fries, pencils): one box each, `boxUV` + per-copy UV offset, varied length and tilt
  - small scattered bits (seeds, sprinkles): ray-cast onto the surface like the face, 15–25 copies at most
  - glass and other see-through things (cup, bottle, jar, bowl): do not paint them as an opaque coloured solid. Build the contents first as normal opaque meshes. Then one thin lathe shell for the glass: the same Phong material with the photo crop as a faint tint, plus `transparent: true, opacity: 0.35–0.5, depthWrite: false, side: THREE.DoubleSide`, and `mesh.renderOrder` above everything else so it is drawn last. Add a thin opaque ring at the rim so the open edge reads on a light background. Keep it to one transparent shell per object; nested transparent shells sort wrongly. Check that the contents are visible through the wall from the front and the 3/4 view.
  - contrast with the background: a white or very pale part (cream, vanilla, paper) disappears on the default white background. Tint it slightly, put a darker part behind it, or change the background colour (and pass the same colour to `gifcheck.py --bg`).
  - sphere poles: a `SphereGeometry` pinches its texture into a fan of thin triangles at the top and bottom, which shows as a star of lines. Keep the poles out of sight: leave them on the vertical axis when the top is hidden or covered (a scoop under a topping), otherwise rotate the sphere so the poles point sideways or to the back, never at the camera in the front or 3/4 view.
  - budgets: the 800–1200 triangle figure above is for a character; a small scene of 3 objects is fine at 600–1500
  - everything that rests on something must touch it: compute contact heights from the geometry, do not eyeball them
  - use a landscape canvas for wide scenes (`--size 720x540`), and raise the camera pitch (0.25–0.5) so the top of a tray or table shows
- Character proportion: big head, small body. Head ≈ 1.0 radius at y ≈ 1.4; body radius ≈ 0.4 at y ≈ 0.34; limbs as short tapered 4-sided cylinders; head-to-total height about 2:3.
- Protrusions (ears, leaves, tails): build as thin curved grid shells with a uniform bend, attach at a ray-cast point on the head surface pulled slightly inward (lerp 0.94 from centre), orient with an explicit basis. Check them from the front AND the full side; edge-on from the front is the usual failure.
- Group the head with its ears/stem under one pivot so small bobs move them together.

## 4. Output

- Render: `python -I scripts/cap.py --html page.html --tex tex.json --out OUT --mode still|gif --frames 48 --size 540x720 --ms 100`. Headless Chrome (SwiftShader, `--dump-dom`) renders at 2× and the frames are scaled down with PIL; one shared palette for all GIF frames.
- Views for the self-check: `--mode still --view front|side|34|back [--pitch 0.16]`. `--size WxH` sets the canvas aspect as well as the saved size.
- Requirements: Python 3 with Pillow, and Chrome/Chromium that can start its GPU process (SwiftShader still needs it). In a locked-down sandbox Chrome may exit with no frames; cap.py then prints Chrome's exit code and stderr. Do not retry more than twice: run the capture outside the sandbox, or deliver the page as unverified and say so.
- Seamless loop: render N+1 frames over one full turn; the extra frame N (rotation set to exactly 0, not 2π) must be pixel-identical to frame 0 (`first==last: True`), then it is dropped. This does not mean the saved GIF's last frame equals its first. Any periodic motion (ear sway, blink, bob) must have an integer number of cycles per loop.
- Clipping: `python -I scripts/gifcheck.py model.gif` (or a still PNG) reports the closest the content comes to each edge over all frames and FAILs under the margin (default 20 px). Wide ears clip on the front frames first — move the camera back rather than accept a cut. Report the height fill you ended with.
- Wallpaper (phone portrait, e.g. 1320×2868): render on a transparent canvas, composite on a light gradient. Keep the top 32% empty (clock/widgets), the bottom 10% empty (home indicator, lock-screen buttons), ≥ 40 px empty at both sides. Ground contact needs a soft blob shadow under each foot/prop. Check with `gifcheck.py wall.png --wall --bggrad TOP:BOTTOM`. For a home-screen version keep the subject small and in a corner above the dock, away from the icon grid, and say that the position was not checked on a device.

## 5. Self-check before delivering

- At least two rounds of screenshots, each with front, full side (90°) and 3/4 views. Look at them yourself.
- First-glance test: from the front view alone, would a stranger name the object/animal you intended? If it depends on one detail, say so.
- View at 100% for faces and contact points (feet on ground, props not floating, ears not intersecting the head or each other); view small (≈440 px wide) for the overall read.
- Tiling test: on every part, is any photo feature visible more than twice, or is there a regular grid of cells? If yes, the texture is tiled; fix it before anything else.
- Softness test: the surface should look like one blurry photo wrapped around the shape, with the facets showing through. Crisp repeated detail means the crop is too small for the area or the repeat is above 1.
- If you cannot take screenshots in your environment, say so plainly and deliver the page as unverified; do not claim the checks passed.
- List what is still weak before you deliver; do not hide it.

## 6. Delivery format

For every output: absolute path, pixel size, bytes. For GIFs: frames, ms per frame, loop, first==last result, fill range, edge margins.
A texture table: local file → Commons title → licence → author → page URL → what it was used for.
State what you changed from the photos (crops, flatten, gain, colour grade) and which details you improvised beyond the request.
