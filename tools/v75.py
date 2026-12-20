#!/usr/bin/env python3
# v75 桌面歌词三行（1/2/3 行）+ 歌词锁（锁定后不吃触摸、浮出解锁胶囊）
import io, os, re

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISL = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
MAI = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/MainActivity.java")
GRA = os.path.join(ROOT, "app/build.gradle")


def cut(path, old, new):
    s = io.open(path, encoding="utf-8").read()
    if new.strip() and new in s:
        return
    if old not in s:
        raise SystemExit("v75 anchor missing in %s: %r" % (os.path.basename(path), old[:70]))
    io.open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))


PREV = '''    public static String sLrc() {
        return inst == null ? "" : inst.lrcNow();
    }

    /** 悬浮歌词多行取词：off=-1 上一句，1 下一句；越界返回空串。 */
    public static String sLrcAt(int off) {
        MainActivity a = inst;
        if (a == null) return "";
        try {
            int i = a.lrcCur + off;
            if (i < 0 || i >= a.lrcTx.size()) return "";
            String s = a.lrcTx.get(i);
            return s == null ? "" : s.trim();
        } catch (Throwable t) {
            return "";
        }
    }
'''

ROWS = '''        root.addView(rowLc);
        LinearLayout rowLc2 = row();
        final Button bLines = btn("\\u6b4c\\u8bcd 1 \\u884c", null);
        bLines.setText("\\u6b4c\\u8bcd " + p.getInt("island_lines", 1) + " \\u884c");
        bLines.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                int n = p.getInt("island_lines", 1) + 1;
                if (n > 3) n = 1;
                p.edit().putInt("island_lines", n).apply();
                bLines.setText("\\u6b4c\\u8bcd " + n + " \\u884c");
                IslandService.refreshPrefs();
                toast(n == 1 ? "\\u53ea\\u663e\\u793a\\u5f53\\u524d\\u53e5"
                        : (n == 2 ? "\\u663e\\u793a 2 \\u884c" : "\\u663e\\u793a 3 \\u884c"));
            }
        });
        rowLc2.addView(bLines, lp1());
        rowLc2.addView(btn("\\u6b4c\\u8bcd\\u9501", new View.OnClickListener() {
            public void onClick(View v) { IslandService.toggleLock(); }
        }), lp1());
        root.addView(rowLc2);
'''

cut(MAI, '    public static String sLrc() {\n        return inst == null ? "" : inst.lrcNow();\n    }\n', PREV)
cut(MAI, '        root.addView(rowLc);\n', ROWS)

FIELDS = '''    private boolean glowAdded;
    private TextView lockTv;
    private View lockChip;
    private boolean locked;
'''
cut(ISL, '    private boolean glowAdded;\n', FIELDS)

TOPROW = '''        lrcTv = new WaveLrcView(this);
        lrcTv.setMaxWidthPx((int) (screenW() * 0.80f));
        LinearLayout topRow = new LinearLayout(this);
        topRow.setOrientation(LinearLayout.HORIZONTAL);
        topRow.setGravity(Gravity.CENTER_VERTICAL);
        topRow.addView(lrcTv);
        lockTv = new TextView(this);
        lockTv.setText("\\uD83D\\uDD13");
        lockTv.setTextSize(12);
        lockTv.setTextColor(0x77E9EDF9);
        lockTv.setGravity(Gravity.CENTER);
        lockTv.setPadding(dp(7), dp(3), dp(3), dp(3));
        lockTv.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setLocked(!locked); }
        });
        topRow.addView(lockTv);
        root.addView(topRow);
        attachDrag();
'''
cut(ISL,
    '        lrcTv = new WaveLrcView(this);\n'
    '        lrcTv.setMaxWidthPx((int) (screenW() * 0.88f));\n'
    '        root.addView(lrcTv);\n'
    '        attachDrag();\n', TOPROW)

LOCK = '''    public static void refreshPrefs() {
        if (me != null) me.applyPrefs();
    }

    public static void toggleLock() {
        if (me != null) me.setLocked(!me.locked);
    }

    /** 锁定后歌词窗整块不吃触摸：不遮挡下方按键、不可拖动；另浮一个解锁胶囊。 */
    private void setLocked(boolean v) {
        locked = v;
        try {
            getSharedPreferences("lx", MODE_PRIVATE).edit()
                    .putBoolean("island_locked", v).apply();
        } catch (Throwable ignored) {
        }
        if (lockTv != null) lockTv.setText(v ? "\\uD83D\\uDD12" : "\\uD83D\\uDD13");
        if (curLp != null) {
            int bf = WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                    | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN;
            curLp.flags = v ? (bf | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE) : bf;
            try {
                if (attached && wm != null && root != null) wm.updateViewLayout(root, curLp);
            } catch (Throwable ignored) {
            }
        }
        if (v) {
            H.postDelayed(new Runnable() {
                public void run() { showChip(); }
            }, 160);
        } else {
            hideChip();
        }
    }

    private void showChip() {
        if (!locked || lockChip != null || wm == null || !attached) return;
        TextView t = new TextView(this);
        t.setText("\\uD83D\\uDD13 \\u89e3\\u9501");
        t.setTextSize(11);
        t.setTextColor(0xFFE9EDF9);
        t.setGravity(Gravity.CENTER);
        GradientDrawable g = new GradientDrawable();
        g.setCornerRadius(dp(16));
        g.setColor(0xCC151726);
        g.setStroke(dp(1), 0x55FFFFFF);
        t.setBackground(g);
        t.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setLocked(false); }
        });
        int type = Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(dp(78), dp(30), type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.LEFT;
        int rw = root != null ? root.getWidth() : 0;
        int bx = curLp != null ? curLp.x : 0;
        int by = curLp != null ? curLp.y : statusBar();
        int x = bx + (rw > 0 ? rw - dp(84) : dp(180));
        p.x = Math.max(0, Math.min(x, screenW() - dp(78)));
        p.y = Math.max(statusBar(), by + dp(6));
        try {
            wm.addView(t, p);
            lockChip = t;
        } catch (Throwable ignored) {
        }
    }

    private void hideChip() {
        if (lockChip != null && wm != null) {
            try { wm.removeView(lockChip); } catch (Throwable ignored) {}
        }
        lockChip = null;
    }
'''
cut(ISL, '    public static void refreshPrefs() {\n        if (me != null) me.applyPrefs();\n    }\n', LOCK)

