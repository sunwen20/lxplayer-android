# -*- coding: utf-8 -*-
import os
from PIL import Image, ImageDraw, ImageFilter

S = 1024
SS = 2
N = S * SS
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}

BARS = 7
HEIGHTS = [0.42, 0.66, 0.92, 0.58, 1.00, 0.74, 0.50]

BG_TL = (11, 14, 40)
BG_BR = (46, 20, 82)
CYAN = (34, 211, 238)
PINK = (244, 114, 182)
RED = (255, 74, 96)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def diag_gradient(size, c1, c2):
    img = Image.new("RGB", (1, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        d.point((0, y), lerp(c1, c2, y / (size - 1.0)))
    return img.resize((size, size), Image.BILINEAR)


def glow(size, cx, cy, r, color, strength):
    layer = Image.new("RGB", (size, size), (0, 0, 0))
    gd = ImageDraw.Draw(layer)
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    return layer, strength


def build(out_dir, preview=None):
    base = diag_gradient(N, BG_TL, BG_BR).convert("RGB")

    g1, s1 = glow(N, int(N * 0.12), int(N * 0.10), int(N * 0.55), (0, 96, 128), 0.55)
    base = Image.blend(base, g1, s1)
    g2, s2 = glow(N, int(N * 0.95), int(N * 0.95), int(N * 0.60), (110, 20, 90), 0.55)
    base = Image.blend(base, g2, s2)
    g3, s3 = glow(N, int(N * 0.80), int(N * 0.12), int(N * 0.34), (150, 40, 120), 0.35)
    base = Image.blend(base, g3, s3)

    # 中央玻璃卡片
    tile = int(N * 0.62)
    x0 = (N - tile) // 2
    y0 = (N - tile) // 2
    r = int(tile * 0.26)

    shadow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([x0 - int(tile * 0.02), y0 + int(tile * 0.05),
                          x0 + tile + int(tile * 0.02), y0 + tile + int(tile * 0.09)],
                         radius=r, fill=(4, 4, 16, 210))
    shadow = shadow.filter(ImageFilter.GaussianBlur(int(tile * 0.05)))
    base = Image.alpha_composite(base.convert("RGBA"), shadow).convert("RGB")

    # 卡片内透光：竖向白→透明 + 左上柔光
    grad = Image.new("L", (1, N))
    gp = grad.load()
    for y in range(N):
        t = y / (N - 1.0)
        gp[0, y] = int(96 * (1.0 - t) + 12)
    grad = grad.resize((N, N), Image.BILINEAR)
    fill = Image.new("RGBA", (N, N), (255, 255, 255, 255))
    fill.putalpha(grad)

    tm = Image.new("L", (N, N), 0)
    ImageDraw.Draw(tm).rounded_rectangle([x0, y0, x0 + tile, y0 + tile], radius=r, fill=255)
    glass = Image.composite(fill, Image.new("RGBA", (N, N), (0, 0, 0, 0)), tm)

    halo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([x0 - tile * 0.1, y0 - tile * 0.35, x0 + tile * 0.85, y0 + tile * 0.75], fill=(120, 220, 255, 60))
    halo = halo.filter(ImageFilter.GaussianBlur(int(tile * 0.16)))
    glass = Image.alpha_composite(glass, Image.composite(halo, Image.new("RGBA", (N, N), (0, 0, 0, 0)), tm))

    gd = ImageDraw.Draw(glass)
    gd.rounded_rectangle([x0, y0, x0 + tile, y0 + tile], radius=r, outline=(255, 255, 255, 60),
                         width=max(2, int(N * 0.004)))
    base = Image.alpha_composite(base.convert("RGBA"), glass).convert("RGB")

    # 波形
    inner = tile * 0.72
    bx = x0 + (tile - inner) / 2.0
    gapRatio = 0.62
    bw = inner / (BARS + (BARS - 1) * gapRatio)
    gap = bw * gapRatio
    maxh = tile * 0.50
    cy = N / 2.0

    mask = Image.new("L", (N, N), 0)
    md = ImageDraw.Draw(mask)
    for i in range(BARS):
        h = maxh * HEIGHTS[i]
        left = bx + i * (bw + gap)
        md.rounded_rectangle([left, cy - h / 2.0, left + bw, cy + h / 2.0], radius=bw / 2.0, fill=255)

    color = Image.new("RGB", (N, N), (0, 0, 0))
    cd = ImageDraw.Draw(color)
    for i in range(BARS):
        c = RED if i == 4 else lerp(CYAN, PINK, i / (BARS - 1.0))
        h = maxh * HEIGHTS[i]
        left = bx + i * (bw + gap)
        cd.rounded_rectangle([left - bw, cy - h / 2.0 - bw, left + 2 * bw, cy + h / 2.0 + bw],
                             radius=bw, fill=c)
    glow_col = color.filter(ImageFilter.GaussianBlur(int(N * 0.022)))
    color = color.filter(ImageFilter.GaussianBlur(int(N * 0.0015)))

    bars = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    bars.paste(color, (0, 0), mask)
    bars.paste(glow_col, (0, 0), mask.filter(ImageFilter.GaussianBlur(int(N * 0.01))))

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
