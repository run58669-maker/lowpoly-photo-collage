# lowpoly-photo-collage

An agent skill (Claude Code, Codex, Muse, or any agent that can read a folder of instructions and run Python) for making small low-poly objects and mascots textured with tiny crops of real photos, the soft, slightly crude PS1-era collage look, and rendering them as stills, seamless turnaround GIFs, or phone wallpapers. Everything runs locally: three.js r128 in a single HTML page, headless Chrome for frames, Python + Pillow for cropping, GIFs and checks. Textures come from public-domain / CC0 photos on Wikimedia Commons. The style is inspired by low-poly photo-collage works seen on X.

| | | | |
|---|---|---|---|
| ![newspaper](examples/newspaper.gif) | ![pool](examples/pool.gif) | ![space](examples/space.gif) | ![mandarin dog](examples/mandarin-dog.gif) |

![meal](examples/meal.gif)

Example outputs; texture sources are listed in [examples/CREDITS.md](examples/CREDITS.md). The meal was modelled by a different model (GPT) that was given only this repository, as a test of the instructions; objects and scenes are covered in SKILL.md section 3.

**Install.** Claude Code: copy the `lowpoly-photo-collage` folder into `~/.claude/skills/` (or a project's `.claude/skills/`). Codex, Muse or any other agent: put the folder where the agent can read it and tell it to follow `SKILL.md`; nothing in the instructions or scripts depends on a particular model. Requirements: Python 3 with Pillow, and Google Chrome or Chromium (set `CHROME_PATH` if it is not in a standard place). The page loads three.js from cdnjs, so rendering needs network access once per run.

**Use.** Ask your agent things like:
- "Make a low-poly teapot character with photo textures from Commons, and a 48-frame turnaround GIF."
- "ローポリで新聞を読む小さなキャラを作って、正面・横・3/4 のスクショを見せて。"
- "Put the low-poly mascot on a 1320×2868 lock-screen wallpaper, keep the clock area empty."
To try the pipeline without downloading anything: `python -I scripts/cap.py --html assets/template.html --out out --mode gif --frames 48`, then `python -I scripts/gifcheck.py out/model.gif`.

**Licence.** Scripts and the template: public domain (The Unlicense), no attribution needed. No source photos are bundled (the example GIFs carry the credits in `examples/CREDITS.md`); every texture you download keeps its own licence (public domain / CC0, or CC BY with the attribution recorded by `scripts/lic.py`), and you are responsible for crediting it when you share results.
