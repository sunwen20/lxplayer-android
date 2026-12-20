# -*- coding: utf-8 -*-
"""v68: 悬浮歌词氛围升级——放大模糊残影衬字、逐句交叉淡入淡出、青蓝同心圆水波背景、文字辉光。版本 5.1。"""
F = "app/src/main/java/com/local/lxplayer/IslandService.java"
G = "app/build.gradle"

s = open(F, encoding="utf-8").read()

# ---------- 1. imports ----------
a = "import android.graphics.Color;\n"
assert a in s
s = s.replace(a, a + "import android.graphics.BlurMaskFilter;\n", 1)
a = "import android.graphics.LinearGradient;\n"
assert a in s
s = s.replace(a, a + "import android.graphics.RadialGradient;\nimport android.graphics.Path;\n", 1)
a = "import android.os.Looper;\n"
assert a in s
s = s.replace(a, a + "import android.os.SystemClock;\n", 1)

# ---------- 2. 背景换成带涟漪的 RippleBg ----------
a = "        bg = new GradientDrawable();\n"
assert a in s
s = s.replace(a, "        bg = new RippleBg();\n", 1)

# ---------- 3. 新增 RippleBg 内部类（插在 WaveLrcView 前） ----------
anchor = "    private static class WaveLrcView extends View {"
assert anchor in s
RIPPLE = '''    /** v68：悬浮窗背景——基础圆角底色之上叠加青蓝同心圆水波与径向辉光。 */
    private class RippleBg extends GradientDrawable {
        private final Paint ring = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint glow = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clip = new Path();

        RippleBg() {
            ring.setStyle(Paint.Style.STROKE);
            ring.setStrokeWidth(dp(1.4f));
        }

        @Override public void draw(Canvas c) {
            super.draw(c);
            int w = getBounds().width(), h = getBounds().height();
            if (w <= 0 || h <= 0) return;
            int baseA = getColor() >>> 24;
            float vis = baseA / 255f;
            if (vis <= 0.01f) return; // 全透明时不画涟漪，也不持续刷新
            float cx = w / 2f, cy = h / 2f;
            float maxR = (float) Math.hypot(w, h) / 2f;
            float rad = getCornerRadius();
            clip.reset();
            clip.addRoundRect(0, 0, w, h, rad, rad, Path.Direction.CW);
            c.save();
            c.clipPath(clip);
            glow.setShader(new RadialGradient(cx, cy, 0f, cx, cy, maxR,
                    new int[]{(int) (0x2A * vis) << 24 | 0x14B8A6, 0x0014B8A6},
                    null, Shader.TileMode.CLAMP));
            c.drawRect(0, 0, w, h, glow);
            long t = SystemClock.uptimeMillis();
            float tt = (t % 4200L) / 4200f;
            for (int k = 0; k < 3; k++) {
                float p = (tt + k / 3f) % 1f;
                float r = p * maxR;
                int a = (int) (42 * (1f - p) * vis);
                ring.setColor((a << 24) | 0x2DD4BF);
                c.drawCircle(cx, cy, r, ring);
            }
            c.restore();
            invalidateSelf();
        }
    }

'''
s = s.replace(anchor, RIPPLE + anchor, 1)

# ---------- 4. WaveLrcView 字段：交叉淡入淡出 ----------
a = "        private float ampPx = 0f;\n"
assert a in s
s = s.replace(a, a + '''        private String oldText = "";
        private long fadeStart = 0L;
        private static final long FADE = 360L;
        private final Paint ghostPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
''', 1)

# ---------- 5. setLrcText 记录旧句 ----------
a = "        void setLrcText(String t) { text = t == null ? \"\" : t; requestLayout(); invalidate(); }\n"
assert a in s
s = s.replace(a, '''        void setLrcText(String t) {
            t = t == null ? "" : t;
            if (!t.equals(text)) {
                if (text.length() > 0 && t.length() > 0) {
                    oldText = text;
                    fadeStart = SystemClock.uptimeMillis();
                } else {
                    oldText = "";
                }
                text = t;
            }
            requestLayout();
            invalidate();
        }
''', 1)

# ---------- 6. onMeasure 兼容新旧两句宽度 ----------
old_meas = '''        @Override protected void onMeasure(int wms, int hms) {
            float tw = 0f;
            if (text.length() > 0) {
                int act = activeIndex();
                int n0 = text.length();
                int[] g0 = act >= 0 ? groups() : null;
                int w0 = act >= 0 ? g0[act] : -1;
                int e0 = act >= 0 ? Words.endOf(g0, act, n0) : -1;
                for (int i = 0; i < n0; i++) {
                    paint.setTextSize(textPx * (act >= 0 && i >= w0 && i < e0 ? HL : 1f));
                    tw += paint.measureText(text, i, i + 1);
                }
                paint.setTextSize(textPx);
            }
            int w = (int) Math.min(tw + 10 * density, maxWidthPx > 0 ? maxWidthPx : tw + 10 * density);
            int h = (int) (textPx * 1.6f + 16 * density);
            setMeasuredDimension(w, h);
        }'''
