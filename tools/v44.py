# -*- coding: utf-8 -*-
# v44: 持久化低音增强 / 空间音效强度（bbStr / vzStr，0-100）。
#  - 两个 SeekBar 拖动结束/变化时 commit 保存；
#  - onCreate 恢复 bbStr / vzStr，面板打开时按恢复值渲染 SeekBar，起播后 attachEq 套用。
# 依赖 v42/v43 已注入 SP 存取；CI 顺序 v42 -> v43 -> v44。
import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'bass_str'

def main():
    src = io.open(J, encoding='utf-8').read()
    if MARK in src:
        print('already patched')
        return
    pairs = []

    # 1) 低音 SeekBar 变化时保存
    old = (
        '            public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {' + NL +
        '                bbStr = pr;' + NL +
        '                applyBass();' + NL +
        '            }'
    )
    new = (
        '            public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {' + NL +
        '                bbStr = pr;' + NL +
        '                applyBass();' + NL +
        '                saveBassVirt();' + NL +
        '            }'
    )
    pairs.append((old, new))

    # 2) 空间 SeekBar 变化时保存
    old = (
        '            public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {' + NL +
        '                vzStr = pr;' + NL +
        '                applyVirt();' + NL +
        '            }'
    )
    new = (
        '            public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {' + NL +
        '                vzStr = pr;' + NL +
        '                applyVirt();' + NL +
        '                saveBassVirt();' + NL +
        '            }'
    )
    pairs.append((old, new))

    # 3) 注入保存 / 恢复方法（插在 applyBass 之前）
    old = '    private void applyBass() {'
    new = (
        '    private void saveBassVirt() {' + NL +
        '        try {' + NL +
        '            getSharedPreferences(PREFS, MODE_PRIVATE).edit()' + NL +
        '                    .putInt("bass_str", bbStr)' + NL +
        '                    .putInt("virt_str", vzStr).commit();' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '    }' + NL + NL +
        '    private void restoreBassVirt() {' + NL +
        '        try {' + NL +
        '            SharedPreferences sp = getSharedPreferences(PREFS, MODE_PRIVATE);' + NL +
        '            bbStr = sp.getInt("bass_str", 0);' + NL +
        '            vzStr = sp.getInt("virt_str", 0);' + NL +
        '        } catch (Throwable ignored) {' + NL +
        '        }' + NL +
        '    }' + NL + NL +
        '    private void applyBass() {'
    )
    pairs.append((old, new))

    # 4) onCreate 恢复低音 / 空间强度
    old = (
        '        restoreEqPref();' + NL +
        r'        if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);'
    )
    new = (
        '        restoreEqPref();' + NL +
        '        restoreBassVirt();' + NL +
        r'        if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);'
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
