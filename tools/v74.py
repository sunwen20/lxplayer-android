#!/usr/bin/env python3
# v74 屏幕拾音灯 -> 音乐可视化（FFT 频谱柱 + 点阵光晕 + 中心辉光 + 四边光带 + 长按淡出）
import io, os

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISL = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRA = os.path.join(ROOT, "app/build.gradle")

CS = r'''    private static final int NBANDS = 24;
    private final float[] bands = new float[NBANDS];
    private final float[] specRe = new float[1024];
    private final float[] specIm = new float[1024];

    private void pushSpectrum(short[] b, int n) {
        try {
            for (int i = 0; i < 1024; i++) {
                float v = i < n ? b[i] / 32768f : 0f;
                specRe[i] = v * (0.5f - 0.5f * (float) Math.cos(2 * Math.PI * i / 1023.0));
                specIm[i] = 0f;
            }
            fft(specRe, specIm);
            for (int k = 0; k < NBANDS; k++) {
                double f0 = 60.0 * Math.pow(14000.0 / 60.0, k / (double) NBANDS);
                double f1 = 60.0 * Math.pow(14000.0 / 60.0, (k + 1) / (double) NBANDS);
                int i0 = Math.max(1, (int) (f0 * 1024 / 44100.0));
                int i1 = Math.min(511, Math.max(i0, (int) (f1 * 1024 / 44100.0)));
                float m = 0f;
                for (int i = i0; i <= i1; i++) {
                    float mm = (float) Math.sqrt(specRe[i] * specRe[i] + specIm[i] * specIm[i]);
                    if (mm > m) m = mm;
                }
                bands[k] = bands[k] * 0.5f + (float) Math.min(1.0, m * 2.6f) * 0.5f;
            }
        } catch (Throwable ignored) {
        }
    }

    private static void fft(float[] re, float[] im) {
        int n = re.length;
        for (int i = 1, j = 0; i < n; i++) {
            int bit = n >> 1;
            for (; (j & bit) != 0; bit >>= 1) j ^= bit;
            j ^= bit;
            if (i < j) {
                float t = re[i]; re[i] = re[j]; re[j] = t;
                t = im[i]; im[i] = im[j]; im[j] = t;
            }
        }
        for (int len = 2; len <= n; len <<= 1) {
            double ang = -2 * Math.PI / len;
            float wr = (float) Math.cos(ang), wi = (float) Math.sin(ang);
            for (int i = 0; i < n; i += len) {
                float cr = 1f, ci = 0f;
                for (int j = 0; j < len / 2; j++) {
                    int a = i + j, d = a + len / 2;
                    float vr = re[d] * cr - im[d] * ci;
                    float vi = re[d] * ci + im[d] * cr;
                    float ur = re[a], ui = im[a];
                    re[a] = ur + vr; im[a] = ui + vi;
                    re[d] = ur - vr; im[d] = ui - vi;
                    float ncr = cr * wr - ci * wi;
                    ci = cr * wi + ci * wr;
                    cr = ncr;
                }
            }
        }
    }

    private void hideGlow(boolean hide) {
        if (glow != null && glowAdded) glow.setDim(hide);
    }
'''

