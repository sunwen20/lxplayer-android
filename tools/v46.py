# -*- coding: utf-8 -*-
# v46a: settings panel refresh
#  1) remove the "ui scale" row from settings (keep uiScale()/dp()/ts() methods)
#  2) island lyric size / background alpha -> free SeekBars (size 12-24sp, alpha 0-100%)
#  3) island lyric color -> palette dialog (preset swatches + RGB custom)
#  8) buttons: elevation, pressed-scale animation, tighter padding
# Depends on v45 SP keys: island_color / island_size / island_alpha.
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'islandSeekRow'

# Java labels built with \uXXXX escapes so this script stays pure ASCII.
LBL_COLOR = '"\u6b4c\u8bcd\u989c\u8272"'   # lyric color
LBL_SIZE = '"\u5b57\u53f7"'               # size
LBL_ALPHA = '"\u900f\u660e"'              # alpha
LBL_DONE = '"\u6b4c\u8bcd\u989c\u8272\u5df2\u66f4\u6362"'  # lyric color changed
LBL_OK = '"\u786e\u5b9a"'                 # ok
LBL_CANCEL = '"\u53d6\u6d88"'             # cancel
LBL_RGB = '"\u81ea\u5b9a\u4e49"'          # custom

def find_line(lines, token):
    for i, l in enumerate(lines):
        if token in l:
            return i
    return -1

def drop_block(lines, start_tok, end_tok):
    s = find_line(lines, start_tok)
    if s < 0:
        raise SystemExit('MISSING start: ' + start_tok)
    e = find_line(lines[s:], end_tok)
    if e < 0:
        raise SystemExit('MISSING end: ' + end_tok)
    e = s + e
    del lines[s:e + 1]
    return lines

def replace_block(lines, start_tok, end_tok, new_lines):
    s = find_line(lines, start_tok)
    if s < 0:
        raise SystemExit('MISSING start: ' + start_tok)
    e = find_line(lines[s:], end_tok)
    if e < 0:
        raise SystemExit('MISSING end: ' + end_tok)
    e = s + e
    lines[s:e + 1] = new_lines
    return lines


def patch_main(src):
    lines = src.split(NL)

    # 0) import GridLayout after EditText
    if 'import android.widget.GridLayout;' not in src:
        imp = 'import android.widget.EditText;'
        i = find_line(lines, imp)
        if i < 0:
            raise SystemExit('MISSING import anchor')
        lines.insert(i + 1, 'import android.widget.GridLayout;')

    # 1) drop the ui-scale row (rowZ)
    lines = drop_block(lines, 'LinearLayout rowZ = row();', 'root.addView(rowZ);')

    # 2) replace rowLc block: color button + two SeekBar rows
    new_lc = [
        '        LinearLayout rowLc = row();',
        '        rowLc.addView(btn(' + LBL_COLOR + ', new View.OnClickListener() {',
        '            public void onClick(View v) { pickIslandColor(); }',
        '        }), lp1());',
        '        root.addView(rowLc);',
        '        root.addView(islandSeekRow(' + LBL_SIZE + ', 12, 24, p.getInt("island_size", 16), "island_size", "sp"));',
        '        root.addView(islandSeekRow(' + LBL_ALPHA + ', 0, 100, p.getInt("island_alpha", 30), "island_alpha", "%"));',
    ]
    lines = replace_block(lines, 'LinearLayout rowLc = row();', 'root.addView(rowLc);', new_lc)

    # 3) btn(): elevation + pressed-scale animation
    old_btn = (
        '        b.setBackground(roundBg(0xC21A2038, 0x2EFFFFFF, dp(14)));' + NL +
        '        b.setOnClickListener(l);' + NL +
        '        return b;'
    )
    new_btn = (
        '        b.setElevation(dp(5));' + NL +
        '        b.setBackground(roundBg(0xC21A2038, 0x2EFFFFFF, dp(14)));' + NL +
        '        final View.OnClickListener orig = l;' + NL +
        '        b.setOnClickListener(new View.OnClickListener() {' + NL +
        '            public void onClick(View v) {' + NL +
        '                v.animate().scaleX(0.96f).scaleY(0.96f).setDuration(60).withEndAction(new Runnable() {' + NL +
        '                    public void run() { v.animate().scaleX(1f).scaleY(1f).setDuration(90).start(); }' + NL +
        '                }).start();' + NL +
        '                if (orig != null) orig.onClick(v);' + NL +
        '            }' + NL +
        '        });' + NL +
        '        return b;'
    )
    if old_btn not in src:
        raise SystemExit('MISSING btn listener block')
    src = NL.join(lines)
    src = src.replace(old_btn, new_btn, 1)
    lines = src.split(NL)

    # 4) insert helper methods before toast()
    anchor = '    private void toast(String s) {'
    if anchor not in NL.join(lines):
        raise SystemExit('MISSING toast anchor')
    helpers = build_helpers()
    ti = find_line(lines, anchor)
    lines[ti:ti] = helpers

    return NL.join(lines)


