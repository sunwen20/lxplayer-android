# -*- coding: utf-8 -*-
# v47 (v46b): dynamic lyric three-state coloring + island breathing animation
#  4) LyricsActivity / NowPlayingActivity: past / now / future lines use three
#     colors read from SP (lrc_past / lrc_now / lrc_future), with softer past
#     alpha. LRC here is line-level (no per-word timestamps), so per-word K-line
#     highlight is not possible; highlight is per line.
#  5) IslandService: lyric text gentle breathing alpha animation.
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
LY = ROOT / 'app/src/main/java/com/local/lxplayer/LyricsActivity.java'
NOW = ROOT / 'app/src/main/java/com/local/lxplayer/NowPlayingActivity.java'
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
NL = chr(10)

C_PAST = '0xFF7A86A8'
C_NOW = '0xFFFF6B85'
C_FUTURE = '0xFFC4CCE6'


def patch_lyrics(src):
    if 'lrc_now' in src:
        return src
    imp = 'import android.app.Activity;'
    if 'import android.content.SharedPreferences;' not in src:
        if imp not in src:
            raise SystemExit('MISSING lyrics import anchor')
        src = src.replace(imp, imp + NL + 'import android.content.SharedPreferences;', 1)

    old = (
        '    private void style() {' + NL +
        '        final int HOT = Color.rgb(255, 88, 108);' + NL +
        '        for (int i = 0; i < lines.size(); i++) {' + NL +
        '            TextView v = lines.get(i);' + NL +
        '            if (i == hi) {' + NL +
        '                v.setTextColor(HOT);' + NL +
        '                v.setTextSize(25);' + NL +
        '                v.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
        '                v.setAlpha(1f);' + NL +
        '            } else {' + NL +
        '                v.setTextColor(Color.rgb(196, 204, 230));' + NL +
        '                v.setTextSize(18);' + NL +
        '                v.setTypeface(Typeface.DEFAULT);' + NL +
        '                v.setAlpha(0.9f);' + NL +
        '            }' + NL +
        '        }' + NL +
        '    }'
    )
    new = (
        '    private void style() {' + NL +
        '        SharedPreferences sp = getSharedPreferences("lx", MODE_PRIVATE);' + NL +
        '        int cNow = sp.getInt("lrc_now", ' + C_NOW + ');' + NL +
        '        int cPast = sp.getInt("lrc_past", ' + C_PAST + ');' + NL +
        '        int cFuture = sp.getInt("lrc_future", ' + C_FUTURE + ');' + NL +
        '        for (int i = 0; i < lines.size(); i++) {' + NL +
        '            TextView v = lines.get(i);' + NL +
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
        '            }' + NL +
        '        }' + NL +
        '    }'
    )
    if old not in src:
        raise SystemExit('MISSING lyrics style block')
    return src.replace(old, new, 1)


def patch_now(src):
    if 'lrc_now' in src:
        return src
    imp = 'import android.app.Activity;'
    if 'import android.content.SharedPreferences;' not in src:
        if imp not in src:
            raise SystemExit('MISSING now import anchor')
        src = src.replace(imp, imp + NL + 'import android.content.SharedPreferences;', 1)

    old = (
        '    private void styleLines(int idx) {' + NL +
        '        for (int i = 0; i < lines.size(); i++) {' + NL +
        '            TextView v = lines.get(i);' + NL +
        '            if (i == idx) {' + NL +
        '                v.setTextColor(C_HI);' + NL +
        '                v.setTextSize(20);' + NL +
        '                v.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
        '                v.setAlpha(1f);' + NL +
        '            } else {' + NL +
        '                v.setTextColor(0xFFC7CEE6);' + NL +
        '                v.setTextSize(15);' + NL +
        '                v.setTypeface(Typeface.DEFAULT);' + NL +
        '                v.setAlpha(i < idx ? 0.55f : 0.92f);' + NL +
        '            }' + NL +
        '        }' + NL +
        '    }'
    )
    new = (
        '    private void styleLines(int idx) {' + NL +
        '        SharedPreferences sp = getSharedPreferences("lx", MODE_PRIVATE);' + NL +
        '        int cNow = sp.getInt("lrc_now", ' + C_NOW + ');' + NL +
        '        int cPast = sp.getInt("lrc_past", ' + C_PAST + ');' + NL +
        '        int cFuture = sp.getInt("lrc_future", ' + C_FUTURE + ');' + NL +
        '        for (int i = 0; i < lines.size(); i++) {' + NL +
        '            TextView v = lines.get(i);' + NL +
        '            if (i == idx) {' + NL +
        '                v.setTextColor(cNow);' + NL +
        '                v.setTextSize(20);' + NL +
        '                v.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
        '                v.setAlpha(1f);' + NL +
        '            } else {' + NL +
        '                v.setTextColor(i < idx ? cPast : cFuture);' + NL +
        '                v.setTextSize(15);' + NL +
        '                v.setTypeface(Typeface.DEFAULT);' + NL +
        '                v.setAlpha(i < idx ? 0.55f : 0.92f);' + NL +
        '            }' + NL +
        '        }' + NL +
        '    }'
    )
    if old not in src:
        raise SystemExit('MISSING now styleLines block')
    return src.replace(old, new, 1)


def patch_island(src):
    if 'breath' in src:
        return src
    anchor = '    private final Runnable tick = new Runnable() {'
    if anchor not in src:
        raise SystemExit('MISSING island tick anchor')
    breath = (
        '    private final Runnable breath = new Runnable() {' + NL +
        '        private int step = 0;' + NL +
        '        public void run() {' + NL +
        '            if (lrcTv != null) {' + NL +
        '                step++;' + NL +
        '                lrcTv.setAlpha(0.9f + 0.1f * (float) Math.sin(step * 0.45));' + NL +
        '            }' + NL +
        '            H.postDelayed(this, 150);' + NL +
        '        }' + NL +
        '    };' + NL + NL
    )
    src = src.replace(anchor, breath + anchor, 1)

    if 'H.post(tick);' in src:
        src = src.replace('H.post(tick);', 'H.post(tick);' + NL + '        H.post(breath);', 1)
    if 'H.removeCallbacks(tick);' in src:
        src = src.replace('H.removeCallbacks(tick);', 'H.removeCallbacks(tick);' + NL + '        H.removeCallbacks(breath);', 1)
    return src


def main():
    ly = io.open(LY, encoding='utf-8').read()
    ly = patch_lyrics(ly)
    io.open(LY, 'w', encoding='utf-8', newline=NL).write(ly)

    now = io.open(NOW, encoding='utf-8').read()
    now = patch_now(now)
    io.open(NOW, 'w', encoding='utf-8', newline=NL).write(now)

    isl = io.open(ISL, encoding='utf-8').read()
    isl = patch_island(isl)
    io.open(ISL, 'w', encoding='utf-8', newline=NL).write(isl)

    print('v47 patched lyrics', len(ly), 'now', len(now), 'island', len(isl))


if __name__ == '__main__':
    main()
