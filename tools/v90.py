#!/usr/bin/env python3
# v90: 仪表投屏文字样式独立设置
# - cluster_dark: 深色文字 + 白色描边/阴影（浅色仪表底）；关闭后恢复白色文字
# - 主/副歌词透明度区分；字号仍由 cluster_sp 控制
# - 车载增强面板新增“深色文字（浅色仪表）”开关，切换即时生效
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLUSTER = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/ClusterOut.java")
MAIN = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/MainActivity.java")
GRADLE = os.path.join(ROOT, "app/build.gradle")

def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()

def write(p, s):
    with io.open(p, "w", encoding="utf-8") as f:
        f.write(s)

def must_replace(src, old, new, tag):
    if old not in src:
        raise SystemExit("v90 missing anchor: " + tag)
    if src.count(old) != 1:
        raise SystemExit("v90 anchor not unique (%d): %s" % (src.count(old), tag))
    return src.replace(old, new)

# ---------- ClusterOut.java ----------
s = read(CLUSTER)

if "darkNow()" not in s:
    s = must_replace(s,
"""        curTv = new TextView(c);
        curTv.setTextColor(Color.rgb(247, 250, 255));
        curTv.setTypeface(Typeface.DEFAULT_BOLD);
        curTv.setGravity(Gravity.CENTER);
        curTv.setShadowLayer(dp(c, 6), 0, dp(c, 2), 0xE6000000);

        nextTv = new TextView(c);
        nextTv.setTextColor(Color.rgb(160, 172, 202));
        nextTv.setGravity(Gravity.CENTER);
        nextTv.setShadowLayer(dp(c, 4), 0, dp(c, 1), 0xCC000000);
""",
"""        curTv = new TextView(c);
        curTv.setTypeface(Typeface.DEFAULT_BOLD);
        curTv.setGravity(Gravity.CENTER);

        nextTv = new TextView(c);
        nextTv.setGravity(Gravity.CENTER);
""", "cluster text views")

    s = must_replace(s,
"""        applyStyle();
        return box;
    }

    private int spNow() {""",
"""        applyStyle();
        return box;
    }

    private boolean darkNow() {
        try {
            return act != null && act.getSharedPreferences(P, Context.MODE_PRIVATE)
                    .getBoolean("cluster_dark", true);
        } catch (Throwable ignored) {
            return true;
        }
    }

    private void applyColors() {
        if (curTv == null || nextTv == null) return;
        boolean dark = darkNow();
        if (dark) {
            // 浅色仪表底：深色主歌词 + 白色描边/阴影，副歌词用半透明深灰
            curTv.setTextColor(Color.rgb(28, 32, 40));
            curTv.setShadowLayer(dp(act, 3), 0, 0, 0xCCFFFFFF);
            nextTv.setTextColor(0x992B313C);
            nextTv.setShadowLayer(dp(act, 2), 0, 0, 0xAAFFFFFF);
        } else {
            // 深色仪表底：恢复白色主歌词 + 黑色阴影
            curTv.setTextColor(Color.rgb(247, 250, 255));
            curTv.setShadowLayer(dp(act, 6), 0, dp(act, 2), 0xE6000000);
            nextTv.setTextColor(Color.rgb(160, 172, 202));
            nextTv.setShadowLayer(dp(act, 4), 0, dp(act, 1), 0xCC000000);
        }
    }

    private int spNow() {""", "cluster color methods")

if "applyColors();" not in s:
    s = must_replace(s,
"""        if (nextTv != null) nextTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp * 0.55f);
    }
""",
"""        if (nextTv != null) nextTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp * 0.55f);
        applyColors();
    }

    static void refreshStyle() {
        if (I == null) return;
        I.h.post(new Runnable() {
            public void run() { I.applyStyle(); }
        });
    }
""", "cluster applyStyle")

write(CLUSTER, s)

# ---------- MainActivity.java ----------
m = read(MAIN)
if "cluster_dark" not in m:
    m = must_replace(m,
"""        root.addView(islandSeekRow("字号", 20, 34, p.getInt("cluster_sp", 34), "cluster_sp", "sp"));

        TextView st = new TextView(this);""",
"""        root.addView(islandSeekRow("字号", 20, 34, p.getInt("cluster_sp", 34), "cluster_sp", "sp"));

        final android.widget.CheckBox cClusterDark = checkRow("深色文字（浅色仪表底：深色字 + 白描边）",
                p.getBoolean("cluster_dark", true));
        cClusterDark.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("cluster_dark", v).apply();
                ClusterOut.refreshStyle();
                toast(v ? "仪表歌词已切换为深色文字" : "仪表歌词已切换为白色文字");
            }
        });
        root.addView(cClusterDark);

        TextView st = new TextView(this);""", "cluster dark checkbox")
write(MAIN, m)

# ---------- version ----------
g = read(GRADLE)
g = must_replace(g, 'versionCode 62\n', 'versionCode 63\n', "versionCode")
g = must_replace(g, 'versionName "7.2"', 'versionName "7.3"', "versionName")
write(GRADLE, g)

print("v90 ok: cluster dark/light style + switch, version 63/7.3")