def build_helpers():
    H = []
    A = H.append
    A('    private View islandSeekRow(String label, int min, int max, int cur, final String spKey, final String unit) {')
    A('        LinearLayout row = row();')
    A('        TextView lb = new TextView(this);')
    A('        lb.setText(label);')
    A('        lb.setTextColor(Color.rgb(226, 232, 250));')
    A('        lb.setTextSize(ts(13));')
    A('        lb.setPadding(0, 0, dp(10), 0);')
    A('        row.addView(lb);')
    A('        final SeekBar sb = new SeekBar(this);')
    A('        sb.setMax(max - min);')
    A('        sb.setProgress(Math.max(0, Math.min(cur - min, max - min)));')
    A('        final TextView val = new TextView(this);')
    A('        val.setText(cur + unit);')
    A('        val.setTextColor(Color.rgb(190, 200, 225));')
    A('        val.setTextSize(ts(13));')
    A('        val.setMinWidth(dp(46));')
    A('        val.setGravity(Gravity.CENTER);')
    A('        sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {')
    A('            public void onProgressChanged(SeekBar s, int p, boolean fromUser) {')
    A('                val.setText((min + p) + unit);')
    A('            }')
    A('            public void onStartTrackingTouch(SeekBar s) {}')
    A('            public void onStopTrackingTouch(SeekBar s) {')
    A('                int v = min + s.getProgress();')
    A('                getSharedPreferences(PREFS, MODE_PRIVATE).edit().putInt(spKey, v).apply();')
    A('                IslandService.refreshPrefs();')
    A('            }')
    A('        });')
    A('        row.addView(sb, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));')
    A('        row.addView(val);')
    A('        return row;')
    A('    }')
    A('')
    A('    private void pickIslandColor() {')
    A('        final SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);')
    A('        int cur = sp.getInt("island_color", 0xFFE9EDF9);')
    A('        final int[] cols = {0xFFFFFFFF, 0xFFE9EDF9, 0xFFFFE9A8, 0xFF9FE8FF, 0xFFFFB3D1, 0xFFB6F2B0,')
    A('                0xFFFFC98A, 0xFFFF8A8A, 0xFFC9A8FF, 0xFF8AF0E0, 0xFF8AB0FF, 0xFFB0B6C8};')
    A('        ScrollView sv = new ScrollView(this);')
    A('        LinearLayout box = new LinearLayout(this);')
    A('        box.setOrientation(LinearLayout.VERTICAL);')
    A('        box.setPadding(dp(16), dp(12), dp(16), dp(12));')
    A('        GridLayout g = new GridLayout(this);')
    A('        g.setColumnCount(4);')
    A('        g.setRowCount(3);')
    A('        for (int i = 0; i < cols.length; i++) {')
    A('            final int c = cols[i];')
    A('            View dot = new View(this);')
    A('            GradientDrawable dg = new GradientDrawable();')
    A('            dg.setShape(GradientDrawable.OVAL);')
    A('            dg.setColor(c);')
    A('            dg.setStroke(dp(2), c == cur ? Color.WHITE : 0x33FFFFFF);')
    A('            dot.setBackground(dg);')
    A('            GridLayout.LayoutParams gp = new GridLayout.LayoutParams();')
    A('            gp.width = dp(44); gp.height = dp(44);')
    A('            gp.setMargins(dp(8), dp(8), dp(8), dp(8));')
    A('            dot.setLayoutParams(gp);')
    A('            dot.setOnClickListener(new View.OnClickListener() {')
    A('                public void onClick(View v) {')
    A('                    sp.edit().putInt("island_color", c).apply();')
    A('                    IslandService.refreshPrefs();')
    A('                    toast(' + LBL_DONE + ');')
    A('                    if (colorDlg != null) colorDlg.dismiss();')
    A('                }')
    A('            });')
    A('            g.addView(dot);')
    A('        }')
    A('        box.addView(g);')
    A('        TextView cv = new TextView(this);')
    A('        cv.setText(' + LBL_RGB + ');')
    A('        cv.setTextColor(Color.rgb(200, 210, 235));')
    A('        cv.setTextSize(ts(13));')
    A('        cv.setPadding(0, dp(12), 0, dp(6));')
    A('        box.addView(cv);')
    A('        final TextView pv = new TextView(this);')
    A('        GradientDrawable pd = new GradientDrawable();')
    A('        pd.setCornerRadius(dp(10));')
    A('        pd.setColor(cur);')
    A('        pv.setBackground(pd);')
    A('        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(56), dp(56));')
    A('        pl.gravity = Gravity.CENTER;')
    A('        pv.setLayoutParams(pl);')
    A('        box.addView(pv);')
    A('        final SeekBar sr = new SeekBar(this);')
    A('        final SeekBar sg = new SeekBar(this);')
    A('        final SeekBar sb2 = new SeekBar(this);')
    A('        sr.setMax(255); sg.setMax(255); sb2.setMax(255);')
    A('        sr.setProgress(Color.red(cur)); sg.setProgress(Color.green(cur)); sb2.setProgress(Color.blue(cur));')
    A('        final SeekBar[] bars = new SeekBar[]{sr, sg, sb2};')
    A('        android.view.View.OnClickListener upd = new android.view.View.OnClickListener() {')
    A('            public void onClick(View v) {')
    A('                int c2 = Color.rgb(sr.getProgress(), sg.getProgress(), sb2.getProgress());')
    A('                pv.setBackgroundColor(c2);')
    A('            }')
    A('        };')
    A('        for (SeekBar bar : bars) {')
    A('            bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {')
    A('                public void onProgressChanged(SeekBar s, int p, boolean f) { upd.onClick(s); }')
    A('                public void onStartTrackingTouch(SeekBar s) {}')
    A('                public void onStopTrackingTouch(SeekBar s) {}')
    A('            });')
    A('            box.addView(bar);')
    A('        }')
    A('        sv.addView(box);')
    A('        AlertDialog.Builder bld = new AlertDialog.Builder(this);')
    A('        bld.setTitle(' + LBL_COLOR + ');')
    A('        bld.setView(sv);')
    A('        bld.setPositiveButton(' + LBL_OK + ', new DialogInterface.OnClickListener() {')
    A('            public void onClick(DialogInterface d, int w) {')
    A('                int c2 = Color.rgb(sr.getProgress(), sg.getProgress(), sb2.getProgress());')
    A('                sp.edit().putInt("island_color", c2).apply();')
    A('                IslandService.refreshPrefs();')
    A('            }')
    A('        });')
    A('        bld.setNegativeButton(' + LBL_CANCEL + ', null);')
    A('        colorDlg = bld.create();')
    A('        colorDlg.show();')
    A('    }')
    A('')
    A('    private AlertDialog colorDlg;')
    return H


def main():
    main = io.open(MAIN, encoding='utf-8').read()
    if MARK in main:
        print('already patched')
        return
    main = patch_main(main)
    io.open(MAIN, 'w', encoding='utf-8', newline=NL).write(main)
    print('patched main', len(main))


if __name__ == '__main__':
    main()
