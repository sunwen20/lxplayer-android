#!/usr/bin/env python3
import io, os, re

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISL = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRA = os.path.join(ROOT, "app/build.gradle")
s = io.open(ISL, encoding="utf-8").read()

if "private View[] edgeVs;" not in s:
    anchor = "    private LightGlowView glow;\n"
    if anchor not in s:
        raise SystemExit("v80: glow field anchor missing")
    s = s.replace(anchor, anchor + "    private View[] edgeVs;\n", 1)

if "addEdges();" not in s:
    a1 = ("                wm.addView(glow, glowLp());\n"
          "                glowAdded = true;\n")
    if a1 not in s:
        raise SystemExit("v80: syncGlow anchor missing")
    s = s.replace(a1, a1 + "                addEdges();\n", 1)
    a2 = "        glowAdded = false;\n"
    if a2 not in s:
        raise SystemExit("v80: stopGlow anchor missing")
    s = s.replace(a2, "        glowAdded = false;\n        removeEdges();\n", 1)

methods = r'''    /** v80: three narrow edge strips, long press hides glow, release restores. */
    private void addEdges() {
        if (edgeVs != null || wm == null) return;
        int w = screenW();
        int h = getResources().getDisplayMetrics().heightPixels;
        int side = dp(26);
        int bottom = dp(34);
        int type = Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        final int[][] boxes = {{0, 0, side, h}, {w - side, 0, side, h},
                {0, h - bottom, w, bottom}};
        edgeVs = new View[boxes.length];
        for (int i = 0; i < boxes.length; i++) {
            final View v = new View(this);
            v.setOnTouchListener(new View.OnTouchListener() {
                private final Runnable hold = new Runnable() {
                    public void run() {
                        hideGlow(true);
                    }
                };
                public boolean onTouch(View view, MotionEvent e) {
                    int a = e.getActionMasked();
                    if (a == MotionEvent.ACTION_DOWN) {
                        H.removeCallbacks(hold);
                        H.postDelayed(hold, 380);
                        return true;
                    }
                    if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                        H.removeCallbacks(hold);
                        hideGlow(false);
                        return true;
                    }
                    return true;
                }
            });
            WindowManager.LayoutParams p = new WindowManager.LayoutParams(boxes[i][2],
                    boxes[i][3], type,
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                            | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN
                            | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                    PixelFormat.TRANSLUCENT);
            p.gravity = Gravity.TOP | Gravity.LEFT;
            p.x = boxes[i][0];
            p.y = boxes[i][1];
            try {
                wm.addView(v, p);
                edgeVs[i] = v;
            } catch (Throwable ignored) {
            }
        }
    }

    private void removeEdges() {
        if (edgeVs == null) return;
        for (int i = 0; i < edgeVs.length; i++) {
            if (edgeVs[i] != null && wm != null) {
                try {
                    wm.removeView(edgeVs[i]);
                } catch (Throwable ignored) {
                }
            }
        }
        edgeVs = null;
    }

'''
anchor_lp = "    private WindowManager.LayoutParams glowLp() {\n"
if "private void addEdges()" not in s:
    if anchor_lp not in s:
        raise SystemExit("v80: glowLp anchor missing")
    s = s.replace(anchor_lp, methods + anchor_lp, 1)

io.open(ISL, "w", encoding="utf-8").write(s)

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 53", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "6.3"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v80 -> 53 / 6.3 (edge long-press)")
