"""Runs the film step by step, from the project folder. python scripts/build.py <step>
stills [shot[:frame,frame]] ...   quick pictures at half size, then one sheet: renders/sheet.png   (default: two or three from every shot; shot 6 needs the fire)
fire [quick]                      finds the mouth, then bakes the flames (quick: rough, one minute; film: about 15 minutes and 900 MB)
render [shots, e.g. 54321 or 6]   the real frames, into f/<shot>/ ; finished frames are kept, so it can be stopped and started
finish [out.mp4]                  sound, grade, cuts, then the check"""
import glob, os, re, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from findblender import blender
B = blender(); os.makedirs("renders", exist_ok=True); T0 = time.time(); LOOK = {1: "60,115", 2: "40,80", 3: "30,80", 4: "50,80", 5: "20,64", 6: "40,58"}
def say(*a): print(f"[{time.time() - T0:5.0f}s]", *a, flush=True)
def bl(script, *a, log="blender"):
    p = os.path.join("renders", log + ".log")
    with open(p, "w") as f: c = subprocess.run([B, "-b", "--factory-startup", "--python-exit-code", "3", "-P", os.path.join(H, script), "--", *map(str, a)], stdout=f, stderr=f).returncode
    t = open(p, errors="replace").read()
    if c or "Traceback" in t: print(t[-1800:]); raise SystemExit(f"{script} stopped; the whole log is {p}")
    return t
def py(s, *a): subprocess.run([sys.executable, os.path.join(H, s), *a], check=True)
def baked(): return bool(glob.glob(os.path.join(os.environ.get("FIRE_CACHE") or "cache", "dragonfire", "data", "*.vdb")))
step, rest = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
if step == "stills":
    want = [(int(x[0]), x[2:] or LOOK[int(x[0])]) for x in rest] or [(n, LOOK[n]) for n in range(1, 7) if n < 6 or baked()]; made = []
    for n, fr in want:
        bl("shots.py", n, "still", fr, 50, 24, log=f"s{n}"); raw = [f"renders/s{n}_{int(f):03d}.png" for f in fr.split(",")]
        for r in raw: g = r.replace(".png", "_graded.png"); py("assemble.py", "test", r, g); made.append(g)
        say("shot", n, "frames", fr)
    py("sheet.py", "renders/sheet.png", "2", *made); say("renders/sheet.png")
elif step == "fire":
    bl("t_mouth.py", log="mouth"); say("mouth path written"); t = bl("bake.py", *((96, 60, 75) if rest == ["quick"] else (185, 132, 75)), log="fire"); say(*(re.findall(r"BAKED \d+ \d+ s [\d.]+ MB", t) or ["no BAKED line, read renders/fire.log"]))
elif step == "render":
    for n in rest[0] if rest else "54321" + "6" * baked(): bl("shots.py", n, "render", log=f"r{n}"); say("shot", n, "has", len(glob.glob(f"f/{n}/*.png")), "frames")
elif step == "finish":
    out = rest[0] if rest else "dragon_and_knight.mp4"; py("audio.py"); py("assemble.py", "film", out); L = [120, 84, 96, 108, 72]; py("check.py", out, "--cuts", ",".join(str(sum(L[:i + 1])) for i in range(5)))
else: print(__doc__)
