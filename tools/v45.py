# -*- coding: utf-8 -*-
# v45: island lyric overlay enhancements
#  1) background alpha adjustable (SP island_alpha, default 30%)
#  2) lyric bold + dark shadow, clearer and more visible
#  3) lyric color switchable (SP island_color, cycled in settings)
#  4) long-press drag, position persisted (SP island_x / island_y)
#  5) lyric font size adjustable (SP island_size, cycled in settings)
# Depends on v42/v43/v44 SP access. CI order: v42 -> v43 -> v44 -> v45.
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'island_color'

# Chinese labels built from codepoints to keep this script pure ASCII.
C_LYRIC = chr(0x6b4c) + chr(0x8bcd)
C_COLOR = chr(0x989c) + chr(0x8272)
C_SIZE = chr(0x5b57) + chr(0x53f7)
C_BG = chr(0x80cc) + chr(0x666f)
C_ALPHA = chr(0x900f) + chr(0x660e)
C_DONE = chr(0x5df2) + chr(0x66f4) + chr(0x6362)
LBL_COLOR = C_LYRIC + C_COLOR
LBL_COLOR_T = LBL_COLOR + C_DONE
LBL_SIZE = C_LYRIC + C_SIZE
LBL_ALPHA = C_BG + C_ALPHA


