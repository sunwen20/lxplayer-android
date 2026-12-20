#!/usr/bin/env python3
# v78: \u5c4f\u5e55\u62fe\u97f3\u706f\u964d\u4eae\u5ea6 + \u5e94\u7528\u5185\u957f\u6309\u4efb\u610f\u5904\u9690\u85cf\u3001\u677e\u624b\u6062\u590d
import io, os, re, sys

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer")
MAI = os.path.join(JAVA, "MainActivity.java")
ISL = os.path.join(JAVA, "IslandService.java")
GRA = os.path.join(ROOT, "app/build.gradle")

m = io.open(MAI, encoding="utf-8").read()
s = io.open(ISL, encoding="utf-8").read()

anchor_svc = ("    private void hideGlow(boolean hide) {\n"
              "        if (glow != null && glowAdded) glow.setDim(hide);\n"
              "    }\n")
if "public static void pulseGlow(" not in s:
    if anchor_svc not in s:
        raise SystemExit("v78: hideGlow anchor missing")
    s = s.replace(anchor_svc, anchor_svc +
                  "\n    /** v78: for MainActivity long press */\n"
                  "    public static void pulseGlow(boolean hide) {\n"
                  "        if (me != null) me.hideGlow(hide);\n"
                  "    }\n", 1)

pairs = [
    ("            float a = Math.min(1f, 0.16f + lv * 2.6f * (0.70f + 0.50f * br)) * dim;",
     "            float a = Math.min(0.58f, 0.08f + lv * 1.50f * (0.62f + 0.40f * br)) * dim;"),
    ("new int[]{ga(c1, (int) (95 * a)), ga(c2, (int) (42 * a)), 0x00000000}",
     "new int[]{ga(c1, (int) (58 * a)), ga(c2, (int) (24 * a)), 0x00000000}"),
    ("            float band = 70 * dens * (0.55f + 0.75f * a);",
     "            float band = 50 * dens * (0.55f + 0.65f * a);"),
    ("            gp.setAlpha((int) (a * 225));",
     "            gp.setAlpha((int) (a * 115));"),
    ("                pp.setAlpha((int) (255 * Math.min(1f, (0.10f + lv * 0.55f) * dim)));",
     "                pp.setAlpha((int) (255 * Math.min(1f, (0.05f + lv * 0.28f) * dim)));"),
    ("                bp.setAlpha((int) (255 * Math.min(1f, (0.35f + 0.65f * v) * a)));",
     "                bp.setAlpha((int) (255 * Math.min(1f, (0.26f + 0.56f * v) * a)));"),
    ("            float bh = h * 0.17f;", "            float bh = h * 0.14f;"),
    ("            dim += (dimT - dim) * 0.12f;",
     "            dim += (dimT - dim) * (dimT < dim ? 0.26f : 0.10f);"),
]
for a, b in pairs:
    if a in s:
        s = s.replace(a, b, 1)
    else:
        print("v78 warn: pattern not found ->", a[:48])

io.open(ISL, "w", encoding="utf-8").write(s)

anchor_mai = "    private int dp(int x) {\n"
block = ("    private float glowDx, glowDy;\n"
         "    private final Runnable glowHold = new Runnable() {\n"
         "        public void run() { IslandService.pulseGlow(true); }\n"
         "    };\n"
         "\n"
         "    @Override\n"
         "    public boolean dispatchTouchEvent(MotionEvent e) {\n"
         "        try {\n"
         "            int act = e.getActionMasked();\n"
         "            if (act == MotionEvent.ACTION_DOWN) {\n"
         "                glowDx = e.getRawX();\n"
         "                glowDy = e.getRawY();\n"
         "                ui.removeCallbacks(glowHold);\n"
         "                ui.postDelayed(glowHold, 450);\n"
         "            } else if (act == MotionEvent.ACTION_MOVE) {\n"
         "                if (Math.abs(e.getRawX() - glowDx) + Math.abs(e.getRawY() - glowDy) > dp(12)) {\n"
         "                    ui.removeCallbacks(glowHold);\n"
         "                    IslandService.pulseGlow(false);\n"
         "                }\n"
         "            } else if (act == MotionEvent.ACTION_UP || act == MotionEvent.ACTION_CANCEL) {\n"
         "                ui.removeCallbacks(glowHold);\n"
         "                IslandService.pulseGlow(false);\n"
         "            }\n"
         "        } catch (Throwable ignored) {\n"
         "        }\n"
         "        return super.dispatchTouchEvent(e);\n"
         "    }\n"
         "\n")
if "IslandService.pulseGlow(true)" not in m:
    if anchor_mai not in m:
        raise SystemExit("v78: dp anchor missing in MainActivity")
    m = m.replace(anchor_mai, block + anchor_mai, 1)
    io.open(MAI, "w", encoding="utf-8").write(m)
else:
    print("v78: MainActivity already patched")

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 51", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "6.1"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v78 -> 51 / 6.1 (dim glow + long-press hide)")