VIEW = r'''    /** 屏幕音乐可视化：频谱柱 + 点阵光晕 + 中心辉光 + 四边光带，长按淡出。 */
    private class LightGlowView extends View {
        private final Paint gp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint pp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint bp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float dens;
        private float ph = 0f, lv = 0f, dim = 1f, dimT = 1f;
        private float[] pts;

        LightGlowView(Context c) {
            super(c);
            dens = getResources().getDisplayMetrics().density;
            pp.setStrokeCap(Paint.Cap.ROUND);
            pp.setStrokeWidth(2.4f * dens);
            bp.setStyle(Paint.Style.FILL);
        }

        void setDim(boolean hide) { dimT = hide ? 0f : 1f; }

        void advance() {
            ph += 0.09f;
            invalidate();
        }

        private int ga(int c, int a) { return (c & 0x00FFFFFF) | ((a & 0xFF) << 24); }

        @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
            float step = 64 * dens;
            int cols = Math.max(1, (int) (w / step)), rows = Math.max(1, (int) (h / step));
            pts = new float[cols * rows * 2];
            int k = 0;
            for (int r = 0; r < rows; r++)
                for (int c = 0; c < cols; c++) {
                    pts[k++] = (c + 0.5f) * step;
                    pts[k++] = (r + 0.5f) * step;
                }
        }

        @Override protected void onDraw(Canvas canvas) {
            lv += (micLv - lv) * 0.30f;
            dim += (dimT - dim) * 0.12f;
            if (dim < 0.01f) return;
            int w = getWidth(), h = getHeight();
            if (w == 0 || h == 0) return;
            float br = 0.5f + 0.5f * (float) Math.sin(ph * 0.75f);
            float a = Math.min(1f, 0.16f + lv * 2.6f * (0.70f + 0.50f * br)) * dim;
            if (a <= 0.015f) return;
            float hue = (ph * 20f) % 360f;
            int c1 = Color.HSVToColor(new float[]{hue, 0.82f, 1f});
            int c2 = Color.HSVToColor(new float[]{(hue + 58f) % 360f, 0.55f, 1f});
            float cx = w / 2f, cy = h / 2f;
            gp.setShader(new RadialGradient(cx, cy, Math.max(w, h) * 0.62f,
                    new int[]{ga(c1, (int) (95 * a)), ga(c2, (int) (42 * a)), 0x00000000},
                    new float[]{0f, 0.45f, 1f}, Shader.TileMode.CLAMP));
            gp.setAlpha(255);
            canvas.drawRect(0, 0, w, h, gp);
            gp.setShader(null);
            float band = 70 * dens * (0.55f + 0.75f * a);
            gp.setAlpha((int) (a * 225));
            gp.setShader(new LinearGradient(0, 0, band, 0, c1, c2 & 0x00FFFFFF, Shader.TileMode.CLAMP));
            canvas.drawRect(0, 0, band, h, gp);
            gp.setShader(new LinearGradient(w, 0, w - band, 0, c1, c2 & 0x00FFFFFF, Shader.TileMode.CLAMP));
            canvas.drawRect(w - band, 0, w, h, gp);
            float tb = band * 0.7f;
            gp.setShader(new LinearGradient(0, 0, 0, tb, c2, c1 & 0x00FFFFFF, Shader.TileMode.CLAMP));
            canvas.drawRect(0, 0, w, tb, gp);
            gp.setShader(new LinearGradient(0, h, 0, h - tb, c2, c1 & 0x00FFFFFF, Shader.TileMode.CLAMP));
            canvas.drawRect(0, h - tb, w, h, gp);
            gp.setShader(null);
            if (pts != null && pts.length > 0) {
                pp.setColor(c2);
                pp.setAlpha((int) (255 * Math.min(1f, (0.10f + lv * 0.55f) * dim)));
                canvas.drawPoints(pts, pp);
            }
            float bh = h * 0.17f;
            float bw = Math.max(2f, w / (NBANDS * 1.85f));
            for (int k = 0; k < NBANDS; k++) {
                float v = bands[k];
                if (v < 0f) v = 0f;
                if (v > 1f) v = 1f;
                float hh = bh * (0.10f + 0.90f * v);
                float x = w * (k + 0.5f) / NBANDS;
                bp.setColor(c1);
                bp.setAlpha((int) (255 * Math.min(1f, (0.35f + 0.65f * v) * a)));
                canvas.drawRect(x - bw / 2f, h - hh, x + bw / 2f, h, bp);
            }
        }
    }
'''


def rep(s, old, new):
    if old not in s:
        raise SystemExit("v74 anchor missing: %r" % old[:60])
    return s.replace(old, new, 1)


s = io.open(ISL, encoding="utf-8").read()
if "NBANDS" not in s:
    s = rep(s, "    private volatile long micTry;\n",
            "    private volatile long micTry;\n" + CS)
    s = rep(s, "                        micLv = micLv * 0.5f + lv * 0.5f;\n",
            "                        micLv = micLv * 0.5f + lv * 0.5f;\n"
            "                        pushSpectrum(b, n);\n")
    io.open(ISL, "w", encoding="utf-8").write(s)
    print("v74 core fields ok")

s = io.open(ISL, encoding="utf-8").read()
START = "    /** 屏幕四边拾音光带"
if "屏幕音乐可视化" not in s:
    i0 = s.index(START)
    i1 = s.index("\n    private final Runnable lrcAnim = new Runnable() {")
    s = s[:i0] + VIEW + s[i1:]
    io.open(ISL, "w", encoding="utf-8").write(s)
    print("v74 view swapped")

s = io.open(ISL, encoding="utf-8").read()
if "hideGlow(true);" not in s:
    s = rep(s, "                public void run() { ready = true; }",
            "                public void run() { ready = true; hideGlow(true); }")
    s = rep(s, "                    case MotionEvent.ACTION_UP:\n"
               "                        H.removeCallbacks(longPress);\n",
            "                    case MotionEvent.ACTION_UP:\n"
            "                        H.removeCallbacks(longPress);\n"
            "                        hideGlow(false);\n")
    s = rep(s, "                    case MotionEvent.ACTION_CANCEL:\n"
               "                        H.removeCallbacks(longPress);\n",
            "                    case MotionEvent.ACTION_CANCEL:\n"
            "                        H.removeCallbacks(longPress);\n"
            "                        hideGlow(false);\n")
    io.open(ISL, "w", encoding="utf-8").write(s)
    print("v74 longpress ok")

g = io.open(GRA, encoding="utf-8").read()
import re
g = re.sub(r"versionCode \d+", "versionCode 47", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.7"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v74 -> 47 / 5.7")
