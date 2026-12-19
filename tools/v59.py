# -*- coding: utf-8 -*-
"""v59: 歌词三色弹窗左右布局 / 图标补全 / 悬浮歌词逐字律动 / 屏幕拾音灯。"""
import os

MAIN = "app/src/main/java/com/local/lxplayer/MainActivity.java"
ISLAND = "app/src/main/java/com/local/lxplayer/IslandService.java"
MANIFEST = "app/src/main/AndroidManifest.xml"
GRADLE = "app/build.gradle"
ICON = "tools/make_icon.py"


def rep(s, old, new, tag):
    if s.count(old) != 1:
        raise SystemExit("anchor fail [%s] count=%d" % (tag, s.count(old)))
    return s.replace(old, new)


def span(s, start, end, new, tag):
    i = s.find(start)
    if i < 0:
        raise SystemExit("span start fail [%s]" % tag)
    j = s.find(end, i + len(start))
    if j < 0:
        raise SystemExit("span end fail [%s]" % tag)
    j += len(end)
    return s[:i] + new + s[j:]


def region(s, start, end, fn):
    i = s.find(start)
    j = s.find(end)
    if i < 0 or j < 0 or j <= i:
        raise SystemExit("region fail [%s]" % start)
    return s[:i] + fn(s[i:j]) + s[j:]


# ---------------- MainActivity ----------------
m = open(MAIN, encoding="utf-8").read()

m = rep(m, """    public static void sToggle() {
        if (inst != null) inst.toggle();
    }""", """    /** 当前句内进度 0..1，用于悬浮歌词逐字律动；没有时间轴返回 -1。 */
    public static float sLineFrac() {
        MainActivity a = inst;
        if (a == null) return -1f;
        try {
            List<Long> ts = a.lrcTimes();
            if (ts == null || ts.isEmpty()) return -1f;
            int pos = a.posNow();
            int idx = -1;
            for (int i = 0; i < ts.size(); i++) {
                if (ts.get(i) <= pos) idx = i; else break;
            }
            if (idx < 0) return -1f;
            long s0 = ts.get(idx);
            long e0 = idx + 1 < ts.size() ? ts.get(idx + 1) : s0 + 4200L;
            long span = e0 - s0;
            if (span < 500) span = 500;
            float f = (pos - s0) / (float) span;
            return f < 0f ? 0f : (f > 1f ? 1f : f);
        } catch (Throwable t) {
            return -1f;
        }
    }

    public static void sToggle() {
        if (inst != null) inst.toggle();
    }""", "sLineFrac")

m = rep(m, """        panel.setLayoutParams(new LinearLayout.LayoutParams(dp(180), dp(140)));
        bright.setLayoutParams(new LinearLayout.LayoutParams(dp(26), dp(140)));
        LinearLayout.LayoutParams pr = new LinearLayout.LayoutParams(dp(180), dp(140));
        pr.rightMargin = dp(12);
        panel.setLayoutParams(pr);
        pickRow.addView(panel);
        pickRow.addView(bright);
        box.addView(pickRow);""", """        LinearLayout.LayoutParams pp = new LinearLayout.LayoutParams(0, dp(126), 1f);
        pp.rightMargin = dp(8);
        panel.setLayoutParams(pp);
        bright.setLayoutParams(new LinearLayout.LayoutParams(dp(20), dp(126)));
        pickRow.addView(panel);
        pickRow.addView(bright);""", "panel-size")

NEW_ROW = """        // v59：推荐颜色（左）与自定义调色盘（右）左右并排
        LinearLayout leftCol = new LinearLayout(this);
        leftCol.setOrientation(LinearLayout.VERTICAL);
        TextView recT = new TextView(this);
        recT.setText("推荐颜色");
        recT.setTextSize(12);
        recT.setTextColor(0xFF9AA3BD);
        recT.setPadding(dp(2), 0, 0, dp(6));
        leftCol.addView(recT);
        leftCol.addView(g);

        LinearLayout rightCol = new LinearLayout(this);
        rightCol.setOrientation(LinearLayout.VERTICAL);
        TextView cusT = new TextView(this);
        cusT.setText("自定义调色盘");
        cusT.setTextSize(12);
        cusT.setTextColor(0xFF9AA3BD);
        cusT.setPadding(dp(2), 0, 0, dp(6));
        rightCol.addView(cusT);
        rightCol.addView(pickRow, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(126)));

        LinearLayout sideBySide = new LinearLayout(this);
        sideBySide.setOrientation(LinearLayout.HORIZONTAL);
        sideBySide.setGravity(Gravity.TOP);
        LinearLayout.LayoutParams lw = new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        LinearLayout.LayoutParams rw = new LinearLayout.LayoutParams(0,
                LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        rw.leftMargin = dp(14);
        sideBySide.addView(leftCol, lw);
        sideBySide.addView(rightCol, rw);
        box.addView(sideBySide, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));"""


