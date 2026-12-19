# -*- coding: utf-8 -*-
"""Yun Yao launcher icon: pink line cloud + music note on a dark background.

Run by CI as `python3 tools/make_icon.py`. Writes ic_launcher.png into
app/src/main/res/mipmap-* and a preview to out/icon.png.
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 1024
SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}

BG = (20, 20, 26)
PINK = (236, 152, 178)


def cloud_mask():
    """Solid cloud silhouette: three bumps over a flat base."""
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([231, 485, 481, 735], fill=255)
    d.ellipse([357, 400, 667, 710], fill=255)
    d.ellipse([543, 485, 793, 735], fill=255)
    d.rectangle([255, 600, 769, 735], fill=255)
    return m


def draw_icon():
    base = Image.new("RGB", (S, S), BG)

    # Cloud outline: erode the solid silhouette, keep only the outer ring.
    solid = cloud_mask()
    eroded = solid.filter(ImageFilter.MinFilter(25))
    ring = ImageChops.subtract(solid, eroded)
    base.paste(PINK, (0, 0), ring)

    d = ImageDraw.Draw(base)
    # Music note: filled head, stem, flag.
    d.ellipse([600, 300, 700, 358], fill=PINK)
    d.rectangle([692, 150, 714, 305], fill=PINK)
    d.arc([700, 150, 812, 270], 270, 95, fill=PINK, width=24)
    return base


def build(out_dir, preview=None):
    base = draw_icon()

    if out_dir:
        root = os.path.join(out_dir, "app", "src", "main", "res")
        for name, px in SIZES.items():
            d = os.path.join(root, "mipmap-" + name)
            os.makedirs(d, exist_ok=True)
            base.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher.png"))
        os.makedirs(os.path.join(out_dir, "out"), exist_ok=True)
        base.save(os.path.join(out_dir, "out", "icon.png"))

    if preview:
        base.save(preview)
    return base


if __name__ == "__main__":
    build(".", None)
    print("icon ok")
