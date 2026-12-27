"""Checks a finished video frame by frame. python check.py <video> [--cuts 120,204,...]
Prints size, length and sound level, then every place that looks wrong: a jump that is not a listed cut, frozen or black pictures, flicker."""
import json, re, subprocess, sys, numpy as np
v = sys.argv[1]; cuts = [int(x) for x in sys.argv[sys.argv.index("--cuts") + 1].split(",")] if "--cuts" in sys.argv else []
j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v], capture_output=True, text=True).stdout); s = {x["codec_type"]: x for x in j["streams"]}; vs = s["video"]; a, b = vs["r_frame_rate"].split("/"); fps = int(a) / int(b)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", "scale=160:90:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160, 3).astype(np.float32); n = len(F); d = np.r_[0, np.abs(F[1:] - F[:-1]).mean((1, 2, 3))]; y = F.mean((1, 2, 3))
print(f"{vs['width']}x{vs['height']}  {fps:g} fps  {n} frames  {n / fps:.2f} s  {int(j['format']['size']) / 1e6:.0f} MB  {vs.get('pix_fmt')}")
bad = 0
def say(t, fs):
    global bad
    if fs: bad += 1; print(f"  LOOK  {t}: " + ", ".join(f"{f} ({f / fps:.2f}s)" for f in fs[:14]) + (" ..." if len(fs) > 14 else ""))
    else: print(f"  ok    {t}: none")
jump = [i for i in range(1, n) if d[i] > 5 and d[i] > 2.6 * max([d[k] for k in range(max(1, i - 5), min(n, i + 6)) if k != i] or [0]) and not any(abs(i - c) <= 1 for c in cuts)]
say("jumps that are not a listed cut", jump); say("frozen (3 or more identical pictures)", [i for i in range(3, n) if d[i - 2:i + 1].max() < .02 and y[i] > 3])
say("black inside the video", [i for i in range(int(fps), n - int(fps)) if y[i] < 3]); t = y[1:-1] - (y[:-2] + y[2:]) / 2; say("one-frame flashes", [i + 1 for i in range(len(t)) if abs(t[i]) > 6 and not any(abs(i + 1 - c) <= 1 for c in cuts)])
if "audio" in s:
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e); L = float(s["audio"].get("duration", 0)); print(f"  sound: {I[-1]} LUFS, peak {P[-1]} dBFS, {L:.2f} s"); bad += float(P[-1]) > -.3
else: print("  no sound track")
print("CLEAN" if not bad else "Look at the frames above before sending: a fast move can be innocent, a cut in a one-shot is not.")