def _pick_region(t):
    t = rep(t, """            gp.width = dp(44); gp.height = dp(44);
            gp.setMargins(dp(8), dp(8), dp(8), dp(8));""", """            gp.width = dp(34); gp.height = dp(34);
            gp.setMargins(dp(5), dp(5), dp(5), dp(5));""", "dot-size")
    t = rep(t, """        box.addView(g);""", NEW_ROW, "side-by-side")
    return t


m = region(m, "private void pickLrcColors()", "private AlertDialog colorDlg;", _pick_region)

m = rep(m, """        root.addView(c4);

        LinearLayout rowScan = row();""", """        root.addView(c4);

        final android.widget.CheckBox c5 = checkRow("屏幕拾音灯（麦克风拾音，屏幕四周随音乐发光）",
                p.getBoolean("screen_light", false));
        c5.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("screen_light", v).apply();
                if (v && Build.VERSION.SDK_INT >= 23
                        && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 0x61);
                    toast("请允许录音权限：拾音灯要靠麦克风听声音");
                } else {
                    toast(v ? "屏幕拾音灯已打开" : "屏幕拾音灯已关闭");
                }
                try { IslandService.refreshPrefs(); } catch (Throwable ignored) {}
            }
        });
        root.addView(c5);

        LinearLayout rowScan = row();""", "light-switch")

open(MAIN, "w", encoding="utf-8").write(m)

# ---------------- IslandService ----------------
s = open(ISLAND, encoding="utf-8").read()

s = rep(s, """import android.graphics.Color;
import android.graphics.Paint;""", """import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Shader;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;""", "island-imports")

s = rep(s, """            if (lrcTv != null) {
                ph += 0.18f;
                lrcTv.setPhase(ph);
            }""", """            if (lrcTv != null) {
                ph += 0.20f;
                lrcTv.setPhase(ph);
                lrcTv.setLineFrac(MainActivity.sLineFrac());
            }""", "lrcAnim")

s = rep(s, """        lrcTv.setBaseColor(sp.getInt("island_color", 0xFFE9EDF9));
        int base = sp.getInt("island_size", 16);""", """        lrcTv.setBaseColor(sp.getInt("island_color", 0xFFE9EDF9));
        lrcTv.setHlColor(sp.getInt("lrc_now", 0xFFFF6B85));
        lrcTv.setPastColor(sp.getInt("lrc_past", 0xFF7A86A8));
        int base = sp.getInt("island_size", 16);""", "prefs-colors")

s = rep(s, """            if (alpha <= 0) {
                bg.setStroke(0, 0x00000000);
            } else {
                bg.setStroke(dp(1), 0x33FFFFFF);
            }
        }
    }""", """            if (alpha <= 0) {
                bg.setStroke(0, 0x00000000);
            } else {
                bg.setStroke(dp(1), 0x33FFFFFF);
            }
        }
        syncGlow(sp.getBoolean("screen_light", false));
    }""", "applyPrefs-glow")

s = rep(s, """        lrcTv.setLrcText(hasLrc ? l : t);""", """        lrcTv.setLrcText(hasLrc ? l : t);
        lrcTv.setLineFrac(MainActivity.sLineFrac());""", "refreshUi-frac")

s = rep(s, """        private int baseColor = 0xFFE9EDF9;
        private float phase = 0f;""", """        private static final float HL = 1.28f;
        private int baseColor = 0xFFE9EDF9;
        private int hlColor = 0xFFFF6B85;
        private int pastColor = 0xFF7A86A8;
        private float frac = -1f;
        private float phase = 0f;""", "wlrc-fields")

