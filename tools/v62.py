# -*- coding: utf-8 -*-
"""v62: 二级播放页歌词改逐字律动（唱到的字放大变色 + 上下跳）。"""
import os

NOW = "app/src/main/java/com/local/lxplayer/NowPlayingActivity.java"
GRADLE = "app/build.gradle"


def rep(s, old, new, tag):
    if s.count(old) != 1:
        raise SystemExit("anchor fail [%s] count=%d" % (tag, s.count(old)))
    return s.replace(old, new)


s = open(NOW, encoding="utf-8").read()

# 1) imports
s = rep(s, """import android.graphics.Bitmap;""",
        """import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;""", "imports")

# 2) lines 换成自绘行视图
s = rep(s, """    private final List<TextView> lines = new ArrayList<>();""",
        """    private final List<LineView> lines = new ArrayList<>();""", "lines-type")

# 3) 80ms 律动节拍
s = rep(s, """    private final Runnable tick = new Runnable() {""",
        """    private final Runnable lrcBeat = new Runnable() {
        public void run() {
            if (hi >= 0 && hi < lines.size()) {
                LineView v = lines.get(hi);
                v.frac = MainActivity.sLineFrac();
                v.ph += 0.26f;
                v.invalidate();
            }
            ui.postDelayed(this, 80);
        }
    };

    private final Runnable tick = new Runnable() {""", "lrc-beat")

s = rep(s, """        setContentView(buildUi());
        ui.post(tick);""", """        setContentView(buildUi());
        ui.post(tick);
        ui.post(lrcBeat);""", "beat-start")

s = rep(s, """        ui.removeCallbacks(tick);
        super.onDestroy();""", """        ui.removeCallbacks(tick);
        ui.removeCallbacks(lrcBeat);
        super.onDestroy();""", "beat-stop")

# 4) 重建歌词行
s = rep(s, """        for (int i = 0; i < tx.size(); i++) {
            TextView v = new TextView(this);
            v.setText(tx.get(i).length() == 0 ? "♪" : tx.get(i));
            v.setTextColor(0xFFC7CEE6);
            v.setTextSize(15);
            v.setGravity(Gravity.CENTER);
            v.setPadding(dp(8), dp(10), dp(8), dp(10));
            lyricBox.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }""", """        SharedPreferences spc = getSharedPreferences("lx", MODE_PRIVATE);
        int cN = spc.getInt("lrc_now", 0xFFFF6B85);
        int cP = spc.getInt("lrc_past", 0xFF7A86A8);
        int cF = spc.getInt("lrc_future", 0xFFC4CCE6);
        for (int i = 0; i < tx.size(); i++) {
            LineView v = new LineView();
            v.colors(cN, cP, cF);
            v.line = tx.get(i).length() == 0 ? "♪" : tx.get(i);
            v.setState(2, 15f);
            lyricBox.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }""", "rebuild-rows")

# 5) 高亮状态
s = rep(s, """        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            if (i == idx) {
                v.setTextColor(cNow);
                v.setTextSize(20);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else {
                v.setTextColor(i < idx ? cPast : cFuture);
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(i < idx ? 0.55f : 0.92f);
            }
        }""", """        for (int i = 0; i < lines.size(); i++) {
            LineView v = lines.get(i);
            v.colors(cNow, cPast, cFuture);
            v.frac = -1f;
            v.setState(i == idx ? 1 : (i < idx ? 0 : 2), i == idx ? 20f : 15f);
        }""", "style-lines")

# 6) 滚动取行
s = rep(s, """        TextView v = lines.get(idx);""", """        LineView v = lines.get(idx);""", "scroll-line")

# 7) 自绘行视图
s = rep(s, """    private void loadCover(final Track t) {""", """    private int withA(int c, int a) {
        return (c & 0x00FFFFFF) | (a << 24);
    }

    /** 单行歌词：唱到的字放大、变色、上下跳。 */
    private class LineView extends View {
        String line = "";
        int st = 2;
        float sizeSp = 15f;
        float frac = -1f, ph = 0f;
        int cN = 0xFFFF6B85, cP = 0xFF7A86A8, cF = 0xFFC4CCE6;
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float dens = getResources().getDisplayMetrics().density;
        private final float spScale = getResources().getDisplayMetrics().scaledDensity;

        LineView() {
            super(NowPlayingActivity.this);
            p.setTypeface(Typeface.DEFAULT_BOLD);
            p.setSubpixelText(true);
        }

        void colors(int n, int past, int future) {
            cN = n;
            cP = past;
            cF = future;
            invalidate();
        }

        void setState(int s2, float sp) {
            st = s2;
            sizeSp = sp;
            requestLayout();
            invalidate();
        }

        @Override protected void onMeasure(int wSpec, int hSpec) {
            int w = MeasureSpec.getSize(wSpec);
            float px = sizeSp * spScale;
            int h = (int) (px * (st == 1 ? 2.10f : 1.85f));
            setMeasuredDimension(w, h);
        }

        @Override protected void onDraw(Canvas canvas) {
            int n = line.length();
            if (n == 0 || getWidth() == 0) return;
            float px = sizeSp * spScale;
            float avail = getWidth() - dp(18);
            p.setTextSize(px);
            float[] ws = new float[n];
            float total = 0;
            for (int i = 0; i < n; i++) {
                ws[i] = p.measureText(line, i, i + 1);
                total += ws[i];
            }
            if (total > avail && total > 0) {
                px *= avail / total;
                p.setTextSize(px);
                total = 0;
                for (int i = 0; i < n; i++) {
                    ws[i] = p.measureText(line, i, i + 1);
                    total += ws[i];
                }
            }
            int act = (st == 1 && frac >= 0f) ? (int) (frac * n) : -1;
            if (act >= n) act = n - 1;
            float x = (getWidth() - total) / 2f;
            float base = getHeight() / 2f + px * 0.36f;
            float amp = px * 0.32f;
            for (int i = 0; i < n; i++) {
                boolean on = i == act;
                p.setTextSize(on ? px * 1.34f : px);
                int col;
                if (st == 1) col = on ? cN : (i < act ? withA(cP, 0xC8) : cF);
                else col = st == 0 ? withA(cP, 0xB4) : cF;
                p.setColor(col);
                p.setShadowLayer(on ? 9 * dens : 0, 0, 0, on ? withA(cN, 0x66) : 0);
                float dy = on ? -(0.5f + 0.5f * (float) Math.sin(ph * 2.6f)) * amp : 0f;
                float adv = p.measureText(line, i, i + 1);
                canvas.drawText(line, i, i + 1, x + (ws[i] - adv) / 2f, base + dy, p);
                x += ws[i];
            }
            p.setShadowLayer(0, 0, 0, 0);
            p.setTextSize(px);
        }
    }

    private void loadCover(final Track t) {""", "line-view")

open(NOW, "w", encoding="utf-8").write(s)

g = open(GRADLE, encoding="utf-8").read()
g = rep(g, """        versionCode 34
        versionName "4.4" // v61""", """        versionCode 35
        versionName "4.5" // v62""", "version")
open(GRADLE, "w", encoding="utf-8").write(g)

print("v62 patched ok")
