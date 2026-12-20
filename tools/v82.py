import io, os, re, sys
ROOT = os.environ.get("LXROOT") or "."
svc = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
s = io.open(svc, encoding="utf-8").read()

old = '        final int[][] boxes = {{0, 0, side, h}, {w - side, 0, side, h},\n                {0, h - bottom, w, bottom}};'
new = '        // v82: one full-screen touch layer, long press anywhere hides glow, release restores\n        final int[][] boxes = {{0, 0, w, h}};'
if old not in s:
    raise SystemExit("v82 anchor missing: boxes")
s = s.replace(old, new, 1)

old2 = '                        H.postDelayed(hold, 380);'
new2 = '                        H.postDelayed(hold, 420);'
if old2 in s:
    s = s.replace(old2, new2, 1)
io.open(svc, "w", encoding="utf-8").write(s)

g = os.path.join(ROOT, "app/build.gradle")
t = io.open(g, encoding="utf-8").read()
t2 = re.sub(r"versionCode\s+54", "versionCode 55", t, count=1)
t2 = re.sub(r'versionName\s+"6\.4"', 'versionName "6.5"', t2, count=1)
if t2 == t:
    raise SystemExit("v82 anchor missing: gradle version")
io.open(g, "w", encoding="utf-8").write(t2)
print("v82 -> 55 / 6.5 (full-screen long press for glow)")