s = rep(s, """        void setMaxWidthPx(int w) { maxWidthPx = w; requestLayout(); }""", """        void setMaxWidthPx(int w) { maxWidthPx = w; requestLayout(); }
        void setHlColor(int c) { hlColor = c; invalidate(); }
        void setPastColor(int c) { pastColor = c; invalidate(); }

        void setLineFrac(float f) {
            if (Math.abs(f - frac) < 0.01f) return;
            int before = activeIndex();
            frac = f;
            if (activeIndex() != before) requestLayout();
            invalidate();
        }

        private int activeIndex() {
            int n = text.length();
            if (n == 0 || frac < 0f) return -1;
            int i = (int) (frac * n);
            if (i < 0) return 0;
            if (i >= n) return n - 1;
            return i;
        }

        private static int withAlpha(int c, int a) {
            return (c & 0x00FFFFFF) | (a << 24);
        }""", "wlrc-setters")

s = span(s, "        @Override protected void onMeasure(int wms, int hms) {",
         """            canvas.drawText(text, x, baseline, paint);
        }""", """        @Override protected void onMeasure(int wms, int hms) {
            float tw = 0f;
            if (text.length() > 0) {
                int act = activeIndex();
                for (int i = 0; i < text.length(); i++) {
                    paint.setTextSize(textPx * (i == act ? HL : 1f));
                    tw += paint.measureText(text, i, i + 1);
                }
                paint.setTextSize(textPx);
            }
            int w = (int) Math.min(tw + 10 * density, maxWidthPx > 0 ? maxWidthPx : tw + 10 * density);
            int h = (int) (textPx * 1.6f + 16 * density);
            setMeasuredDimension(w, h);
        }

        @Override protected void onDraw(Canvas canvas) {
            int n = text.length();
            if (n == 0 || textPx <= 0) return;
            int w = getWidth(), h = getHeight();
            int act = activeIndex();
            float[] ws = new float[n];
            float total = 0f;
            for (int i = 0; i < n; i++) {
                paint.setTextSize(textPx * (i == act ? HL : 1f));
                ws[i] = paint.measureText(text, i, i + 1);
                total += ws[i];
            }
            paint.setTextSize(textPx);
            float base = h / 2f - (paint.ascent() + paint.descent()) / 2f;
            float x = (w - total) / 2f;
            // 整句平稳，只让“正在唱的那一个字”放大、变高亮色、上下轻跳
            for (int i = 0; i < n; i++) {
                boolean on = i == act;
                paint.setTextSize(textPx * (on ? HL : 1f));
                float dy = 0f;
                if (on) {
                    dy = -(0.5f + 0.5f * (float) Math.sin(phase * 2.6f)) * ampPx * 1.6f;
                    paint.setColor(hlColor);
                    paint.setShadowLayer(8 * density, 0, 0, withAlpha(hlColor, 0x66));
                } else {
                    paint.setColor(act >= 0 && i < act ? withAlpha(pastColor, 0xCC)
                            : withAlpha(baseColor, act >= 0 ? 0xF0 : 0xFF));
                    paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
                }
                canvas.drawText(text, i, i + 1, x, base + dy, paint);
                x += ws[i];
            }
            paint.setTextSize(textPx);
            paint.setShadowLayer(3 * density, 0, density, 0xCC000000);
        }""", "wlrc-measure-draw")

