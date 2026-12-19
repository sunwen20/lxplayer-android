# -*- coding: utf-8 -*-
# v49: source platform picker next to quality selector.
#  prefSource: ""=all, wy=WY, kw=KW, tx=TX, kg=KG. Online lists are filtered
#  by the chosen platform; choice persisted in SP "pref_source".
# Pure ASCII: Chinese labels built from \uXXXX escapes.
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'prefSource'

LBL_PLATFORM = '"\u5e73\u53f0\uff1a"'      # platform:
LBL_ALL = '"\u5168\u90e8"'                # all
LBL_PICK = '"\u9009\u62e9\u5e73\u53f0"'  # pick platform
LBL_HINT = '"\uff0c\u91cd\u65b0\u641c\u7d22\u540e\u751f\u6548"'  # reload to apply

# option keys / labels (WY, KW, TX, KG uppercase initials)
OPTS = '{"", "wy", "kw", "tx", "kg"}'
LABELS = '{"\u5168\u90e8", "WY", "KW", "TX", "KG"}'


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

    # 1) member button field
    i = find_line(lines, 'private Button eqBtn;')
    if i < 0:
        raise SystemExit('MISSING eqBtn field')
    lines.insert(i + 1, '    private Button srcBtn;')

    # 2) prefSource field
    i = find_line(lines, 'private String quality = "320k";')
    if i < 0:
        raise SystemExit('MISSING quality field')
    lines.insert(i + 1, '    private String prefSource = "";')

    # 3) restore persisted platform after restoreBassVirt()
    i = find_line(lines, '        restoreBassVirt();')
    if i < 0:
        raise SystemExit('MISSING restoreBassVirt')
    lines.insert(i + 1,
        '        prefSource = getSharedPreferences(PREFS, MODE_PRIVATE).getString("pref_source", "");')
    lines.insert(i + 2, '        refreshSrcBtn();')

    # 4) platform button in row2, right after the quality spinner
    i = find_line(lines, 'row2.addView(qsp,')
    if i < 0:
        raise SystemExit('MISSING qsp addView')
    btn_block = [
        '        srcBtn = btn(' + LBL_PLATFORM + ' + ' + LBL_ALL + ', new View.OnClickListener() {',
        '            public void onClick(View v) { showSourcePicker(); }',
        '        });',
        '        srcBtn.setTextSize(ts(14));',
        '        row2.addView(srcBtn, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 0.9f));',
    ]
    lines[i + 1:i + 1] = btn_block

    # 5) filter online backfills (leave local lists untouched)
    repl = {
        'tracks.addAll(cachedList);': 'tracks.addAll(filterSource(cachedList));',
        'tracks.addAll(got);': 'tracks.addAll(filterSource(got));',
        'tracks.addAll(r);': 'tracks.addAll(filterSource(r));',
    }
    for idx, l in enumerate(lines):
        for old, new in repl.items():
            if l.strip() == old:
                lines[idx] = l.replace(old, new)

    # 6) helper + picker methods, inserted before showEqPicker()
    i = find_line(lines, '    private void showEqPicker() {')
    if i < 0:
        raise SystemExit('MISSING showEqPicker anchor')
    helpers = [
        '    private List<Track> filterSource(List<Track> in) {',
        '        if (prefSource == null || prefSource.length() == 0) return in;',
        '        List<Track> out = new ArrayList<>();',
        '        for (Track t : in) if (prefSource.equals(t.source)) out.add(t);',
        '        return out;',
        '    }',
        '',
        '    private void refreshSrcBtn() {',
        '        if (srcBtn == null) return;',
        '        String[] opts = ' + OPTS + ';',
        '        String[] labs = ' + LABELS + ';',
        '        String lab = labs[0];',
        '        for (int k = 0; k < opts.length; k++) if (opts[k].equals(prefSource)) lab = labs[k];',
        '        srcBtn.setText(' + LBL_PLATFORM + ' + lab);',
        '    }',
        '',
        '    private void showSourcePicker() {',
        '        final String[] opts = ' + OPTS + ';',
        '        final String[] labs = ' + LABELS + ';',
        '        AlertDialog.Builder b = new AlertDialog.Builder(this);',
        '        b.setTitle(' + LBL_PICK + ');',
        '        b.setItems(labs, new DialogInterface.OnClickListener() {',
        '            public void onClick(DialogInterface d, int i) {',
        '                prefSource = opts[i];',
        '                getSharedPreferences(PREFS, MODE_PRIVATE).edit()',
        '                        .putString("pref_source", prefSource).apply();',
        '                refreshSrcBtn();',
        '                toast(' + LBL_PLATFORM + ' + labs[i] + ' + LBL_HINT + ');',
        '            }',
        '        });',
        '        b.show();',
        '    }',
        '',
    ]
    lines[i:i] = helpers

    io.open(MAIN, 'w', encoding='utf-8', newline='\n').write(NL.join(lines))
    print('patched v49 source picker')


if __name__ == '__main__':
    main()
