# -*- coding: utf-8 -*-
import os
from PIL import Image, ImageDraw, ImageFilter

S = 1024
SS = 2
N = S * SS
BARS = 10
HEIGHTS = [0.34, 0.54, 0.82, 0.60, 1.00, 0.84, 0.94, 0.56, 0.70, 0.40]
CYAN = (34, 211, 238)
PINK = (244, 114, 182)
TOP = (10, 12, 34)
BOT = (44, 18, 70)
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def build():
    img = Image.new("RGB", (1, N))
    d = ImageDraw.Draw(img)
    for y in range(N):
        d.point((0, y), lerp(TOP, BOT, y / (N - 1)))
    base = img.resize((N, N), Image.BILINEAR)

    glow = Image.new("RGB", (N, N), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    r1 = int(N * 0.60)
    gd.ellipse([int(-N * 0.2), int(-N * 0.24), int(-N * 0.2) + r1, int(-N * 0.24) + r1], fill=(0, 70, 90))
    r2 = int(N * 0.66)
    gd.ellipse([N - r2 + int(N * 0.12), N - r2 + int(N * 0.14), N + int(N * 0.12), N + int(N * 0.14)], fill=(70, 20, 70))
    base = Image.blend(base, glow, 0.45)

    total = 0.76 * N
    gap = total / (BARS + (BARS - 1) * 0.32)
    bw = gap * 0.78
    gap = (total - bw * BARS) / (BARS - 1)
    x0 = (N - total) / 2.0
    maxh = 0.54 * N
    cy = N / 2.0

    bars = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bars)
    for i in range(BARS):
        h = maxh * HEIGHTS[i]
        left = x0 + i * (bw + gap)
        bd.rounded_rectangle([left, cy - h / 2.0, left + bw, cy + h / 2.0], radius=bw / 2.0, fill=(255, 255, 255, 255))

    color = Image.new("RGB", (N, N))
    cd = ImageDraw.Draw(color)
    for i in range(BARS):
        c = lerp(CYAN, PINK, i / (BARS - 1))
        h = maxh * HEIGHTS[i]
        left = x0 + i * (bw + gap)
        cd.rounded_rectangle([left - bw, cy - h / 2.0 - bw, left + 2 * bw, cy + h / 2.0 + bw], radius=bw, fill=c)
    color = color.filter(ImageFilter.GaussianBlur(int(N * 0.028)))

    out = Image.composite(color, base, bars.split()[3].filter(ImageFilter.GaussianBlur(int(N * 0.01))))
    out = out.resize((S, S), Image.LANCZOS)

    root = os.path.join("app", "src", "main", "res")
    for name, px in SIZES.items():
        d = os.path.join(root, "mipmap-" + name)
        os.makedirs(d, exist_ok=True)
        out.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher.png"))
    os.makedirs("out", exist_ok=True)
    out.save(os.path.join("out", "icon.png"))


build()
print("icon ok")
