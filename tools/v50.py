# -*- coding: utf-8 -*-
# v50: lyric tri-color editor (now / past / future) in settings.
#  Writes SP keys lrc_now / lrc_past / lrc_future; lyric pages read them on open.
#  Script is pure ASCII; Chinese labels use \uXXXX escapes (Python decodes to UTF-8).
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'pickLrcColors'

LBL_FLOAT = '"\u60ac\u6d6e\u6b4c\u8bcd"'   # floating lyric
LBL_TRICOLOR = '"\u6b4c\u8bcd\u4e09\u8272"'  # lyric tri-color


def find_line(lines, token):
    for i, l in enumerate(lines):
        if token in l:
            return i
    return -1


def main():
    src = io.open(MAIN, encoding='utf-8').read()
    if MARK in src:
        print('already patched')
        return
    lines = src.split(NL)

    # 1) split the single "lyric color" row into floating + tri-color buttons
    i = find_line(lines, 'LinearLayout rowLc = row();')
    if i < 0:
        raise SystemExit('MISSING rowLc')
    if 'pickIslandColor' not in lines[i + 2]:
        raise SystemExit('MISSING pickIslandColor rowLc body')
    if 'root.addView(rowLc);' not in lines[i + 4]:
        raise SystemExit('MISSING rowLc addView')
    new_row = [
        '        rowLc.addView(btn(' + LBL_FLOAT + ', new View.OnClickListener() {',
        '            public void onClick(View v) { pickIslandColor(); }',
        '        }), lp1());',
        '        rowLc.addView(btn(' + LBL_TRICOLOR + ', new View.OnClickListener() {',
        '            public void onClick(View v) { pickLrcColors(); }',
        '        }), lp1());',
    ]
    lines[i + 1:i + 4] = new_row

    # 2) new method inserted before the colorDlg field declaration
    j = find_line(lines, 'private AlertDialog colorDlg;')
    if j < 0:
        raise SystemExit('MISSING colorDlg anchor')
    method = [
        '    private void pickLrcColors() {',
        '        final SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);',
        '        final String[] keys = {"lrc_now", "lrc_past", "lrc_future"};',
        '        final String[] labs = {"\u6b63\u5728\u5531", "\u5df2\u5531", "\u672a\u5531"};',
        '        final int[] defs = {0xFFFF6B85, 0xFF7A86A8, 0xFFC4CCE6};',
        '        final int[] cur = new int[3];',
        '        for (int k = 0; k < 3; k++) cur[k] = sp.getInt(keys[k], defs[k]);',
        '        final int[] sel = {0};',
        '        final int[] cols = {0xFFFFFFFF, 0xFFE9EDF9, 0xFFFFE9A8, 0xFF9FE8FF, 0xFFFFB3D1, 0xFFB6F2B0,',
        '                0xFFFFC98A, 0xFFFF8A8A, 0xFFC9A8FF, 0xFF8AF0E0, 0xFF8AB0FF, 0xFFB0B6C8};',
        '        ScrollView sv = new ScrollView(this);',
        '        LinearLayout box = new LinearLayout(this);',
        '        box.setOrientation(LinearLayout.VERTICAL);',
        '        box.setPadding(dp(16), dp(12), dp(16), dp(12));',
        '        LinearLayout tgt = new LinearLayout(this);',
        '        tgt.setOrientation(LinearLayout.HORIZONTAL);',
        '        final Button[] tbtns = new Button[3];',
        '        for (int k = 0; k < 3; k++) {',
        '            final int kk = k;',
        '            tbtns[k] = btn(labs[k], new View.OnClickListener() {',
        '                public void onClick(View v) { sel[0] = kk; sync[0].run(); }',
        '            });',
        '            tbtns[k].setLayoutParams(new LinearLayout.LayoutParams(0, dp(44), 1f));',
        '            tgt.addView(tbtns[k]);',
        '        }',
        '        box.addView(tgt);',
        '        GridLayout g = new GridLayout(this);',
        '        g.setColumnCount(4);',
        '        g.setRowCount(3);',
        '        final View[] dots = new View[cols.length];',
        '        for (int i = 0; i < cols.length; i++) {',
        '            final int c = cols[i];',
        '            View dot = new View(this);',
        '            dots[i] = dot;',
        '            GradientDrawable dg = new GradientDrawable();',
        '            dg.setShape(GradientDrawable.OVAL);',
        '            dg.setColor(c);',
        '            dot.setBackground(dg);',
        '            GridLayout.LayoutParams gp = new GridLayout.LayoutParams();',
        '            gp.width = dp(44); gp.height = dp(44);',
        '            gp.setMargins(dp(8), dp(8), dp(8), dp(8));',
        '            dot.setLayoutParams(gp);',
        '            dot.setOnClickListener(new View.OnClickListener() {',
        '                public void onClick(View v) {',
        '                    cur[sel[0]] = c;',
        '                    sync[0].run();',
        '                }',
        '            });',
        '            g.addView(dot);',
        '        }',
        '        box.addView(g);',
        '        final TextView pv = new TextView(this);',
        '        GradientDrawable pd = new GradientDrawable();',
        '        pd.setCornerRadius(dp(10));',
        '        pv.setBackground(pd);',
        '        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(56), dp(56));',
        '        pl.gravity = Gravity.CENTER;',
        '        pv.setLayoutParams(pl);',
        '        box.addView(pv);',
        '        final SeekBar sr = new SeekBar(this);',
        '        final SeekBar sg = new SeekBar(this);',
        '        final SeekBar sb2 = new SeekBar(this);',
        '        sr.setMax(255); sg.setMax(255); sb2.setMax(255);',
        '        box.addView(sr); box.addView(sg); box.addView(sb2);',
        '        final Runnable[] sync = new Runnable[1];',
        '        sync[0] = new Runnable() {',
        '            public void run() {',
        '                int c = cur[sel[0]];',
        '                pv.setBackgroundColor(c);',
        '                sr.setProgress(Color.red(c));',
        '                sg.setProgress(Color.green(c));',
        '                sb2.setProgress(Color.blue(c));',
        '                for (int k = 0; k < 3; k++) tbtns[k].setAlpha(k == sel[0] ? 1f : 0.45f);',
        '                for (int i = 0; i < cols.length; i++) {',
        '                    GradientDrawable dg = (GradientDrawable) dots[i].getBackground();',
        '                    dg.setStroke(dp(2), cols[i] == c ? Color.WHITE : 0x33FFFFFF);',
        '                }',
        '            }',
        '        };',
        '        View.OnSeekBarChangeListener rgb = new View.OnSeekBarChangeListener() {',
        '            public void onProgressChanged(SeekBar s, int p, boolean f) {',
        '                cur[sel[0]] = Color.rgb(sr.getProgress(), sg.getProgress(), sb2.getProgress());',
        '                pv.setBackgroundColor(cur[sel[0]]);',
        '            }',
        '            public void onStartTrackingTouch(SeekBar s) {}',
        '            public void onStopTrackingTouch(SeekBar s) {}',
        '        };',
        '        sr.setOnSeekBarChangeListener(rgb);',
        '        sg.setOnSeekBarChangeListener(rgb);',
        '        sb2.setOnSeekBarChangeListener(rgb);',
        '        sv.addView(box);',
        '        sync[0].run();',
        '        AlertDialog.Builder bld = new AlertDialog.Builder(this);',
        '        bld.setTitle("\u6b4c\u8bcd\u4e09\u8272");',
        '        bld.setView(sv);',
        '        bld.setPositiveButton("\u786e\u5b9a", new DialogInterface.OnClickListener() {',
        '            public void onClick(DialogInterface d, int w) {',
        '                for (int k = 0; k < 3; k++) sp.edit().putInt(keys[k], cur[k]).apply();',
        '                toast("\u6b4c\u8bcd\u4e09\u8272\u5df2\u4fdd\u5b58");',
        '            }',
        '        });',
        '        bld.setNegativeButton("\u53d6\u6d88", null);',
        '        bld.show();',
        '    }',
        '',
    ]
    lines[j:j] = method

    io.open(MAIN, 'w', encoding='utf-8', newline='\n').write(NL.join(lines))
    print('patched v50 lyric tri-color')


if __name__ == '__main__':
    main()
