#!/usr/bin/env python3
# v72: 悬浮歌词残影收紧——从“糊成一片”调成“贴身光晕”（对齐天际屏观感）
#  - 残影缩放 1.40/1.78 -> 1.06/1.26（字形还能认出来，不再是一团糊影）
#  - 残影模糊 5/13 -> 1.8/6.0，透明度 0.40/0.20 -> 0.55/0.26（更实、更亮）
#  - onMeasure 预留宽度同步收窄到 1.26，避免药丸被撑宽、字被拉偏
#  - 涟漪圆环略收（0.62->0.45、3.0->2.4dp），中心辉光稍减，别抢文字
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAND = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRADLE = os.path.join(ROOT, "app/build.gradle")

s = io.open(ISLAND, encoding="utf-8").read()


def must_replace(src, old, new, count=1):
    if old not in src:
        raise SystemExit("anchor not found: %r" % old[:90])
    return src.replace(old, new, count)


if "1.06f, 1.26f" in s:
    print("v72 already applied to IslandService")
else:
    # 1) 残影收紧
    s = must_replace(
        s,
        "            float[] scales = {1.40f, 1.78f};\n"
        "            float[] blurs = {5f, 13f};\n"
        "            float[] alphas = {0.40f, 0.20f};",
        "            float[] scales = {1.06f, 1.26f};\n"
        "            float[] blurs = {1.8f, 6f};\n"
        "            float[] alphas = {0.55f, 0.26f};")

    # 2) 测量时预留宽度同步收窄
    s = must_replace(
        s,
        "            float ghostW = plainWidth(text) * 1.85f;",
        "            float ghostW = plainWidth(text) * 1.26f;")

    # 3) 涟漪收一点，别压字
    s = must_replace(
        s,
        "                    new int[]{0x8C22D3EE, 0x3A2DD4BF, 0x002DD4BF},",
        "                    new int[]{0x6622D3EE, 0x2E2DD4BF, 0x002DD4BF},")
    s = must_replace(
        s,
        "                int a = (int) (alpha * (1f - ph) * 0.62f);",
        "                int a = (int) (alpha * (1f - ph) * 0.45f);")
    s = must_replace(
        s,
        "                rp.setStrokeWidth(3.0f * dens);",
        "                rp.setStrokeWidth(2.4f * dens);")

    io.open(ISLAND, "w", encoding="utf-8").write(s)
    print("v72 patched ok")

# ---- version bump ----
g = io.open(GRADLE, encoding="utf-8").read()
g = re.sub(r'versionCode \d+', 'versionCode 45', g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.5" // v72', g)
io.open(GRADLE, "w", encoding="utf-8").write(g)
print("gradle -> 45 / 5.5")
