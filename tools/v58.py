# -*- coding: utf-8 -*-
# v58: 歌词改参考视频那种平稳风格
# 1) 悬浮岛：去掉逐字正弦波浪起伏与逐字 HSV 流光，整句水平居中、平稳，仅整体轻微亮度呼吸；
# 2) 悬浮岛：背景全透明（alpha=0）时去掉描边边框线，避免只剩一圈白线；
# 3) 大字歌词页：背景换成参考视频那种青蓝横向渐变；
# 4) 大字歌词页：当前句去掉缩放弹跳，平稳大字，前后句淡化成水印感。
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENG = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
LYR = ROOT / 'app/src/main/java/com/local/lxplayer/LyricsActivity.java'
NL = chr(10)

# ---- 悬浮岛：去波浪/流光 onDraw ----
OLD_DRAW = (
    '        @Override protected void onDraw(Canvas canvas) {' + NL +
    '            if (text.length() == 0 || textPx <= 0) return;' + NL +
    '            int w = getWidth(), h = getHeight();' + NL +
    '            float baseline = h / 2f - (paint.ascent() + paint.descent()) / 2f;' + NL +
    '            float[] widths = new float[text.length()];' + NL +
    '            paint.getTextWidths(text, widths);' + NL +
    '            float total = 0;' + NL +
    '            for (float wd : widths) total += wd;' + NL +
    '            float x = (w - total) / 2f;' + NL +
    '            float[] hsv = new float[3];' + NL +
    '            Color.RGBToHSV(Color.red(baseColor), Color.green(baseColor), Color.blue(baseColor), hsv);' + NL +
    '            for (int i = 0; i < text.length(); i++) {' + NL +
    '                if (x + widths[i] > w) break;' + NL +
    '                char ch = text.charAt(i);' + NL +
    '                float dy = ampPx * (float) Math.sin(phase + i * 0.55);' + NL +
    '                float hh = (hsv[0] + i * 6f + phase * 30f) % 360f;' + NL +
    '                if (hh < 0) hh += 360f;' + NL +
    '                float ss = Math.min(1f, Math.max(0.35f, hsv[1] * 1.05f));' + NL +
    '                float vv = Math.max(0.55f, Math.min(1f,' + NL +
    '                        hsv[2] * (0.92f + 0.08f * (float) Math.sin(phase * 2 + i * 0.4))));' + NL +
    '                paint.setColor(Color.HSVToColor(new float[]{hh, ss, vv}));' + NL +
    '                canvas.drawText(String.valueOf(ch), x, baseline + dy, paint);' + NL +
    '                x += widths[i];' + NL +
    '            }' + NL +
    '        }')

NEW_DRAW = (
    '        @Override protected void onDraw(Canvas canvas) {' + NL +
    '            if (text.length() == 0 || textPx <= 0) return;' + NL +
    '            int w = getWidth(), h = getHeight();' + NL +
    '            float baseline = h / 2f - (paint.ascent() + paint.descent()) / 2f;' + NL +
    '            float tw = paint.measureText(text);' + NL +
    '            float x = (w - tw) / 2f;' + NL +
    '            // 整句水平居中、平稳不跳；仅做整体轻微亮度呼吸，不逐字起伏、不逐字变色。' + NL +
    '            float[] hsv = new float[3];' + NL +
    '            Color.RGBToHSV(Color.red(baseColor), Color.green(baseColor), Color.blue(baseColor), hsv);' + NL +
    '            float vv = Math.max(0.6f, Math.min(1f, hsv[2] * (0.95f + 0.05f * (float) Math.sin(phase))));' + NL +
    '            paint.setColor(Color.HSVToColor(new float[]{hsv[0], hsv[1], vv}));' + NL +
    '            canvas.drawText(text, x, baseline, paint);' + NL +
    '        }')

# ---- 悬浮岛：全透明去边框 ----
OLD_BORDER = (
    '        int pct = sp.getInt("island_alpha", 30);' + NL +
    '        int alpha = Math.round(pct * 2.55f);' + NL +
    '        if (bg != null) bg.setColor((alpha << 24) | 0x151726);')

NEW_BORDER = (
    '        int pct = sp.getInt("island_alpha", 30);' + NL +
    '        int alpha = Math.round(pct * 2.55f);' + NL +
    '        if (bg != null) {' + NL +
    '            bg.setColor((alpha << 24) | 0x151726);' + NL +
    '            // 背景全透明时不再保留描边边框线，避免只剩一圈白线' + NL +
    '            if (alpha <= 0) {' + NL +
    '                bg.setStroke(0, 0x00000000);' + NL +
    '            } else {' + NL +
    '                bg.setStroke(dp(1), 0x33FFFFFF);' + NL +
    '            }' + NL +
    '        }')

# ---- 大字页：青蓝渐变背景 ----
OLD_BG = (
    '        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,' + NL +
    '                new int[]{0xFF070A14, 0xFF12102B, 0xFF25112B}));')

NEW_BG = (
    '        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,' + NL +
    '                new int[]{0xFF0C343D, 0xFF155E6B, 0xFF1F8A96}));')

# ---- 大字页：当前句去弹跳缩放 ----
OLD_STYLE = (
    '            if (i == hi) {' + NL +
    '                v.setTextColor(cNow);' + NL +
    '                v.setTextSize(25);' + NL +
    '                v.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
    '                v.setAlpha(1f);' + NL +
    '                v.setScaleX(1.06f);' + NL +
    '                v.setScaleY(1.06f);' + NL +
    '            } else {' + NL +
    '                v.setTextColor(i < hi ? cPast : cFuture);' + NL +
    '                v.setTextSize(18);' + NL +
    '                v.setTypeface(Typeface.DEFAULT);' + NL +
    '                v.setAlpha(i < hi ? 0.65f : 0.92f);' + NL +
    '                v.setScaleX(1f);' + NL +
    '                v.setScaleY(1f);' + NL +
    '            }')

NEW_STYLE = (
    '            if (i == hi) {' + NL +
    '                v.setTextColor(cNow);' + NL +
    '                v.setTextSize(27);' + NL +
    '                v.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
    '                v.setAlpha(1f);' + NL +
    '                v.setScaleX(1f);' + NL +
    '                v.setScaleY(1f);' + NL +
    '            } else {' + NL +
    '                v.setTextColor(i < hi ? cPast : cFuture);' + NL +
    '                v.setTextSize(18);' + NL +
    '                v.setTypeface(Typeface.DEFAULT);' + NL +
    '                v.setAlpha(i < hi ? 0.5f : 0.75f);' + NL +
    '                v.setScaleX(1f);' + NL +
    '                v.setScaleY(1f);' + NL +
    '            }')


def patch_file(path, guard, old, new, label):
    m = io.open(path, encoding='utf-8').read()
    if guard in m:
        print(label + ' already applied')
        return
    if old not in m:
        raise SystemExit('MISSING anchor: ' + label)
    m = m.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(m)
    print('patched ' + label)


def main():
    patch_file(ENG, 'canvas.drawText(text, x, baseline, paint);', OLD_DRAW, NEW_DRAW, 'island draw')
    patch_file(ENG, 'bg.setStroke(0, 0x00000000);', OLD_BORDER, NEW_BORDER, 'island border')
    patch_file(LYR, '0xFF0C343D', OLD_BG, NEW_BG, 'lyrics bg')
    patch_file(LYR, 'v.setTextSize(27);', OLD_STYLE, NEW_STYLE, 'lyrics style')


if __name__ == '__main__':
    main()
