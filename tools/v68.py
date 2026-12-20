#!/usr/bin/env python3
# v68: 悬浮歌词氛围化
#  - 放大模糊青蓝残影衬字 (ghost text)
#  - 逐句交叉淡入淡出 (old line up-shift + new line enter)
#  - 青蓝同心圆水波涟漪背景 + 中心径向辉光
#  - 活动词辉光
# 全透明时不画涟漪、不持续刷新，且无残留边框。
# 注意：所有方法替换均用“方法签名 + 大括号配对”定位，避免命中
# LightGlowView 中同名的 onDraw/onMeasure。
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAND = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRADLE = os.path.join(ROOT, "app/build.gradle")

s = io.open(ISLAND, encoding="utf-8").read()

def must_replace(src, old, new, count=1):
    if old not in src:
        raise SystemExit("anchor not found: %r" % old[:80])
    return src.replace(old, new, count)

def replace_method(src, marker, replacement):
    """从 marker（含 @Override 与方法签名的那一行）开始，按大括号配对
    替换整个方法（含注解行与结束花括号）。"""
    # 用 rfind：LightGlowView 也有同名 onDraw，WaveLrcView 是最后一个类，
    # 其方法才是我们要替换的目标。
    i = src.rfind(marker)
    if i < 0:
        raise SystemExit("marker not found: %r" % marker)
    b = src.index("{", i)
    depth = 0
    j = b
    while j < len(src):
        ch = src[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = j + 1
                break
        j += 1
    else:
        raise SystemExit("unbalanced braces for %r" % marker)
    return src[:i] + replacement + src[end:]

if "class RippleBg" in s:
    print("v68 already applied to IslandService")
else:
    # ---- imports ----
    s = must_replace(
        s,
        "import android.graphics.LinearGradient;\n",
        "import android.graphics.BlurMaskFilter;\n"
        "import android.graphics.LinearGradient;\n"
        "import android.graphics.Path;\n"
        "import android.graphics.RadialGradient;\n")
    s = must_replace(
        s,
        "import android.os.Looper;\n",
        "import android.os.Looper;\nimport android.os.SystemClock;\n")

    # ---- root background -> RippleBg ----
    s = must_replace(s, "        bg = new GradientDrawable();\n",
                     "        bg = new RippleBg(this);\n")

    # ---- RippleBg inner class (insert before WaveLrcView) ----
    ripple = '''    private class RippleBg extends GradientDrawable {
        private final Paint rp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clip = new Path();
        private final float dens;
        // 背景色 alpha 由 setColor(int) 记录（getColor() 在新版 SDK 返回 ColorStateList，
        // 且 Drawable 自身 alpha 与填充色 alpha 相互独立，不能用 getAlpha() 代替）。
        private int curAlpha = 0;
        RippleBg(Context c) {
            dens = c.getResources().getDisplayMetrics().density;
        }
        @Override public void setColor(int color) {
            curAlpha = color >>> 24;
            super.setColor(color);
        }
        // GradientDrawable 是 Drawable，绘制回调是 draw(Canvas)，不是 View 的 onDraw。
        @Override public void draw(Canvas canvas) {
            super.draw(canvas);
            int w = getBounds().width(), h = getBounds().height();
            if (w <= 0 || h <= 0) return;
            int alpha = curAlpha;
            // 全透明：不画涟漪、不持续刷新，也不留任何边框线
            if (alpha <= 1) return;
            float cx = w / 2f, cy = h / 2f;
            float r = Math.min(w, h) / 2f;
            clip.reset();
            clip.addRoundRect(0, 0, w, h, 40 * dens, 40 * dens, Path.Direction.CW);
            canvas.save();
            canvas.clipPath(clip);
            RadialGradient rg = new RadialGradient(cx, cy,
                    Math.max(w, h) * 0.78f,
                    new int[]{0x5522D3EE, 0x222DD4BF, 0x002DD4BF},
                    new float[]{0f, 0.55f, 1f}, Shader.TileMode.CLAMP);
            rp.setShader(rg);
            rp.setStyle(Paint.Style.FILL);
            rp.setAlpha(alpha);
            canvas.drawRect(0, 0, w, h, rp);
            long t = SystemClock.uptimeMillis();
            for (int k = 0; k < 3; k++) {
                float ph = ((t / 4200f) + k / 3f) % 1f;
                float rr = r * (0.5f + ph * 1.5f);
                int a = (int) (alpha * (1f - ph) * 0.32f);
                if (a <= 2) continue;
                rp.setShader(null);
                rp.setStyle(Paint.Style.STROKE);
                rp.setStrokeWidth(2.2f * dens);
                rp.setColor(0xFF22D3EE);
                rp.setAlpha(a);
                canvas.drawCircle(cx, cy, rr, rp);
            }
            canvas.restore();
            invalidateSelf();
        }
    }

    private static class WaveLrcView extends View {'''
    s = must_replace(s, "    private static class WaveLrcView extends View {", ripple)

    # ---- extra fields ----
    s = must_replace(
        s,
        "        private final float scaledDensity;\n",
        "        private final float scaledDensity;\n"
        "        private String oldText = \"\";\n"
        "        private long fadeStart = 0L;\n"
        "        private static final long FADE = 360L;\n"
        "        private final Paint ghostPaint = new Paint(Paint.ANTI_ALIAS_FLAG);\n")

    # ---- setLrcText: record previous line for crossfade ----
    s = must_replace(
        s,
        "        void setLrcText(String t) { text = t == null ? \"\" : t; requestLayout(); invalidate(); }",
        "        void setLrcText(String t) {\n"
        "            String nt = t == null ? \"\" : t;\n"
        "            if (!nt.equals(text)) {\n"
        "                oldText = text;\n"
        "                fadeStart = SystemClock.uptimeMillis();\n"
        "            }\n"
        "            text = nt;\n"
        "            requestLayout();\n"
        "            invalidate();\n"
        "        }")

    # ---- helpers + new onMeasure ----
    helpers = '''        private float lineWidth(String s, int act) {
            if (s == null || s.length() == 0) return 0f;
            int n = s.length();
            int[] g = act >= 0 ? groups() : null;
            int ws = act >= 0 ? g[act] : -1;
            int we = act >= 0 ? Words.endOf(g, act, n) : -1;
            float tw = 0f;
            for (int i = 0; i < n; i++) {
                paint.setTextSize(textPx * (ws >= 0 && i >= ws && i < we ? HL : 1f));
                tw += paint.measureText(s, i, i + 1);
            }
            paint.setTextSize(textPx);
            return tw;
        }

        private float plainWidth(String s) {
            if (s == null || s.length() == 0) return 0f;
            paint.setTextSize(textPx);
            return paint.measureText(s);
        }

        private void drawLine(Canvas c, String s, float x0, float base,
                              int act, int ws, int we, float alpha) {
            int n = s.length();
            if (n == 0 || alpha <= 0.01f) return;
            float x = x0;
            for (int i = 0; i < n; i++) {
                boolean on = ws >= 0 && i >= ws && i < we;
                paint.setTextSize(textPx * (on ? HL : 1f));
                float dy = 0f;
                if (on) {
                    dy = -(0.5f + 0.5f * (float) Math.sin(phase * 2.6f)) * ampPx * 1.6f;
                    paint.setColor(withAlpha(hlColor, (int) (0xFF * alpha)));
                    paint.setShadowLayer(8 * density, 0, 0,
                            withAlpha(hlColor, (int) (0x66 * alpha)));
                } else {
                    int col;
                    if (ws >= 0 && i < ws) {
                        col = withAlpha(pastColor, (int) (0xCC * alpha));
                    } else {
                        col = withAlpha(baseColor,
                                act >= 0 ? (int) (0xF0 * alpha) : (int) (0xFF * alpha));
                    }
                    paint.setColor(col);
                    paint.setShadowLayer(3 * density, 0, density,
                            withAlpha(0xCC000000, (int) (0xCC * alpha)));
                }
                c.drawText(s, i, i + 1, x, base + dy, paint);
                x += paint.measureText(s, i, i + 1);
            }
            paint.setTextSize(textPx);
            paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
        }

        private void drawGhost(Canvas c, String s, float base, float p) {
            if (s == null || s.length() == 0 || p <= 0.01f) return;
            float[] scales = {1.45f, 1.85f};
            float[] blurs = {10f, 18f};
            float[] alphas = {0.18f, 0.09f};
            for (int k = 0; k < 2; k++) {
                ghostPaint.setTypeface(Typeface.DEFAULT_BOLD);
                ghostPaint.setTextSize(textPx);
                ghostPaint.setMaskFilter(new BlurMaskFilter(
                        blurs[k] * density, BlurMaskFilter.Blur.NORMAL));
                ghostPaint.setShader(new LinearGradient(0, -textPx, 0, textPx,
                        0xFF22D3EE, 0xFF2DD4BF, Shader.TileMode.CLAMP));
                ghostPaint.setAlpha((int) (255 * alphas[k] * p));
                c.save();
                c.translate(getWidth() / 2f, base);
                c.scale(scales[k], scales[k]);
                float w = ghostPaint.measureText(s);
                c.drawText(s, -w / 2f, 0f, ghostPaint);
                c.restore();
            }
            ghostPaint.setMaskFilter(null);
            ghostPaint.setShader(null);
            ghostPaint.setAlpha(255);
        }

        @Override protected void onMeasure(int wms, int hms) {
            float cur = text.length() > 0 ? lineWidth(text, activeIndex()) : 0f;
            float old = oldText.length() > 0 ? plainWidth(oldText) : 0f;
            // 给放大模糊残影预留横向空间，避免被 View 边界硬切
            float ghostW = plainWidth(text) * 1.85f;
            float need = Math.max(Math.max(cur, old), ghostW);
            int w = (int) Math.min(need + 16 * density,
                    maxWidthPx > 0 ? maxWidthPx : need + 16 * density);
            int h = (int) (textPx * 2.1f + 22 * density);
            setMeasuredDimension(w, h);
        }'''
    s = replace_method(
        s,
        "        @Override protected void onMeasure(int wms, int hms) {",
        helpers)

    # ---- new onDraw: crossfade + ghost + word bounce ----
    new_draw = '''        @Override protected void onDraw(Canvas canvas) {
            int n = text.length();
            if (n == 0 || textPx <= 0) return;
            int w = getWidth(), h = getHeight();
            long now = SystemClock.uptimeMillis();
            float p = oldText.length() > 0
                    ? Math.min(1f, (now - fadeStart) / (float) FADE) : 1f;
            if (p < 1f) {
                postInvalidateOnAnimation();
            } else {
                oldText = "";
            }

            int act = activeIndex();
            int[] gs2 = act >= 0 ? groups() : null;
            int ws0 = act >= 0 ? gs2[act] : -1;
            int we0 = act >= 0 ? Words.endOf(gs2, act, n) : -1;

            float total = lineWidth(text, act);
            float x = (w - total) / 2f;
            float base = h / 2f - (paint.ascent() + paint.descent()) / 2f;

            drawGhost(canvas, text, base, p);
            if (oldText.length() > 0 && p < 1f) {
                float ow = plainWidth(oldText);
                float ox = (w - ow) / 2f;
                drawLine(canvas, oldText, ox, base - p * 10 * density,
                        -1, -1, -1, 1f - p);
            }
            float enter = (1f - p) * 8 * density;
            drawLine(canvas, text, x, base + enter, act, ws0, we0, p);

            paint.setTextSize(textPx);
            paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
        }'''
    s = replace_method(
        s,
        "        @Override protected void onDraw(Canvas canvas) {",
        new_draw)

    io.open(ISLAND, "w", encoding="utf-8").write(s)
    print("v68 patched ok")

# ---- version bump ----
g = io.open(GRADLE, encoding="utf-8").read()
g = re.sub(r'versionCode \d+', 'versionCode 41', g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.1" // v68', g)
io.open(GRADLE, "w", encoding="utf-8").write(g)
print("gradle -> 41 / 5.1")
