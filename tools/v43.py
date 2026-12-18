# -*- coding: utf-8 -*-
# v43: 修音效持久化两处问题
#  1) onCreate 中 buildUi() 先创建 eqBtn（文案取默认“原声”），restoreEqPref() 后跑，
#     恢复 presetName 后未回头刷新 eqBtn 文案；这里在 restore 之后显式 setText 刷新。
#  2) saveEqPref 由 apply() 改为 commit() 同步落盘，避免强杀截断异步写盘。
#  3) restoreEqPref 拆成两段独立 try，gains 解析异常不再吞掉 presetName 恢复。
# 依赖 v42 已注入 saveEqPref / restoreEqPref；CI 顺序 v42 -> v43。
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'eq_preset_btn'

def main():
    src = io.open(J, encoding='utf-8').read()
    if MARK in src:
        print('already patched')
        return
    pairs = []

    # 1) restore 之后刷新主页音效按钮文案
    old = (
        '        restoreEqPref();' + NL +
        '        String p = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);'
    )
    new = (
        '        restoreEqPref();' + NL +
        '        if (eqBtn != null) eqBtn.setText("\\u97f3\\u6548\\uff1a" + presetName);' + NL +
        '        String p = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);'
    )
    pairs.append((old, new))

    # 2) 同步落盘：apply -> commit
    old = (
        '            sp.edit().putString("eq_preset", presetName)' + NL +
        '                    .putString("eq_gains", sb.toString()).apply();'
    )
    new = (
        '            sp.edit().putString("eq_preset", presetName)' + NL +
        '                    .putString("eq_gains", sb.toString()).commit();'
    )
    pairs.append((old, new))

    # 3) restore 分段独立 try，presetName 先于 gains 恢复
    old = (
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
        '    }'
    )
    new = (
        '    private void restoreEqPref() {' + NL +
        '        try {' + NL +
        '            SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '            String pn = sp.getString("eq_preset", null);' + NL +
        '            if (pn != null && pn.length() > 0) presetName = pn;' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '        try {' + NL +
        '            SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '            String g = sp.getString("eq_gains", null);' + NL +
        '            if (g != null && g.length() > 0) {' + NL +
        '                String[] parts = g.split(",");' + NL +
        '                for (int i = 0; i < gains.length && i < parts.length; i++) {' + NL +
        '                    gains[i] = Float.parseFloat(parts[i].trim());' + NL +
        '                }' + NL +
        '            }' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '    }'
    )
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
