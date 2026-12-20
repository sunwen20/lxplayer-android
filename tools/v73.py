#!/usr/bin/env python3
# v73: 修悬浮歌词“走一圈就再也不出来”
#  - tick 里原来 alive() 一假就 stopSelf，服务被杀后再也没有机会拉起（Android 12+ 后台
#    不允许再 startForegroundService），表现就是回桌面后悬浮歌词彻底消失
#  - 改为：只有“真的没有歌曲”才停服务；宿主 Activity 暂时不可用时只是等一会儿
#  - tick 增加自愈：该显示却显示不出来（attach 失败）时每 400ms 补一次 attach
#  - onUiPause 的延迟任务在服务没起来时再补一次 prepare
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAND = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRADLE = os.path.join(ROOT, "app/build.gradle")

s = io.open(ISLAND, encoding="utf-8").read()


def must_replace(src, old, new, count=1):
    if old not in src:
        raise SystemExit("anchor not found: %r" % old[:90])
    return src.replace(old, new, count)


if "v73 self-heal" in s:
    print("v73 already applied")
else:
    # 1) tick：不再因为宿主暂时不可用就自杀；并自愈补 attach
    old_tick = (
        "    private final Runnable tick = new Runnable() {\n"
        "        public void run() {\n"
        "            if (!alive()) { stopSelf(); return; }\n"
        "            refreshUi();\n"
        "            H.postDelayed(this, 400);\n"
        "        }\n"
        "    };")
    new_tick = (
        "    private final Runnable tick = new Runnable() {\n"
        "        public void run() {\n"
        "            // v73 self-heal: 只有确实没有歌曲时才停服务，避免被杀后再也起不来\n"
        "            if (!MainActivity.hasTrack()) { stopSelf(); return; }\n"
        "            if (MainActivity.inst == null) { H.postDelayed(this, 800); return; }\n"
        "            if (!attached && vis == 0) attach();\n"
        "            refreshUi();\n"
        "            H.postDelayed(this, 400);\n"
        "        }\n"
        "    };")
    s = must_replace(s, old_tick, new_tick)

    # 2) 后台时若服务没起来，再补一次
    old_pending = (
        "        pending = new Runnable() {\n"
        "            public void run() {\n"
        "                if (vis > 0) return;\n"
        "                prepare(c);\n"
        "                if (me != null) me.attach();\n"
        "            }\n"
        "        };")
    new_pending = (
        "        pending = new Runnable() {\n"
        "            public void run() {\n"
        "                if (vis > 0) return;\n"
        "                prepare(c);\n"
        "                if (me != null) { me.attach(); return; }\n"
        "                H.postDelayed(new Runnable() {\n"
        "                    public void run() {\n"
        "                        if (vis > 0) return;\n"
        "                        prepare(c);\n"
        "                        if (me != null) me.attach();\n"
        "                    }\n"
        "                }, 700);\n"
        "            }\n"
        "        };")
    s = must_replace(s, old_pending, new_pending)

    io.open(ISLAND, "w", encoding="utf-8").write(s)
    print("v73 patched ok")

# ---- version bump ----
g = io.open(GRADLE, encoding="utf-8").read()
g = re.sub(r'versionCode \d+', 'versionCode 46', g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.6" // v73', g)
io.open(GRADLE, "w", encoding="utf-8").write(g)
print("gradle -> 46 / 5.6")
