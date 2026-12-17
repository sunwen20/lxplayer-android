# -*- coding: utf-8 -*-
"""v4: 免源默认关闭 + 标题三击隐藏开关；歌词已唱红色；改名 声屿。"""
import io
import os

APP = os.path.join("app", "src", "main")
MAIN = os.path.join(APP, "java", "com", "local", "lxplayer", "MainActivity.java")
LYR = os.path.join(APP, "java", "com", "local", "lxplayer", "LyricsActivity.java")
NOW = os.path.join(APP, "java", "com", "local", "lxplayer", "NowPlayingActivity.java")
GRADLE = os.path.join("app", "build.gradle")


def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("marker %s hit %d times" % (tag, n))
    return text.replace(old, new)


# ---------- build.gradle ----------
g = read(GRADLE)
g = rep(g, "        versionCode 5\n", "        versionCode 6\n", "vc")
g = rep(g, '        versionName "1.4"\n', '        versionName "1.5"\n', "vn")
g = rep(g, r'        resValue "string", "app_name", "\u97f3\u6e90\u64ad\u653e\u5668"',
        r'        resValue "string", "app_name", "\u58f0\u5c7f"', "appname")
write(GRADLE, g)

# ---------- MainActivity ----------
m = read(MAIN)

m = rep(m, r'        title.setText("\u97f3\u6e90\u64ad\u653e\u5668");',
        r'        title.setText("\u58f0\u5c7f");', "title")

m = rep(m, "        root.addView(title);\n",
        '''        root.addView(title);
        final long[] taps = new long[]{0L, 0L};
        title.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                long n = System.currentTimeMillis();
                if (n - taps[0] < 900L) taps[1]++;
                else taps[1] = 1L;
                taps[0] = n;
                if (taps[1] >= 3L) {
                    taps[1] = 0L;
                    taps[0] = 0L;
                    toggleDirect();
                }
            }
        });
''', "taptarget")

m = rep(m, r'''    private String engineName = "\u65e0\u97f3\u6e90\uff08\u9177\u6211\u76f4\u8fde\uff09";''',
        r'''    private String engineName = "\u672a\u5bfc\u5165\u97f3\u6e90";''', "engineName")

m = rep(m, r'''        if (sp == null || !new File(sp).exists()) {
            String d = LxEngine.direct(t.source, t.songmid, quality);
            if (d != null) {
                return d;
            }
            throw new Exception("\u6ca1\u5bfc\u5165\u97f3\u6e90\uff1a\u53ea\u6709\u9177\u6211\u7684\u6b4c\u80fd\u514d\u6e90\u76f4\u8fde");
        }''',
        r'''        if (sp == null || !new File(sp).exists()) {
            if (directOn()) {
                String d = LxEngine.direct(t.source, t.songmid, quality);
                if (d != null) {
                    return d;
                }
            }
            throw new Exception("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\uff1a\u5148\u5728\u201c\u97f3\u6e90\u7ba1\u7406\u201d\u91cc\u5bfc\u5165\u4e00\u4e2a .js");
        }''', "resolve")

m = rep(m, r'''        tip.setText("\u70b9\u4e00\u4e2a\u5373\u5207\u6362\uff1b\u6ca1\u97f3\u6e90\u4e5f\u80fd\u64ad\u9177\u6211\u7684\u6b4c");''',
        r'''        tip.setText("\u70b9\u4e00\u4e2a\u5373\u5207\u6362\u97f3\u6e90\uff1b\u4e5f\u53ef\u4ee5\u5bfc\u5165\u65b0\u7684 .js");''', "tip")

m = rep(m, r'''            e.setText("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\u3002\u73b0\u5728\u53ef\u4ee5\u5148\u7528\u9177\u6211\u76f4\u8fde\u542c\u6b4c\u3002");''',
        r'''            e.setText("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\u3002\u70b9\u4e0b\u9762\u5bfc\u5165\u4e00\u4e2a .js \u5373\u53ef\u5f00\u59cb\u542c\u6b4c\u3002");''', "empty")

m = rep(m, r'''        rowA.addView(btn("\u5bfc\u5165\u65b0\u97f3\u6e90", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_SRC);
            }
        }), lp1());
        rowA.addView(btn("\u7528\u514d\u6e90\u76f4\u8fde", new View.OnClickListener() {
            public void onClick(View v) {
                clearSource();
                d.dismiss();
            }
        }), lp1());''',
        r'''        rowA.addView(btn("\u5bfc\u5165\u65b0\u97f3\u6e90", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_SRC);
            }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));''', "rowA")

m = rep(m, r'''        getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove("src").apply();
        engineName = "\u65e0\u97f3\u6e90\uff08\u9177\u6211\u76f4\u8fde\uff09";
        updateStatus();
        toast("\u5df2\u5207\u5230\u514d\u6e90\u76f4\u8fde");
    }''',
        r'''        getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove("src").apply();
        engineName = "\u672a\u5bfc\u5165\u97f3\u6e90";
        updateStatus();
    }

    private boolean directOn() {
        return getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("direct", false);
    }

    private void toggleDirect() {
        boolean v = !directOn();
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("direct", v).apply();
        updateStatus();
    }''', "clearSource")

write(MAIN, m)

# ---------- LyricsActivity ----------
l = read(LYR)
l = rep(l, '''    private void style() {
        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            int d = Math.abs(i - hi);
            if (i == hi) {
                v.setTextColor(Color.WHITE);
                v.setTextSize(24);
                v.setTypeface(Typeface.DEFAULT_BOLD);
            } else {
                v.setTextColor(d <= 2 || hi < 0 ? Color.rgb(200, 208, 232) : Color.rgb(105, 115, 145));
                v.setTextSize(18);
                v.setTypeface(Typeface.DEFAULT);
            }
        }
    }''',
        '''    private void style() {
        final int RED = Color.rgb(255, 77, 99);
        final int RED_DIM = Color.rgb(206, 58, 82);
        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            int d = Math.abs(i - hi);
            if (i == hi) {
                v.setTextColor(Color.WHITE);
                v.setTextSize(24);
                v.setTypeface(Typeface.DEFAULT_BOLD);
            } else if (hi >= 0 && i < hi) {
                v.setTextColor(d <= 3 ? RED : RED_DIM);
                v.setTextSize(18);
                v.setTypeface(Typeface.DEFAULT);
            } else {
                v.setTextColor(d <= 2 || hi < 0 ? Color.rgb(200, 208, 232) : Color.rgb(105, 115, 145));
                v.setTextSize(18);
                v.setTypeface(Typeface.DEFAULT);
            }
        }
    }''', "lyrstyle")
write(LYR, l)

# ---------- NowPlayingActivity ----------
w = read(NOW)
w = rep(w, '''            if (i == idx) {
                v.setTextColor(Color.rgb(255, 255, 255));
                v.setTextSize(19);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else {
                v.setTextColor(Color.rgb(130, 140, 170));
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(d <= 2 ? 0.85f : 0.5f);
            }''',
        '''            if (i == idx) {
                v.setTextColor(Color.rgb(255, 255, 255));
                v.setTextSize(19);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else if (idx >= 0 && i < idx) {
                v.setTextColor(d <= 3 ? Color.rgb(255, 77, 99) : Color.rgb(196, 56, 78));
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(1f);
            } else {
                v.setTextColor(Color.rgb(130, 140, 170));
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(d <= 2 ? 0.85f : 0.5f);
            }''', "nowstyle")
write(NOW, w)

print("patch v4 ok")