GLOW = """    private int islandX = -1, islandY = -1;

    // ===== v59 屏幕拾音灯 =====
    private LightGlowView glow;
    private boolean glowAdded;
    private AudioRecord mic;
    private volatile float micLv;
    private volatile boolean micRun;

    private final Runnable glowTick = new Runnable() {
        public void run() {
            if (glow != null && glowAdded) {
                glow.advance();
                if (mic == null && !micRun && getSharedPreferences("lx", MODE_PRIVATE)
                        .getBoolean("screen_light", false)) startMic();
                H.postDelayed(this, 40);
            }
        }
    };

    private void syncGlow(boolean on) {
        if (!on) { stopGlow(); return; }
        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(this)) return;
        if (wm == null) return;
        if (glow == null) glow = new LightGlowView(this);
        if (!glowAdded) {
            try {
                wm.addView(glow, glowLp());
                glowAdded = true;
                H.removeCallbacks(glowTick);
                H.post(glowTick);
                // 光带压在最底层，悬浮岛要重新提到最上层
                if (attached) {
                    try { wm.removeView(root); } catch (Throwable ignored) {}
                    attached = false;
                    attach();
                }
            } catch (Throwable ignored) {
            }
        }
        startMic();
    }

    private void stopGlow() {
        H.removeCallbacks(glowTick);
        micRun = false;
        mic = null;
        micLv = 0f;
        if (glowAdded && wm != null && glow != null) {
            try { wm.removeView(glow); } catch (Throwable ignored) {}
        }
        glowAdded = false;
    }

    private WindowManager.LayoutParams glowLp() {
        int type = Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN
                        | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.LEFT;
        return p;
    }

    private void startMic() {
        if (mic != null || micRun) return;
        if (Build.VERSION.SDK_INT >= 23 && checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != android.content.pm.PackageManager.PERMISSION_GRANTED) return;
        micRun = true;
        Thread th = new Thread(new Runnable() {
            public void run() {
                AudioRecord r = null;
                try {
                    int sr = 44100;
                    int min = AudioRecord.getMinBufferSize(sr, AudioFormat.CHANNEL_IN_MONO,
                            AudioFormat.ENCODING_PCM_16BIT);
                    int buf = Math.max(min, 4096);
                    r = new AudioRecord(MediaRecorder.AudioSource.MIC, sr,
                            AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, buf * 2);
                    if (r.getState() != AudioRecord.STATE_INITIALIZED) return;
                    mic = r;
                    r.startRecording();
                    short[] b = new short[1024];
                    while (micRun) {
                        int n = r.read(b, 0, b.length);
                        if (n <= 0) continue;
                        double sum = 0;
                        for (int i = 0; i < n; i++) sum += (double) b[i] * b[i];
                        float lv = (float) Math.min(1.0, Math.sqrt(sum / n) / 2400.0);
                        micLv = micLv * 0.6f + lv * 0.4f;
                    }
                } catch (Throwable ignored) {
                } finally {
                    mic = null;
                    micRun = false;
                    if (r != null) {
                        try { r.stop(); } catch (Throwable ignored) {}
                        try { r.release(); } catch (Throwable ignored) {}
                    }
                }
            }
        });
        th.setDaemon(true);
        th.start();
    }

    /** 屏幕四边拾音光带：随麦克风拾到的音量脉动，中间区域全透明、不接收触摸。 */
    private class LightGlowView extends View {
        private final Paint gp = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float dens;
        private float ph = 0f;
        private float lv = 0f;

        LightGlowView(Context c) {
            super(c);
            dens = getResources().getDisplayMetrics().density;
        }

        void advance() {
            ph += 0.09f;
            invalidate();
        }

        @Override protected void onDraw(Canvas canvas) {
            lv += (micLv - lv) * 0.45f;
            float a = Math.min(1f, lv * 1.7f);
            if (a <= 0.02f) return;
            int w = getWidth(), h = getHeight();
            if (w == 0 || h == 0) return;
            float band = 60 * dens * (0.5f + 0.65f * a);
            float hue = (ph * 22f) % 360f;
            int c1 = Color.HSVToColor(new float[]{hue, 0.80f, 1f});
            int c2 = Color.HSVToColor(new float[]{(hue + 55f) % 360f, 0.55f, 1f});
            int clear1 = c1 & 0x00FFFFFF;
            int clear2 = c2 & 0x00FFFFFF;
            gp.setAlpha((int) (a * 215));
            gp.setShader(new LinearGradient(0, 0, band, 0, c1, clear2, Shader.TileMode.CLAMP));
            canvas.drawRect(0, 0, band, h, gp);
            gp.setShader(new LinearGradient(w, 0, w - band, 0, c1, clear2, Shader.TileMode.CLAMP));
            canvas.drawRect(w - band, 0, w, h, gp);
            float tb = band * 0.7f;
            gp.setShader(new LinearGradient(0, 0, 0, tb, c2, clear1, Shader.TileMode.CLAMP));
            canvas.drawRect(0, 0, w, tb, gp);
            gp.setShader(new LinearGradient(0, h, 0, h - tb, c2, clear1, Shader.TileMode.CLAMP));
            canvas.drawRect(0, h - tb, w, h, gp);
            gp.setShader(null);
        }
    }"""