def patch_island(src):
    pairs = []

    # 1) imports: SharedPreferences / Typeface / MotionEvent
    pairs.append((
        'import android.content Context;'.replace(' Context', ' Context;') if False else
        'import android.content.Context;' + NL + 'import android.content.Intent;',
        'import android.content.Context;' + NL + 'import android.content.Intent;'
        + NL + 'import android.content.SharedPreferences;'
    ))

    pairs.append((
        'import android.graphics.PixelFormat;',
        'import android.graphics.PixelFormat;' + NL + 'import android.graphics.Typeface;'
    ))

    pairs.append((
        'import android.view.View;',
        'import android.view.MotionEvent;' + NL + 'import android.view.View;'
    ))

    # 2) fields
    pairs.append((
        '    private boolean expanded;' + NL + '    private boolean attached;',
        '    private boolean expanded;' + NL + '    private boolean attached;' + NL
        + '    private WindowManager.LayoutParams curLp;' + NL
        + '    private GradientDrawable bg;' + NL
        + '    private int islandX = -1, islandY = -1;'
    ))

    # 3) lp(): top-left anchor + restore saved position
    old = (
        '        p.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;' + NL +
        '        p.y = statusBar() + dp(6);' + NL +
        '        return p;'
    )
    new = (
        '        p.gravity = Gravity.TOP | Gravity.LEFT;' + NL +
        '        SharedPreferences sp = getSharedPreferences("lx", MODE_PRIVATE);' + NL +
        '        islandX = sp.getInt("island_x", -1);' + NL +
        '        islandY = sp.getInt("island_y", -1);' + NL +
        '        p.x = islandX >= 0 ? islandX : (screenW() / 2);' + NL +
        '        p.y = islandY >= 0 ? islandY : statusBar() + dp(6);' + NL +
        '        curLp = p;' + NL +
        '        return p;'
    )
    pairs.append((old, new))

    # 4) bg: local var promoted to field; color/alpha set by applyPrefs()
    pairs.append((
        '        GradientDrawable bg = new GradientDrawable();',
        '        bg = new GradientDrawable();'
    ))
    pairs.append((
        '        bg.setColor(0x80151726); // v41: 50% ' + C_ALPHA,
        '        // background color/alpha applied by applyPrefs() from island_alpha'
    ))

    # 5) lrcTv style: bold + shadow; color/size handled by applyPrefs
    old = (
        '        lrcTv = new TextView(this);' + NL +
        '        lrcTv.setTextColor(0xFFE9EDF9);' + NL +
        '        lrcTv.setTextSize(16);' + NL +
        '        lrcTv.setSingleLine(true);' + NL +
        '        lrcTv.setEllipsize(android.text.TextUtils.TruncateAt.END);' + NL +
        '        lrcTv.setMaxWidth((int) (screenW() * 0.88f));' + NL +
        '        lrcTv.setGravity(Gravity.CENTER);' + NL +
        '        lrcTv.setOnClickListener(new View.OnClickListener() {' + NL +
        '            public void onClick(View v) { setExpanded(!expanded); }' + NL +
        '        });' + NL +
        '        root.addView(lrcTv);'
    )
    new = (
        '        lrcTv = new TextView(this);' + NL +
        '        lrcTv.setTypeface(Typeface.DEFAULT_BOLD);' + NL +
        '        lrcTv.setShadowLayer(dp(3), 0, 1, 0xCC000000);' + NL +
        '        lrcTv.setSingleLine(true);' + NL +
        '        lrcTv.setEllipsize(android.text.TextUtils.TruncateAt.END);' + NL +
        '        lrcTv.setMaxWidth((int) (screenW() * 0.88f));' + NL +
        '        lrcTv.setGravity(Gravity.CENTER);' + NL +
        '        root.addView(lrcTv);' + NL +
        '        attachDrag();' + NL +
        '        applyPrefs();'
    )
    pairs.append((old, new))

    # 6) setExpanded size: base from settings, expanded +2
    pairs.append((
        '        lrcTv.setTextSize(e ? 18 : 16);',
        '        int base = getSharedPreferences("lx", MODE_PRIVATE).getInt("island_size", 16);' + NL +
        '        lrcTv.setTextSize(e ? base + 2 : base);'
    ))

    # 7) insert applyPrefs / refreshPrefs / attachDrag before refreshUi
    old = '    private void refreshUi() {'
    new = (
        '    private void applyPrefs() {' + NL +
        '        if (lrcTv == null) return;' + NL +
        '        SharedPreferences sp = getSharedPreferences("lx", MODE_PRIVATE);' + NL +
        '        lrcTv.setTextColor(sp.getInt("island_color", 0xFFE9EDF9));' + NL +
        '        int base = sp.getInt("island_size", 16);' + NL +
        '        lrcTv.setTextSize(expanded ? base + 2 : base);' + NL +
        '        int pct = sp.getInt("island_alpha", 30);' + NL +
        '        int alpha = Math.round(pct * 2.55f);' + NL +
        '        if (bg != null) bg.setColor((alpha << 24) | 0x151726);' + NL +
        '    }' + NL + NL +
        '    public static void refreshPrefs() {' + NL +
        '        if (me != null) me.applyPrefs();' + NL +
        '    }' + NL + NL +
        '    private void attachDrag() {' + NL +
        '        root.setOnTouchListener(new View.OnTouchListener() {' + NL +
        '            private int downX, downY, initX, initY;' + NL +
        '            private boolean ready, moved;' + NL +
        '            private final Runnable longPress = new Runnable() {' + NL +
        '                public void run() { ready = true; }' + NL +
        '            };' + NL +
        '            public boolean onTouch(View v, MotionEvent e) {' + NL +
        '                switch (e.getAction()) {' + NL +
        '                    case MotionEvent.ACTION_DOWN:' + NL +
        '                        downX = (int) e.getRawX();' + NL +
        '                        downY = (int) e.getRawY();' + NL +
        '                        initX = curLp != null ? curLp.x : 0;' + NL +
        '                        initY = curLp != null ? curLp.y : 0;' + NL +
        '                        ready = false; moved = false;' + NL +
        '                        H.postDelayed(longPress, 450);' + NL +
        '                        return true;' + NL +
        '                    case MotionEvent.ACTION_MOVE:' + NL +
        '                        if (!ready) return false;' + NL +
        '                        int dx = (int) e.getRawX() - downX;' + NL +
        '                        int dy = (int) e.getRawY() - downY;' + NL +
        '                        if (!moved && Math.abs(dx) + Math.abs(dy) < dp(6)) return false;' + NL +
        '                        moved = true;' + NL +
        '                        int nx = Math.max(0, Math.min(initX + dx, screenW() - v.getWidth()));' + NL +
        '                        int ny = Math.max(statusBar(), Math.min(initY + dy,' + NL +
        '                                getResources().getDisplayMetrics().heightPixels - v.getHeight()));' + NL +
        '                        curLp.x = nx; curLp.y = ny;' + NL +
        '                        try { wm.updateViewLayout(root, curLp); } catch (Throwable ignored) {}' + NL +
        '                        return true;' + NL +
        '                    case MotionEvent.ACTION_UP:' + NL +
        '                        H.removeCallbacks(longPress);' + NL +
        '                        if (moved) {' + NL +
        '                            getSharedPreferences("lx", MODE_PRIVATE).edit()' + NL +
        '                                    .putInt("island_x", curLp.x).putInt("island_y", curLp.y).apply();' + NL +
        '                            return true;' + NL +
        '                        }' + NL +
        '                        setExpanded(!expanded);' + NL +
        '                        return true;' + NL +
        '                    case MotionEvent.ACTION_CANCEL:' + NL +
        '                        H.removeCallbacks(longPress);' + NL +
        '                        return true;' + NL +
        '                }' + NL +
        '                return false;' + NL +
        '            }' + NL +
        '        });' + NL +
        '    }' + NL + NL +
        '    private void refreshUi() {'
    )
    pairs.append((old, new))

    for old, new in pairs:
        if old not in src:
            sys.exit('ISLAND ANCHOR MISSING: ' + old.splitlines()[0][:80])
        src = src.replace(old, new, 1)
    return src


