# -*- coding: utf-8 -*-
# v45: 悬浮歌词（IslandService）增强
#  1) 背景透明度可调（SP island_alpha，设置面板循环切换）
#  2) 歌词文字加粗 + 深色投影，更清晰明显
#  3) 歌词颜色可换（SP island_color，设置面板循环切换）
#  4) 长按可拖动位置（SP island_x / island_y 持久化）
#  5) 歌词字号可调（SP island_size，设置面板循环切换）
# 依赖 v42/v43/v44 已注入 SP 存取；CI 顺序 v42 -> v43 -> v44 -> v45。
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'island_color'


def patch_island(src):
    pairs = []

    # 1) imports: SharedPreferences / Typeface / MotionEvent
    pairs.append((
        'import android.content.Context;' + NL + 'import android.content.Intent;',
        'import android.content Context;'.replace(' Context', ' Context;') if False else
        'import android.content Context;' if False else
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

    # 2) 字段
    pairs.append((
        '    private boolean expanded;' + NL + '    private boolean attached;',
        '    private boolean expanded;' + NL + '    private boolean attached;' + NL
        + '    private WindowManager.LayoutParams curLp;' + NL
        + '    private GradientDrawable bg;' + NL
        + '    private int islandX = -1, islandY = -1;'
    ))

    # 3) lp(): 左上锚点 + 恢复保存位置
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

    # 4) 背景：局部 bg 提为字段；颜色/透明度由 applyPrefs() 按 island_alpha 设置
    pairs.append((
        '        GradientDrawable bg = new GradientDrawable();',
        '        bg = new GradientDrawable();'
    ))
    pairs.append((
        '        bg.setColor(0x80151726); // v41: 50% 透明',
        '        // 背景颜色/透明度由 applyPrefs() 按 island_alpha 设置'
    ))

    # 5) lrcTv 样式：加粗 + 投影；颜色/字号交给 applyPrefs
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

    # 6) setExpanded 字号：按设置基数，展开 +2
    pairs.append((
        '        lrcTv.setTextSize(e ? 18 : 16);',
        '        int base = getSharedPreferences("lx", MODE_PRIVATE).getInt("island_size", 16);' + NL +
        '        lrcTv.setTextSize(e ? base + 2 : base);'
    ))

    # 7) 新增 applyPrefs / refreshPrefs / attachDrag（插在 refreshUi 前）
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
        '        rowLc.addView(btn("\u6b4c\u8bcd\u989c\u8272", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] cols = {0xFFE9EDF9, 0xFFFFE9A8, 0xFF9FE8FF, 0xFFFFB3D1, 0xFFB6F2B0, 0xFFFFC98A};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_color", 0xFFE9EDF9);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < cols.length; i++) if (cols[i] == cur) idx = i;' + NL +
        '                int nc = cols[(idx + 1) % cols.length];' + NL +
        '                sp.edit().putInt("island_color", nc).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("\u6b4c\u8bcd\u989c\u8272\u5df2\u66f4\u6362");' + NL +
        '            }' + NL +
        '        }), lp1());' + NL +
        '        rowLc.addView(btn("\u6b4c\u8bcd\u5b57\u53f7", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] sizes = {14, 16, 19};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_size", 16);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < sizes.length; i++) if (sizes[i] == cur) idx = i;' + NL +
        '                int ns = sizes[(idx + 1) % sizes.length];' + NL +
        '                sp.edit().putInt("island_size", ns).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("\u6b4c\u8bcd\u5b57\u53f7 " + ns + "sp");' + NL +
        '            }' + NL +
        '        }), lp1());' + NL +
        '        rowLc.addView(btn("\u80cc\u666f\u900f\u660e", new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                int[] alphas = {15, 30, 50, 70};' + NL +
        '                SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '                int cur = sp.getInt("island_alpha", 30);' + NL +
        '                int idx = 0;' + NL +
        '                for (int i = 0; i < alphas.length; i++) if (alphas[i] == cur) idx = i;' + NL +
        '                int na = alphas[(idx + 1) % alphas.length];' + NL +
        '                sp.edit().putInt("island_alpha", na).apply();' + NL +
        '                IslandService.refreshPrefs();' + NL +
        '                toast("\u80cc\u666f\u900f\u660e " + na + "%");' + NL +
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