s = rep(s, """    private int islandX = -1, islandY = -1;""", GLOW, "glow-fields")

s = rep(s, """        build();
        if (vis == 0) attach();""", """        build();
        syncGlow(getSharedPreferences("lx", MODE_PRIVATE).getBoolean("screen_light", false));
        if (vis == 0) attach();""", "onCreate-glow")

s = rep(s, """        H.removeCallbacks(fold);
        detach();""", """        H.removeCallbacks(fold);
        stopGlow();
        detach();""", "onDestroy-glow")

open(ISLAND, "w", encoding="utf-8").write(s)

# ---------------- Manifest ----------------
mf = open(MANIFEST, encoding="utf-8").read()
mf = rep(mf, """    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />""",
         """    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />""",
         "manifest-perm")
mf = rep(mf, """            android:foregroundServiceType="mediaPlayback" />""",
         """            android:foregroundServiceType="mediaPlayback|microphone" />""", "manifest-fgtype")
open(MANIFEST, "w", encoding="utf-8").write(mf)

# ---------------- build.gradle ----------------
g = open(GRADLE, encoding="utf-8").read()
g = rep(g, """        versionCode 31
        versionName "4.1" // v41""", """        versionCode 32
        versionName "4.2" // v59""", "version")
open(GRADLE, "w", encoding="utf-8").write(g)

# ---------------- make_icon.py ----------------
ICONPY = '''# -*- coding: utf-8 -*-
"""Yun Yao launcher icon.

The 512px master (pink line cloud + note, wordmark 云谣 / Yun Yao) is fetched
from the CDN so the CI box needs no CJK font; if the fetch fails we fall back to
drawing the graphic-only icon with PIL.
"""
import io
import os
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageChops

MASTER_URL = "https://aka.doubaocdn.com/s/WtVo3tKxVd"
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
BG = (18, 18, 22)
PINK = (236, 152, 178)
S = 512
K = 0.36
OX = 256 - 520 * K
OY = 150 - 440 * K


def _p(x, y):
    return (x * K + OX, y * K + OY)


def fallback():
    img = Image.new("RGB", (S, S), BG)
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    for a, b, c, e in ((231, 485, 481, 735), (357, 400, 667, 710), (543, 485, 793, 735)):
        p1, p2 = _p(a, b), _p(c, e)
        d.ellipse([p1[0], p1[1], p2[0], p2[1]], fill=255)
    p1, p2 = _p(255, 600), _p(769, 735)
    d.rectangle([p1[0], p1[1], p2[0], p2[1]], fill=255)
    ring = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(11)))
    img.paste(PINK, (0, 0), ring)
    d = ImageDraw.Draw(img)
    h1, h2 = _p(600, 300), _p(700, 358)
    d.ellipse([h1[0], h1[1], h2[0], h2[1]], fill=PINK)
    s1, s2 = _p(692, 150), _p(714, 305)
    d.rectangle([s1[0], s1[1], s2[0], s2[1]], fill=PINK)
    a1, a2 = _p(700, 150), _p(812, 274)
    d.arc([a1[0], a1[1], a2[0], a2[1]], 270, 95, fill=PINK, width=10)
    return img


def master():
    try:
        req = urllib.request.Request(MASTER_URL, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=60).read()
        return Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as e:
        print("icon master fetch failed: %s" % e)
        return fallback()


def build(out_dir, preview=None):
    base = master()

    if out_dir:
        root = os.path.join(out_dir, "app", "src", "main", "res")
        for name, px in SIZES.items():
            d = os.path.join(root, "mipmap-" + name)
            os.makedirs(d, exist_ok=True)
            base.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher.png"))
        os.makedirs(os.path.join(out_dir, "out"), exist_ok=True)
        base.save(os.path.join(out_dir, "out", "icon.png"))

    if preview:
        base.save(preview)
    return base


if __name__ == "__main__":
    build(".", None)
    print("icon ok")
'''
open(ICON, "w", encoding="utf-8").write(ICONPY)

print("v59 patched ok")
