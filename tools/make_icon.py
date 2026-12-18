# -*- coding: utf-8 -*-
"""声屿播放器启动图标 — 鲜艳液态玻璃风。

CI 中由 `python3 tools/make_icon.py` 调用，向 app/src/main/res/mipmap-* 写出
ic_launcher.png，并在 out/icon.png 落一份预览图。
"""
import os
from PIL import Image, ImageDraw, ImageFilter

S = 1024
SS = 2
N = S * SS
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}

BARS = 7
# 液态起伏的柱高（相对最大高度）
HEIGHTS = [0.46, 0.68, 0.90, 0.60, 1.00, 0.76, 0.52]

# 鲜艳背景渐变：亮蓝 -> 紫罗兰 -> 品红
BG_A = (37, 99, 255)
BG_B = (124, 58, 237)
BG_C = (255, 61, 142)

# 波形配色：青 -> 紫 -> 粉 -> 琥珀
CYAN = (34, 211, 238)
VIOLET = (167, 139, 250)
PINK = (255, 92, 138)
AMBER = (255, 194, 75)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient_bg():
    """三段对角线渐变背景（先在 256 小画布渲染再放大，避免逐像素慢循环）。"""
    g0 = 256
    g = Image.new("RGB", (g0, g0))
    px = g.load()
    for y in range(g0):
        for x in range(g0):
            t = (x + y) / (2.0 * (g0 - 1))
            if t < 0.5:
                c = lerp(BG_A, BG_B, t / 0.5)
            else:
                c = lerp(BG_B, BG_C, (t - 0.5) / 0.5)
            px[x, y] = c
    return g.resize((N, N), Image.BILINEAR)


def glow_blob(base, cx, cy, r, color, alpha):
    """一团柔边霓虹光晕，按透明度叠到 base 上。"""
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.45))
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def squircle_mask(box, radius):
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def build(out_dir, preview=None):
    base = gradient_bg()

    # 背景霓虹光斑
    base = glow_blob(base, int(N * 0.10), int(N * 0.08), int(N * 0.52), CYAN, 120)
    base = glow_blob(base, int(N * 0.96), int(N * 0.96), int(N * 0.55), PINK, 130)
    base = glow_blob(base, int(N * 0.86), int(N * 0.10), int(N * 0.30), AMBER, 80)

    # ---- 液态玻璃主体：大圆角方块 ----
    pad = int(N * 0.09)
    box = [pad, pad, N - pad, N - pad]
    radius = int((N - 2 * pad) * 0.34)
    mask = squircle_mask(box, radius)

    glass = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    # 磨砂玻璃底色：白色半透明（偏透，保留背景鲜艳底色）
    gd.rounded_rectangle(box, radius=radius, fill=(255, 255, 255, 52))

    # 顶部高光（镜面反光）
    gloss = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    gld = ImageDraw.Draw(gloss)
    gld.ellipse([box[0] + int(N * 0.05), box[1] - int(N * 0.16),
                 box[2] - int(N * 0.05), box[1] + int(N * 0.34)],
                fill=(255, 255, 255, 90))
    gloss = gloss.filter(ImageFilter.GaussianBlur(int(N * 0.045)))
    glass = Image.alpha_composite(glass, Image.composite(
        gloss, Image.new("RGBA", (N, N), (0, 0, 0, 0)), mask))

    # 底部内阴影（玻璃厚度感）
    shade = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.rounded_rectangle([box[0], box[3] - int(N * 0.20),
                          box[2], box[3] + int(N * 0.02)],
                         radius=radius, fill=(20, 10, 60, 70))
    shade = shade.filter(ImageFilter.GaussianBlur(int(N * 0.05)))
    glass = Image.alpha_composite(glass, Image.composite(
        shade, Image.new("RGBA", (N, N), (0, 0, 0, 0)), mask))

    # 玻璃内悬浮的液态小气泡
    bubbles = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bubbles)
    bd.ellipse([box[0] + int(N * 0.16), box[1] + int(N * 0.14),
                box[0] + int(N * 0.27), box[1] + int(N * 0.25)],
               fill=(255, 255, 255, 55))
    bd.ellipse([box[2] - int(N * 0.24), box[1] + int(N * 0.24),
                box[2] - int(N * 0.16), box[1] + int(N * 0.32)],
               fill=(255, 255, 255, 40))
    bubbles = bubbles.filter(ImageFilter.GaussianBlur(int(N * 0.012)))
    glass = Image.alpha_composite(glass, Image.composite(
        bubbles, Image.new("RGBA", (N, N), (0, 0, 0, 0)), mask))

    # 玻璃边缘高光描边
    gd2 = ImageDraw.Draw(glass)
    gd2.rounded_rectangle(box, radius=radius, outline=(255, 255, 255, 110),
                          width=max(3, int(N * 0.006)))

    base = Image.alpha_composite(base.convert("RGBA"),
                                 Image.composite(glass,
                                                 Image.new("RGBA", (N, N), (0, 0, 0, 0)),
                                                 mask)).convert("RGB")

    # ---- 液态声波柱 ----
    inner = (N - 2 * pad) * 0.56
    bx = (N - inner) / 2.0
    gap_ratio = 0.58
    bw = inner / (BARS + (BARS - 1) * gap_ratio)
    gap = bw * gap_ratio
    maxh = (N - 2 * pad) * 0.46
    cy = N / 2.0

    def bar_color(i):
        t = i / (BARS - 1.0)
        if t < 0.34:
            return lerp(CYAN, VIOLET, t / 0.34)
        if t < 0.67:
            return lerp(VIOLET, PINK, (t - 0.34) / 0.33)
        return lerp(PINK, AMBER, (t - 0.67) / 0.33)

    bar_mask = Image.new("L", (N, N), 0)
    bmd = ImageDraw.Draw(bar_mask)
    color = Image.new("RGB", (N, N), (0, 0, 0))
    cd = ImageDraw.Draw(color)
    for i in range(BARS):
        h = maxh * HEIGHTS[i]
        left = bx + i * (bw + gap)
        right = left + bw
        bmd.rounded_rectangle([left, cy - h / 2.0, right, cy + h / 2.0],
                              radius=bw / 2.0, fill=255)
        c = bar_color(i)
        cd.rounded_rectangle([left, cy - h / 2.0, right, cy + h / 2.0],
                             radius=bw / 2.0, fill=c)

    # 柱体辉光
    glow_col = color.filter(ImageFilter.GaussianBlur(int(N * 0.024)))
    color = color.filter(ImageFilter.GaussianBlur(int(N * 0.0015)))

    bars = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    bars.paste(glow_col, (0, 0), bar_mask)
    bars.paste(color, (0, 0), bar_mask)
    base = Image.alpha_composite(base.convert("RGBA"), bars).convert("RGB")

    out = base.resize((S, S), Image.LANCZOS)

    if out_dir:
        root = os.path.join(out_dir, "app", "src", "main", "res")
        for name, px in SIZES.items():
            d = os.path.join(root, "mipmap-" + name)
            os.makedirs(d, exist_ok=True)
            out.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher.png"))
        os.makedirs(os.path.join(out_dir, "out"), exist_ok=True)
        out.save(os.path.join(out_dir, "out", "icon.png"))

    if preview:
        out.save(preview)
    return out


if __name__ == "__main__":
    build(".", None)
    print("icon ok")