new_meas = '''        private float lineWidth(String s, int act) {
            if (s == null || s.length() == 0) return 0f;
            int n0 = s.length();
            int[] g0 = act >= 0 ? groups() : null;
            int w0 = act >= 0 ? g0[act] : -1;
            int e0 = act >= 0 ? Words.endOf(g0, act, n0) : -1;
            float tw = 0f;
            for (int i = 0; i < n0; i++) {
                paint.setTextSize(textPx * (act >= 0 && i >= w0 && i < e0 ? HL : 1f));
                tw += paint.measureText(s, i, i + 1);
            }
            paint.setTextSize(textPx);
            return tw;
        }

        private float plainWidth(String s) {
            paint.setTextSize(textPx);
            float tw = 0f;
            for (int i = 0; i < s.length(); i++) tw += paint.measureText(s, i, i + 1);
            return tw;
        }

        @Override protected void onMeasure(int wms, int hms) {
            float tw = lineWidth(text, activeIndex());
            if (oldText != null && oldText.length() > 0) tw = Math.max(tw, plainWidth(oldText));
            int w = (int) Math.min(tw + 10 * density, maxWidthPx > 0 ? maxWidthPx : tw + 10 * density);
            int h = (int) (textPx * 1.6f + 16 * density);
            setMeasuredDimension(w, h);
        }'''
assert old_meas in s
s = s.replace(old_meas, new_meas, 1)

# ---------- 7. onDraw 重写：残影 + 交叉淡入淡出 ----------
old_draw_start = "        @Override protected void onDraw(Canvas canvas) {\n"
idx = s.find(old_draw_start)
assert idx >= 0
end_marker = "\n    }\n}"
j = s.find(end_marker, idx)
assert j >= 0
new_draw = '''        private void drawGhost(Canvas c, String s, float base, float tw, float p) {
            if (s.length() == 0 || p <= 0.01f) return;
            float cx = getWidth() / 2f;
            float[] scales = {1.55f, 2.15f};
            float[] blurs = {13f, 26f};
            float[] alphas = {0.16f, 0.08f};
            for (int k = 0; k < 2; k++) {
                ghostPaint.setTypeface(Typeface.DEFAULT_BOLD);
                ghostPaint.setTextSize(textPx);
                ghostPaint.setShader(new LinearGradient(0, 0, tw, 0,
                        0xFF22D3EE, 0xFF2DD4BF, Shader.TileMode.CLAMP));
                ghostPaint.setMaskFilter(new BlurMaskFilter(blurs[k] * density, BlurMaskFilter.Blur.NORMAL));
                ghostPaint.setAlpha((int) (255 * alphas[k] * p));
                c.save();
                c.translate(cx, base);
                c.scale(scales[k], scales[k]);
                c.translate(-tw / 2f, 0f);
                float gx = 0f;
                for (int i = 0; i < s.length(); i++) {
                    c.drawText(s, i, i + 1, gx, 0f, ghostPaint);
                    gx += ghostPaint.measureText(s, i, i + 1);
                }
                c.restore();
            }
            ghostPaint.setMaskFilter(null);
            ghostPaint.setShader(null);
            ghostPaint.setAlpha(255);
        }

        private void drawLine(Canvas c, String s, float x0, float base, int act,
                              int ws0, int we0, float alphaMul) {
            int nn = s.length();
            float cx = x0;
            for (int i = 0; i < nn; i++) {
                boolean on = ws0 >= 0 && i >= ws0 && i < we0;
                paint.setTextSize(textPx * (on ? HL : 1f));
                float dy = 0f;
                int col;
                int a;
                if (on) {
                    dy = -(0.5f + 0.5f * (float) Math.sin(phase * 2.6f)) * ampPx * 1.6f;
                    col = hlColor;
                    a = 0x66;
                    paint.setShadowLayer(8 * density, 0, 0, withAlpha(hlColor, (int) (a * alphaMul)));
                } else {
                    if (ws0 >= 0 && i < ws0) {
                        col = pastColor;
                        a = 0xCC;
                    } else {
                        col = baseColor;
                        a = act >= 0 ? 0xF0 : 0xFF;
                    }
                    paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
                }
                paint.setColor(withAlpha(col, (int) (a * alphaMul)));
                float adv = paint.measureText(s, i, i + 1);
                c.drawText(s, i, i + 1, cx, base + dy, paint);
                cx += adv;
            }
        }

        @Override protected void onDraw(Canvas canvas) {
            int n = text.length();
            if (n == 0 || textPx <= 0) return;
            int w = getWidth(), h = getHeight();
            long now = SystemClock.uptimeMillis();
            float p = oldText.length() > 0 ? Math.min(1f, (now - fadeStart) / (float) FADE) : 1f;
            if (p < 1f) postInvalidateOnAnimation(); else oldText = "";

            int act = activeIndex();
            int[] gs2 = act >= 0 ? groups() : null;
            int ws0 = act >= 0 ? gs2[act] : -1;
            int we0 = act >= 0 ? Words.endOf(gs2, act, n) : -1;

            float total = lineWidth(text, act);
            float x = (w - total) / 2f;
            float base = h / 2f - (paint.ascent() + paint.descent()) / 2f;

            // 放大模糊的青蓝残影衬字
            drawGhost(canvas, text, base, total, p);

            // 旧句淡出并轻微上移
            if (oldText.length() > 0 && p < 1f) {
                float ow = plainWidth(oldText);
                float ox = (w - ow) / 2f;
                drawLine(canvas, oldText, ox, base - p * 10 * density, -1, -1, -1, 1f - p);
            }
            // 新句淡入并轻微上浮
            float enter = (1f - p) * 8 * density;
            drawLine(canvas, text, x, base + enter, act, ws0, we0, p);

            paint.setTextSize(textPx);
            paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
        }
'''
s = s[:idx] + new_draw + s[j:]

open(F, "w", encoding="utf-8").write(s)

# ---------- 8. 版本 ----------
g = open(G, encoding="utf-8").read()
assert "versionCode 40" in g and "// v67" in g
g = g.replace("        versionCode 40", "        versionCode 41")
g = g.replace('        versionName "5.0" // v67', '        versionName "5.1" // v68')
open(G, "w", encoding="utf-8").write(g)
print("v68 patched ok")
