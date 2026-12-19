# -*- coding: utf-8 -*-
"""v66: 字号上限 24sp→36sp；大字歌词页（LyricsActivity）字号跟随「字号」设置。版本 4.9。"""
GRADLE = "app/build.gradle"
M = "app/src/main/java/com/local/lxplayer/MainActivity.java"
L = "app/src/main/java/com/local/lxplayer/LyricsActivity.java"

# ---------- 1. 设置里字号滑条上限 ----------
s = open(M, encoding="utf-8").read()
a = 'root.addView(islandSeekRow("\u5b57\u53f7", 12, 24, p.getInt("island_size", 16), "island_size", "sp"));'
if a not in s:
    raise SystemExit("anchor fail [size row]")
s = s.replace(a, 'root.addView(islandSeekRow("\u5b57\u53f7", 12, 36, p.getInt("island_size", 16), "island_size", "sp"));', 1)
open(M, "w", encoding="utf-8").write(s)

# ---------- 2. 大字歌词页字号跟随设置 ----------
t = open(L, encoding="utf-8").read()
old = '''        private float baseSize() {
            float sp = st == 1 ? 24f : 17f;
            return sp * getResources().getDisplayMetrics().scaledDensity;
        }'''
new = '''        private float baseSize() {
            int sz = 16;
            try {
                sz = getContext().getSharedPreferences("lx", 0).getInt("island_size", 16);
            } catch (Throwable ignored) {
            }
            if (sz < 12) sz = 12;
            if (sz > 36) sz = 36;
            float sp = st == 1 ? sz * 1.5f : sz * 1.06f;
            return sp * getResources().getDisplayMetrics().scaledDensity;
        }'''
if old not in t:
    raise SystemExit("anchor fail [baseSize]")
t = t.replace(old, new)
open(L, "w", encoding="utf-8").write(t)

# ---------- 3. 版本 ----------
g = open(GRADLE, encoding="utf-8").read()
g = g.replace("        versionCode 38", "        versionCode 39")
g = g.replace('        versionName "4.8" // v65', '        versionName "4.9" // v66')
open(GRADLE, "w", encoding="utf-8").write(g)
print("v66 patched ok")
