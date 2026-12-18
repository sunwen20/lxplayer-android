# -*- coding: utf-8 -*-
# v42: 1) 音效选择持久化（重启保持）；2) 主页当前选中曲目低调高亮。
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'TrackAdapter'


def main():
    src = io.open(J, encoding='utf-8').read()
    if MARK in src and 'eq_gains' in src:
        print('already patched')
        return

    pairs = []

    # 1) onCreate 里恢复上次音效选择（预设名 + 十段增益）
    old = '        String p = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);'
    new = ('        restoreEqPref();' + NL + old)
    pairs.append((old, new))

    # 2) 列表改用带高亮的适配器
    old = ('        adapter = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, '
           'new ArrayList<String>());')
    new = '        adapter = new TrackAdapter(this, new ArrayList<String>());'
    pairs.append((old, new))

    # 3) 自定义拖杆即时持久化
    old = (r'                    presetName = "\u81ea\u5b9a\u4e49";' + NL +
           r'                    if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);')
    new = (r'                    presetName = "\u81ea\u5b9a\u4e49";' + NL +
           '                    saveEqPref();' + NL +
           r'                    if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);')
    pairs.append((old, new))

    # 4) applyPreset 持久化，并在其后追加辅助方法与高亮适配器
    old = (
        '    private void applyPreset(float[] pr, String nm) {' + NL +
        '        for (int i = 0; i < 10; i++) {' + NL +
        '            gains[i] = pr[i];' + NL +
        '            if (dlgBars[i] != null) dlgBars[i].setProgress((int) (120 + pr[i] * 10));' + NL +
        '            if (dlgVals[i] != null) dlgVals[i].setText(fmt(pr[i]));' + NL +
        '        }' + NL +
        '        presetName = nm;' + NL +
        r'        if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);' + NL +
        '        applyEq();' + NL +
        '    }'
    )
    new = (
        '    private void applyPreset(float[] pr, String nm) {' + NL +
        '        for (int i = 0; i < 10; i++) {' + NL +
        '            gains[i] = pr[i];' + NL +
        '            if (dlgBars[i] != null) dlgBars[i].setProgress((int) (120 + pr[i] * 10));' + NL +
        '            if (dlgVals[i] != null) dlgVals[i].setText(fmt(pr[i]));' + NL +
        '        }' + NL +
        '        presetName = nm;' + NL +
        '        saveEqPref();' + NL +
        r'        if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);' + NL +
        '        applyEq();' + NL +
        '    }' + NL + NL +
        '    private void saveEqPref() {' + NL +
        '        try {' + NL +
        '            SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '            StringBuilder sb = new StringBuilder();' + NL +
        '            for (int i = 0; i < gains.length; i++) {' + NL +
        '                if (i > 0) sb.append(\',\');' + NL +
        '                sb.append(gains[i]);' + NL +
        '            }' + NL +
        '            sp.edit().putString("eq_preset", presetName)' + NL +
        '                    .putString("eq_gains", sb.toString()).apply();' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '    }' + NL + NL +
        '    private void restoreEqPref() {' + NL +
        '        try {' + NL +
        '            SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '            String g = sp.getString("eq_gains", null);' + NL +
        '            if (g != null && g.length() > 0) {' + NL +
        '                String[] parts = g.split(",");' + NL +
        '                for (int i = 0; i < gains.length && i < parts.length; i++) {' + NL +
        '                    gains[i] = Float.parseFloat(parts[i].trim());' + NL +
        '                }' + NL +
        '            }' + NL +
        '            String pn = sp.getString("eq_preset", null);' + NL +
        '            if (pn != null && pn.length() > 0) presetName = pn;' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '    }' + NL + NL +
        '    private class TrackAdapter extends ArrayAdapter<String> {' + NL +
        '        TrackAdapter(android.content.Context ctx, java.util.List<String> items) {' + NL +
        '            super(ctx, android.R.layout.simple_list_item_1, items);' + NL +
        '        }' + NL +
        '        @Override' + NL +
        '        public View getView(int position, View convertView, android.view.ViewGroup parent) {' + NL +
        '            View v = super.getView(position, convertView, parent);' + NL +
        '            if (v instanceof TextView) {' + NL +
        '                TextView tv = (TextView) v;' + NL +
        '                if (position == cur) {' + NL +
        '                    tv.setBackground(roundBg(0x334A5BD8, 0x2E8FA0FF, dp(12)));' + NL +
        '                    tv.setTextColor(Color.rgb(238, 242, 255));' + NL +
        '                    tv.setTypeface(tv.getTypeface(), android.graphics.Typeface.BOLD);' + NL +
        '                } else {' + NL +
        '                    tv.setBackgroundColor(0x00000000);' + NL +
        '                    tv.setTextColor(Color.rgb(200, 208, 228));' + NL +
        '                }' + NL +
        '            }' + NL +
        '            return v;' + NL +
        '        }' + NL +
        '    }'
    )
    pairs.append((old, new))

    # 5) 切歌后刷新列表，让高亮跟随当前曲目
    old = ('        Track t = tracks.get(i);' + NL +
           '        updateStatus();' + NL +
           '        saveLast();')
    new = ('        Track t = tracks.get(i);' + NL +
           '        updateStatus();' + NL +
           '        if (adapter != null) adapter.notifyDataSetChanged();' + NL +
           '        saveLast();')
    pairs.append((old, new))

    for old, new in pairs:
        if old not in src:
            sys.exit('ANCHOR MISSING: ' + old.splitlines()[0][:80])
        src = src.replace(old, new, 1)

    with io.open(J, 'w', encoding='utf-8', newline=NL) as f:
        f.write(src)
    print('patched', J, len(src))


if __name__ == '__main__':
    main()
