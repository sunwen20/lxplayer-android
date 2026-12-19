# -*- coding: utf-8 -*-
# v52: livelier floating lyric island - deeper breathing, gentle bob, subtle
#  scale pulse, and a fade-in rise on attach. Touch-drag uses window layout
#  (x/y), unaffected by view translation/scale.
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
NL = chr(10)
MARK = 'setTranslationY(dp(6)'


def find_line(lines, token):
    for i, l in enumerate(lines):
        if token in l:
            return i
    return -1


def main():
    src = io.open(ISL, encoding='utf-8').read()
    if MARK in src:
        print('already patched')
        return
    lines = src.split(NL)

    # 1) replace breath runnable
    b = find_line(lines, 'private final Runnable breath = new Runnable() {')
    if b < 0:
        raise SystemExit('MISSING breath')
    depth = 0
    be = -1
    for i in range(b, len(lines)):
        for ch in lines[i]:
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
        if depth == 0 and i > b:
            be = i
            break
    if be < 0:
        raise SystemExit('MISSING breath end')

    breath = [
        '    private final Runnable breath = new Runnable() {',
        '        private int step = 0;',
        '        public void run() {',
        '            if (lrcTv != null && root != null) {',
        '                step++;',
        '                float wave = (float) Math.sin(step * 0.12);',
        '                lrcTv.setAlpha(0.78f + 0.22f * (wave * 0.5f + 0.5f));',
        '                root.setTranslationY(dp(6) * wave);',
        '                root.setScaleX(1f + 0.02f * wave);',
        '                root.setScaleY(1f + 0.02f * wave);',
        '            }',
        '            H.postDelayed(this, 150);',
        '        }',
        '    };',
        '',
    ]
    lines[b:be + 1] = breath

    # 2) fade-in rise after attach
    a = find_line(lines, 'wm.addView(root, lp());')
    if a < 0:
        raise SystemExit('MISSING attach addView')
    lines.insert(a + 1, '            root.setAlpha(0f);')
    lines.insert(a + 2, '            root.animate().alpha(1f).setDuration(350).start();')

    io.open(ISL, 'w', encoding='utf-8', newline='\n').write(NL.join(lines))
    print('patched v52 island liveliness')


if __name__ == '__main__':
    main()
