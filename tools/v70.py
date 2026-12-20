#!/usr/bin/env python3
# v70: 悬浮歌词氛围加强（v68 真机效果偏弱）
#  - 残影：硬件加速下 BlurMaskFilter 会失效，给歌词 View 开软件层，让模糊真正生效，
#    并提高残影透明度与青蓝亮度（真机原来几乎看不见）
#  - 涟漪：提高圆环透明度与线宽、加强中心青蓝径向辉光
#  - 无歌词（只有歌名）时不再把歌名当歌词高亮跳动
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAND = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/IslandService.java")
GRADLE = os.path.join(ROOT, "app/build.gradle")

s = io.open(ISLAND, encoding="utf-8").read()


def must_replace(src, old, new, count=1):
    if old not in src:
        raise SystemExit("anchor not found: %r" % old[:90])
    return src.replace(old, new, count)


if "LAYER_TYPE_SOFTWARE" in s:
    print("v70 already applied to IslandService")
else:
    # 1) 软件层：BlurMaskFilter 只在软件渲染下生效
    s = must_replace(
        s,
        "            scaledDensity = getResources().getDisplayMetrics().scaledDensity;\n",
        "            scaledDensity = getResources().getDisplayMetrics().scaledDensity;\n"
        "            // 模糊残影依赖 BlurMaskFilter，硬件层下无效，这里用软件层绘制\n"
        "            setLayerType(View.LAYER_TYPE_SOFTWARE, null);\n")

    # 2) 残影更明显：更亮、更实的青蓝色放大衬字
    s = must_replace(
        s,
        "            float[] scales = {1.45f, 1.85f};\n"
        "            float[] blurs = {10f, 18f};\n"
        "            float[] alphas = {0.18f, 0.09f};",
        "            float[] scales = {1.40f, 1.78f};\n"
        "            float[] blurs = {5f, 13f};\n"
        "            float[] alphas = {0.40f, 0.20f};")
    s = must_replace(
        s,
        "                        0xFF22D3EE, 0xFF2DD4BF, Shader.TileMode.CLAMP));",
        "                        0xFF4BE3F7, 0xFF2DD4BF, Shader.TileMode.CLAMP));")

    # 3) 涟漪更清楚：中心辉光更亮、圆环更实
    s = must_replace(
        s,
        "                    new int[]{0x5522D3EE, 0x222DD4BF, 0x002DD4BF},",
        "                    new int[]{0x8C22D3EE, 0x3A2DD4BF, 0x002DD4BF},")
    s = must_replace(
        s,
        "                int a = (int) (alpha * (1f - ph) * 0.32f);",
        "                int a = (int) (alpha * (1f - ph) * 0.62f);")
    s = must_replace(
        s,
        "                rp.setStrokeWidth(2.2f * dens);",
        "                rp.setStrokeWidth(3.0f * dens);")

    # 4) 只有歌名（无歌词）时不高亮跳动（只改 refreshUi 里那一处，
    #    lrcAnim 里也有同名调用，那里没有 hasLrc，不能动）
    s = must_replace(
        s,
        "        lrcTv.setLrcText(hasLrc ? l : t);\n"
        "        lrcTv.setLineFrac(MainActivity.sLineFrac());",
        "        lrcTv.setLrcText(hasLrc ? l : t);\n"
        "        lrcTv.setLineFrac(hasLrc ? MainActivity.sLineFrac() : -1f);")

    io.open(ISLAND, "w", encoding="utf-8").write(s)
    print("v70 patched ok")

# ---- version bump ----
g = io.open(GRADLE, encoding="utf-8").read()
g = re.sub(r'versionCode \d+', 'versionCode 43', g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.3" // v70', g)
io.open(GRADLE, "w", encoding="utf-8").write(g)
print("gradle -> 43 / 5.3")
