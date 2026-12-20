import io, os, re
ROOT = os.environ.get("LXROOT") or "."
p = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
s = io.open(p, encoding="utf-8").read()

old = '        // v82: one full-screen touch layer, long press anywhere hides glow, release restores\n        final int[][] boxes = {{0, 0, w, h}};'
new = '        // v84: roll back to three narrow edge strips (v80 behaviour); the full-screen\n        // layer swallowed every tap on the head unit\n        final int[][] boxes = {{0, 0, side, h}, {w - side, 0, side, h},\n                {0, h - bottom, w, bottom}};'
if old not in s:
    raise SystemExit("v84 anchor missing: boxes")
s = s.replace(old, new, 1)

old2 = '                        H.postDelayed(hold, 420);'
new2 = '                        H.postDelayed(hold, 380);'
if old2 in s:
    s = s.replace(old2, new2, 1)
io.open(p, "w", encoding="utf-8").write(s)

g = os.path.join(ROOT, "app/build.gradle")
t = io.open(g, encoding="utf-8").read()
t2 = re.sub(r"versionCode\s+56", "versionCode 57", t, count=1)
t2 = re.sub(r'versionName\s+"6\.6"', 'versionName "6.7"', t2, count=1)
if t2 == t:
    raise SystemExit("v84 anchor missing: gradle version")
io.open(g, "w", encoding="utf-8").write(t2)
print("v84 -> 57 / 6.7 (edge strips restored)")