def patch_main(src):
    anchor = '        root.addView(rowZ);'
    if anchor not in src:
        sys.exit('MAIN ANCHOR MISSING: root.addView(rowZ)')
    block = (
        anchor + NL +
        '        LinearLayout rowLc = row();' + NL +
        '        rowLc.addView(btn("' + LBL_COLOR + '", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] cols = {0xFFE9EDF9, 0xFFFFE9A8, 0xFF9FE8FF, 0xFFFFB3D1, 0xFFB6F2B0, 0xFFFFC98A};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_color", 0xFFE9EDF9);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < cols.length; i++) if (cols[i] == cur) idx = i;' + NL +
        '                int nc = cols[(idx + 1) % cols.length];' + NL +
        '                sp.edit().putInt("island_color", nc).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("' + LBL_COLOR_T + '");' + NL +
        '            }' + NL +
        '        }), lp1());' + NL +
        '        rowLc.addView(btn("' + LBL_SIZE + '", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] sizes = {14, 16, 19};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_size", 16);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < sizes.length; i++) if (sizes[i] == cur) idx = i;' + NL +
        '                int ns = sizes[(idx + 1) % sizes.length];' + NL +
        '                sp.edit().putInt("island_size", ns).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("' + LBL_SIZE + ' " + ns + "sp");' + NL +
        '            }' + NL +
        '        }), lp1());' + NL +
        '        rowLc.addView(btn("' + LBL_ALPHA + '", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] alphas = {15, 30, 50, 70};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_alpha", 30);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < alphas.length; i++) if (alphas[i] == cur) idx = i;' + NL +
        '                int na = alphas[(idx + 1) % alphas.length];' + NL +
        '                sp.edit().putInt("island_alpha", na).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("' + LBL_ALPHA + ' " + na + "%");' + NL +
        '            }' + NL +
        '        }), lp1());' + NL +
        '        root.addView(rowLc);'
    )
    src = src.replace(anchor, block, 1)
    return src


def main():
    isl = io.open(ISL, encoding='utf-8').read()
    if MARK in isl:
        print('already patched')
        return
    isl = patch_island(isl)
    main = io.open(MAIN, encoding='utf-8').read()
    main = patch_main(main)

    io.open(ISL, 'w', encoding='utf-8', newline=NL).write(isl)
    io.open(MAIN, 'w', encoding='utf-8', newline=NL).write(main)
    print('patched island', len(isl), 'main', len(main))


if __name__ == '__main__':
    main()