cut(ISL, '            attached = true;\n            if (!H.hasCallbacks(tick)) H.post(tick);\n',
    '''            attached = true;
            if (!H.hasCallbacks(tick)) H.post(tick);
            try {
                setLocked(getSharedPreferences("lx", MODE_PRIVATE)
                        .getBoolean("island_locked", false));
            } catch (Throwable ignored) {
            }
''')

cut(ISL, '        try { wm.removeView(root); } catch (Throwable ignored) {}\n        attached = false;\n',
    '''        hideChip();
        try { wm.removeView(root); } catch (Throwable ignored) {}
        attached = false;
''')

cut(ISL,
    '        boolean hasLrc = l.trim().length() > 0;\n'
    '        String t = MainActivity.sTitle();\n'
    '        lrcTv.setLrcText(hasLrc ? l : t);\n',
    '''        boolean hasLrc = l.trim().length() > 0;
        String t = MainActivity.sTitle();
        int lines = 1;
        try {
            lines = getSharedPreferences("lx", MODE_PRIVATE).getInt("island_lines", 1);
        } catch (Throwable ignored) {
        }
        if (hasLrc && lines > 1) {
            lrcTv.setSideLines(lines >= 3 ? MainActivity.sLrcAt(-1) : "",
                    MainActivity.sLrcAt(1));
        } else {
            lrcTv.setSideLines("", "");
        }
        lrcTv.setLrcText(hasLrc ? l : t);
''')

cut(ISL, '        private String text = "";\n',
    '''        private String text = "";
        private String prevTxt = "";
        private String nextTxt = "";
''')

SIDE = '''        void setPastColor(int c) { pastColor = c; invalidate(); }

        void setSideLines(String p, String n) {
            String a = p == null ? "" : p.trim();
            String b = n == null ? "" : n.trim();
            if (a.equals(prevTxt) && b.equals(nextTxt)) return;
            prevTxt = a;
            nextTxt = b;
            requestLayout();
            invalidate();
        }

        private void drawSide(Canvas c, String s, float cy, int color, float alpha) {
            if (s == null || s.length() == 0) return;
            paint.setTextSize(textPx * 0.62f);
            paint.setColor(withAlpha(color, (int) (165 * alpha)));
            paint.setShadowLayer(2 * density, 0, 0, 0x99000000);
            float tw = paint.measureText(s);
            float bx = (getWidth() - tw) / 2f;
            float by = cy - (paint.ascent() + paint.descent()) / 2f;
            c.drawText(s, bx, by, paint);
            paint.setTextSize(textPx);
            paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
        }
'''
cut(ISL, '        void setPastColor(int c) { pastColor = c; invalidate(); }\n', SIDE)

cut(ISL,
    '            int h = (int) (textPx * 2.1f + 22 * density);\n'
    '            setMeasuredDimension(w, h);\n',
    '''            if (prevTxt.length() > 0) {
                paint.setTextSize(textPx * 0.62f);
                need = Math.max(need, paint.measureText(prevTxt));
                paint.setTextSize(textPx);
            }
            if (nextTxt.length() > 0) {
                paint.setTextSize(textPx * 0.62f);
                need = Math.max(need, paint.measureText(nextTxt));
                paint.setTextSize(textPx);
            }
            w = (int) Math.min(need + 16 * density,
                    maxWidthPx > 0 ? maxWidthPx : need + 16 * density);
            float extra = 0f;
            if (prevTxt.length() > 0) extra += textPx * 0.62f * 1.42f;
            if (nextTxt.length() > 0) extra += textPx * 0.62f * 1.42f;
            int h = (int) (textPx * 2.1f + 22 * density + extra);
            setMeasuredDimension(w, h);
''')

cut(ISL,
    '            float total = lineWidth(text, act);\n'
    '            float x = (w - total) / 2f;\n'
    '            float base = h / 2f - (paint.ascent() + paint.descent()) / 2f;\n'
    '\n'
    '            drawGhost(canvas, text, base, p);\n',
    '''            float total = lineWidth(text, act);
            float x = (w - total) / 2f;
            float sideH = textPx * 0.62f * 1.42f;
            float curBox = textPx * 1.55f;
            boolean hp = prevTxt.length() > 0, hn = nextTxt.length() > 0;
            float blockH = curBox + (hp ? sideH : 0f) + (hn ? sideH : 0f);
            float top = Math.max(0f, (h - blockH) / 2f);
            float yCur = top + (hp ? sideH : 0f);
            float base = yCur + curBox / 2f - (paint.ascent() + paint.descent()) / 2f;
            if (hp) drawSide(canvas, prevTxt, top + sideH / 2f, pastColor, 0.95f);
            if (hn) drawSide(canvas, nextTxt, yCur + curBox + sideH / 2f, baseColor, 0.80f);

            drawGhost(canvas, text, base, p);
''')

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 48", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.8"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v75 -> 48 / 5.8")
