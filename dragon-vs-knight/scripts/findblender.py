"""Finds Blender: the BLENDER environment variable, then PATH, then the usual install folders (newest first)."""
import glob, os, re, shutil, sys
def blender():
    e = os.environ.get("BLENDER")
    if e and os.path.exists(e): return e
    c = []
    for p in (r"C:\Program Files\Blender Foundation\Blender *\blender.exe", "/Applications/Blender*.app/Contents/MacOS/Blender", "/opt/blender*/blender", os.path.expanduser("~/blender*/blender")): c += glob.glob(p)
    c.sort(key=lambda p: [int(x) for x in re.findall(r"\d+", p)], reverse=True)
    if c: return c[0]
    w = shutil.which("blender")
    if w: return w
    raise SystemExit("Blender not found. Install it from blender.org, or set BLENDER to the full path of the program.")
if __name__ == "__main__": print(blender())
