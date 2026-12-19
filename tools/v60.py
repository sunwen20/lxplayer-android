# -*- coding: utf-8 -*-
"""v60: 歌词三色预览色块并入目标行 / 拾音灯灵敏度与常亮底光 / 逐字歌词幅度微调。"""
import os

MAIN = "app/src/main/java/com/local/lxplayer/MainActivity.java"
ISLAND = "app/src/main/java/com/local/lxplayer/IslandService.java"
GRADLE = "app/build.gradle"


def rep(s, old, new, tag):
    if s.count(old) != 1:
        raise SystemExit("anchor fail [%s] count=%d" % (tag, s.count(old)))
    return s.replace(old, new)


# ---------------- MainActivity：预览色块并入三个目标按钮那一行 ----------------
m = open(MAIN, encoding="utf-8").read()

m = rep(m, """        box.addView(tgt);
        final TextView pv = new TextView(this);
        GradientDrawable pd = new GradientDrawable();
        pd.setCornerRadius(dp(10));
        pv.setBackground(pd);
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(56), dp(56));
        pl.gravity = Gravity.CENTER;
        pv.setLayoutParams(pl);
        box.addView(pv);""", """        final TextView pv = new TextView(this);
        GradientDrawable pd = new GradientDrawable();
        pd.setCornerRadius(dp(10));
        pv.setBackground(pd);
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(44), dp(44));
        pl.leftMargin = dp(10);
        pv.setLayoutParams(pl);
        tgt.addView(pv);
        box.addView(tgt);""", "pv-into-target-row")

m = rep(m, """        LinearLayout tgt = new LinearLayout(this);
        tgt.setOrientation(LinearLayout.HORIZONTAL);
        final Button[] tbtns = new Button[3];""", """        LinearLayout tgt = new LinearLayout(this);
        tgt.setOrientation(LinearLayout.HORIZONTAL);
        tgt.setGravity(Gravity.CENTER_VERTICAL);
        final Button[] tbtns = new Button[3];""", "tgt-gravity")

m = rep(m, """        box.addView(sideBySide, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));""",
        """        box.addView(sideBySide, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        TextView tipT = new TextView(this);
        tipT.setText("点色板或调色盘取色，右侧方格是当前颜色的预览");
        tipT.setTextSize(11);
        tipT.setTextColor(0xFF8A93AD);
        tipT.setPadding(dp(2), dp(8), 0, 0);
        box.addView(tipT);""", "palette-tip")

open(MAIN, "w", encoding="utf-8").write(m)

# ---------------- IslandService：拾音灯更灵敏 + 常亮底光；逐字字号微调 ----------------
s = open(ISLAND, encoding="utf-8").read()

# 麦克风电平归一化：原来阈值 2400 太高，平板外放几乎测不到
s = rep(s, """                        float lv = (float) Math.min(1.0, Math.sqrt(sum / n) / 2400.0);
                        micLv = micLv * 0.6f + lv * 0.4f;""",
        """                        float lv = (float) Math.min(1.0, Math.sqrt(sum / n) / 620.0);
                        micLv = micLv * 0.5f + lv * 0.5f;""", "mic-level")

# 省电 + 避免录音失败时 40ms 一次的重建风暴
s = rep(s, """    private volatile float micLv;
    private volatile boolean micRun;""", """    private volatile float micLv;
    private volatile boolean micRun;
    private volatile long micTry;""", "mic-try-field")

s = rep(s, """                if (mic == null && !micRun && getSharedPreferences("lx", MODE_PRIVATE)
                        .getBoolean("screen_light", false)) startMic();""",
        """                if (mic == null && !micRun && System.currentTimeMillis() - micTry > 1200
                        && getSharedPreferences("lx", MODE_PRIVATE)
                        .getBoolean("screen_light", false)) startMic();""", "mic-retry")

s = rep(s, """    private void startMic() {
        if (mic != null || micRun) return;""", """    private void startMic() {
        if (mic != null || micRun) return;
        micTry = System.currentTimeMillis();""", "mic-try-set")

# 绘制：加常亮底光 + 随节拍呼吸，光带更宽、更亮
s = rep(s, """            lv += (micLv - lv) * 0.45f;
            float a = Math.min(1f, lv * 1.7f);
            if (a <= 0.02f) return;
            int w = getWidth(), h = getHeight();
            if (w == 0 || h == 0) return;
            float band = 60 * dens * (0.5f + 0.65f * a);""",
        """            lv += (micLv - lv) * 0.35f;
            float breathe = 0.5f + 0.5f * (float) Math.sin(ph * 0.75f);
            float a = Math.min(1f, 0.20f + lv * 2.8f * (0.70f + 0.50f * breathe));
            if (a <= 0.02f) return;
            int w = getWidth(), h = getHeight();
            if (w == 0 || h == 0) return;
            float band = 70 * dens * (0.55f + 0.75f * a);""", "glow-draw")

s = rep(s, """            gp.setAlpha((int) (a * 215));""", """            gp.setAlpha((int) (a * 225));""", "glow-alpha")

# 逐字律动：放大更明显一点
s = rep(s, """        private static final float HL = 1.28f;""", """        private static final float HL = 1.34f;""", "hl-ratio")

open(ISLAND, "w", encoding="utf-8").write(s)

# ---------------- build.gradle ----------------
g = open(GRADLE, encoding="utf-8").read()
g = rep(g, """        versionCode 32
        versionName "4.2" // v59""", """        versionCode 33
        versionName "4.3" // v60""", "version")
open(GRADLE, "w", encoding="utf-8").write(g)

print("v60 patched ok")
