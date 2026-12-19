# -*- coding: utf-8 -*-
"""v64: 大字歌词页(LyricsActivity)改成逐字变大变色跳动，和二级播放页一致。版本 4.7。"""
F = "app/src/main/java/com/local/lxplayer/LyricsActivity.java"
GRADLE = "app/build.gradle"

s = open(F, encoding="utf-8").read()

# ---------- 1. import ----------
a = "import android.graphics.Color;"
if a not in s:
    raise SystemExit("anchor fail [import]")
s = s.replace(a, "import android.graphics.Canvas;\n" + a + "\nimport android.graphics.Paint;", 1)

# ---------- 2. 字段类型 ----------
a = "    private final List<TextView> lines = new ArrayList<>();"
if a not in s:
    raise SystemExit("anchor fail [field]")
s = s.replace(a, "    private final List<LineView> lines = new ArrayList<>();")

# ---------- 3. 心跳 ----------
a = "        ui.post(tick);"
if a not in s:
    raise SystemExit("anchor fail [post tick]")
s = s.replace(a, "        ui.post(tick);\n        ui.post(lrcBeat);", 1)

a = "        ui.removeCallbacks(tick);"
if a not in s:
    raise SystemExit("anchor fail [remove tick]")
s = s.replace(a, "        ui.removeCallbacks(tick);\n        ui.removeCallbacks(lrcBeat);", 1)

# ---------- 4. build 用 LineView ----------
old = r'''        for (int i = 0; i < tx.size(); i++) {
            TextView v = new TextView(this);
            v.setText(tx.get(i).length() == 0 ? "\u266a" : tx.get(i));
            v.setTextColor(Color.rgb(120, 130, 160));
            v.setTextSize(18);
            v.setGravity(Gravity.CENTER);
            v.setPadding(dp(6), dp(10), dp(6), dp(10));
            box.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }'''
new = r'''        for (int i = 0; i < tx.size(); i++) {
            LineView v = new LineView(tx.get(i));
            box.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }
        ui.removeCallbacks(lrcBeat);
        ui.post(lrcBeat);'''
if old not in s:
    raise SystemExit("anchor fail [build loop]")
s = s.replace(old, new)

# ---------- 5. style 用 setState ----------
old = r'''        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            if (i == hi) {
                v.setTextColor(cNow);
                v.setTextSize(27);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
                v.setScaleX(1f);
                v.setScaleY(1f);
            } else {
                v.setTextColor(i < hi ? cPast : cFuture);
                v.setTextSize(18);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(i < hi ? 0.5f : 0.75f);
                v.setScaleX(1f);
                v.setScaleY(1f);
            }
        }'''
new = r'''        for (int i = 0; i < lines.size(); i++) {
            lines.get(i).setState(i == hi ? 1 : (i < hi ? 2 : 0), 0f);
        }'''
if old not in s:
    raise SystemExit("anchor fail [style loop]")
s = s.replace(old, new)

# ---------- 6. lrcBeat + LineView ----------
CODE = r'''    /** 80ms 心跳：把当前句的逐字进度和跳动相位刷到那一行。 */
    private final Runnable lrcBeat = new Runnable() {
        public void run() {
            if (hi >= 0 && hi < lines.size()) {
                LineView v = lines.get(hi);
                float f = MainActivity.sLineFrac();
                if (f >= 0f) v.frac = f;
                v.ph += 0.16f;
                v.invalidate();
            }
            ui.postDelayed(this, 80);
        }
    };

    /** 逐字歌词行：唱到哪个字，哪个字变大、变当前色并上下跳。 */
    private class LineView extends View {
        private String txt;
        private int st = 0;
        float frac = 0f;
        float ph = 0f;
        private final Paint pt = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        private int cNow, cPast, cFuture;

        LineView(String t) {
            super(LyricsActivity.this);
            txt = (t == null || t.length() == 0) ? "\u266a" : t;
            loadColors();
        }

        private void loadColors() {
            SharedPreferences sp = getSharedPreferences("lx", MODE_PRIVATE);
            cNow = sp.getInt("lrc_now", 0xFFFF6B85);
            cPast = sp.getInt("lrc_past", 0xFF7A86A8);
            cFuture = sp.getInt("lrc_future", 0xFFC4CCE6);
        }

        void setState(int s, float f) {
            st = s;
            if (f >= 0f) frac = f;
            loadColors();
            requestLayout();
            invalidate();
        }

        private float baseSize() {
            float sp = st == 1 ? 24f : 17f;
            return sp * getResources().getDisplayMetrics().scaledDensity;
        }

        protected void onMeasure(int wSpec, int hSpec) {
            int w = MeasureSpec.getSize(wSpec);
            int h = (int) (baseSize() * (st == 1 ? 2.05f : 1.75f));
            setMeasuredDimension(w, h);
        }

        protected void onDraw(Canvas cv) {
            int n = txt.length();
            if (n == 0) return;
            float b = baseSize();
            int avail = getWidth() - dp(14);
            pt.setTypeface(Typeface.DEFAULT_BOLD);
            pt.setTextSize(b);
            float[] ws = new float[n];
            float total = 0f;
            for (int i = 0; i < n; i++) {
                ws[i] = pt.measureText(txt, i, i + 1);
                total += ws[i];
            }
            float sc = (total > avail && total > 0f) ? avail / total : 1f;
            int act = -1;
            if (st == 1) {
                act = (int) (frac * n);
                if (act >= n) act = n - 1;
                if (act < 0) act = 0;
            }
            float x = (getWidth() - total * sc) / 2f;
            float cy = getHeight() / 2f;
            for (int i = 0; i < n; i++) {
                boolean on = (i == act);
                pt.setTextSize(b * sc * (on ? 1.34f : 1f));
                pt.setTypeface(on ? Typeface.DEFAULT_BOLD : Typeface.DEFAULT);
                int col = st == 1 ? (on ? cNow : (i < act ? cPast : cFuture))
                        : (st == 2 ? cPast : cFuture);
                pt.setColor(col);
                pt.setAlpha(st == 1 ? (i <= act ? 255 : 225) : (st == 2 ? 170 : 205));
                if (on) pt.setShadowLayer(dp(9), 0, 0, cNow);
                else pt.clearShadowLayer();
                Paint.FontMetrics fm = pt.getFontMetrics();
                float dy = on ? (float) (-(0.5 + 0.5 * Math.sin(ph * 2.6)) * b * sc * 0.32) : 0f;
                float by = cy - (fm.ascent + fm.descent) / 2f + dy;
                float cw = pt.measureText(txt, i, i + 1);
                cv.drawText(txt.substring(i, i + 1), x + (ws[i] * sc - cw) / 2f, by, pt);
                x += ws[i] * sc;
            }
            pt.clearShadowLayer();
        }
    }

'''
anchor = "    private void center(final int idx) {"
if anchor not in s:
    raise SystemExit("anchor fail [center]")
s = s.replace(anchor, CODE + anchor, 1)
open(F, "w", encoding="utf-8").write(s)

# ---------- 7. 版本 ----------
g = open(GRADLE, encoding="utf-8").read()
if "versionCode 36" not in g or "// v63" not in g:
    raise SystemExit("anchor fail [version]")
g = g.replace("        versionCode 36", "        versionCode 37")
g = g.replace('        versionName "4.6" // v63', '        versionName "4.7" // v64')
open(GRADLE, "w", encoding="utf-8").write(g)
print("v64 patched ok")
