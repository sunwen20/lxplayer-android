import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
G = ROOT / 'app/build.gradle'
NL = chr(10)
MARK = 'eqStat'


def U(s):
    out = []
    for ch in s:
        if ord(ch) > 127:
            out.append(chr(92) + 'u%04x' % ord(ch))
        else:
            out.append(ch)
    return ''.join(out)


MSG_DEAD = U('音效未生效：设备音效已被其他 App（如全局音效）占用，请先关掉它')
MSG_NOEQ = U('音效状态：未生效（被其他音效 App 占用）')
MSG_OK = U('音效状态：已生效 · 本机 ')
MSG_BAND = U(' 段')

# 1) 三组年龄段预设加强（原来是 +2~+5dB 的温和档，听感太弱）
OLD_PRESETS = ('                {4, 5, 4, 2, 1, 0, 1, 2, 2, 3},' + NL +
               '                {2, 3, 2, 1, 0, 1, 2, 2, 1, 0},' + NL +
               '                {2, 2, 1, 0, 0, 1, 3, 3, 2, 1}' + NL)
NEW_PRESETS = ('                {6, 7, 6, 3, 1, 0, 1, 3, 3, 4},' + NL +
               '                {4, 5, 4, 2, 0, 1, 3, 3, 2, 1},' + NL +
               '                {3, 3, 2, 0, 0, 2, 5, 5, 3, 2}' + NL)

# 2) 字段
OLD_FIELD = '    private Equalizer eq;'
NEW_FIELD = ('    private Equalizer eq;' + NL +
             '    private boolean eqFail = false;' + NL +
             '    private boolean eqWarned = false;' + NL +
             '    private TextView eqStat;')

# 3) attachEq 记录失败原因 + 状态刷新
OLD_ATTACH = '''    private void attachEq() {
        try {
            if (eq != null) {
                eq.release();
                eq = null;
            }
            eq = new Equalizer(0, mp.getAudioSessionId());
            eq.setEnabled(true);
            applyEq();
        } catch (Exception ignored) {
        }
    }'''
NEW_ATTACH = '''    private void attachEq() {
        try {
            if (eq != null) {
                eq.release();
                eq = null;
            }
            eq = new Equalizer(0, mp.getAudioSessionId());
            eq.setEnabled(true);
            eqFail = false;
            applyEq();
        } catch (Throwable t) {
            eq = null;
            eqFail = true;
            warnEqDead();
        }
        refreshEqStat();
    }

    private void warnEqDead() {
        if (eqWarned) return;
        eqWarned = true;
        toast("@MSG_DEAD@");
    }

    private void refreshEqStat() {
        if (eqStat == null) return;
        String s;
        if (eq == null) {
            s = "@MSG_NOEQ@";
        } else {
            int n = 0;
            try { n = eq.getNumberOfBands(); } catch (Throwable t) { }
            s = "@MSG_OK@" + n + "@MSG_BAND@";
        }
        eqStat.setText(s);
    }'''

# 4) applyEq：空实例时即时补挂，失败给提示
OLD_APPLY_HEAD = '''    private void applyEq() {
        if (eq == null) return;'''
NEW_APPLY_HEAD = '''    private void applyEq() {
        if (eq == null) {
            if (mp != null) attachEq();
            if (eq == null) {
                warnEqDead();
                refreshEqStat();
                return;
            }
        }'''

OLD_APPLY_TAIL = '''            eq.setEnabled(true);
        } catch (Exception ignored) {
        }
    }'''
NEW_APPLY_TAIL = '''            eq.setEnabled(true);
            eqFail = false;
        } catch (Throwable t) {
            eqFail = true;
            warnEqDead();
        }
        refreshEqStat();
    }'''

# 5) 弹窗里显示状态行
OLD_TIP = '''        root.addView(tip);

        d.setContentView(root);'''
NEW_TIP = '''        root.addView(tip);

        eqStat = new TextView(this);
        eqStat.setTextColor(Color.rgb(120, 230, 240));
        eqStat.setTextSize(12);
        eqStat.setGravity(Gravity.CENTER);
        root.addView(eqStat);
        refreshEqStat();

        d.setContentView(root);'''


def fill(s):
    return (s.replace('@MSG_DEAD@', MSG_DEAD)
             .replace('@MSG_NOEQ@', MSG_NOEQ)
             .replace('@MSG_OK@', MSG_OK)
             .replace('@MSG_BAND@', MSG_BAND))


def main():
    src = io.open(J, encoding='utf-8').read()
    if MARK in src and 'eqWarned' in src:
        print('already patched')
        return
    pairs = [(OLD_PRESETS, NEW_PRESETS), (OLD_FIELD, NEW_FIELD),
             (OLD_ATTACH, fill(NEW_ATTACH)), (OLD_APPLY_HEAD, NEW_APPLY_HEAD),
             (OLD_APPLY_TAIL, NEW_APPLY_TAIL), (OLD_TIP, NEW_TIP)]
    for old, new in pairs:
        if old not in src:
            sys.exit('ANCHOR MISSING: ' + old.splitlines()[0][:70])
        src = src.replace(old, new, 1)
    with io.open(J, 'w', encoding='utf-8', newline=NL) as f:
        f.write(src)

    g = io.open(G, encoding='utf-8').read()
    g = g.replace('versionCode 22', 'versionCode 23')
    g = g.replace('versionName "3.2"', 'versionName "3.3"')
    with io.open(G, 'w', encoding='utf-8', newline=NL) as f:
        f.write(g)
    print('patched', J, len(src))


if __name__ == '__main__':
    main()
