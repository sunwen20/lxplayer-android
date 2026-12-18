import io
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
G = ROOT / 'app/build.gradle'

OLD_NAMES = '        String[] names = {"\\u539f\\u58f0", "\\u6d41\\u884c", "\\u91cd\\u4f4e\\u97f3", "\\u4eba\\u58f0", "\\u7535\\u5b50"};'
NEW_NAMES = ('        String[] names = {"\\u539f\\u58f0", "\\u6d41\\u884c", "\\u91cd\\u4f4e\\u97f3", "\\u4eba\\u58f0", "\\u7535\\u5b50",\n'
             '                "\\u9752\\u5e74\\u6d3b\\u529b", "\\u5747\\u8861\\u8010\\u542c", "\\u6210\\u719f\\u6e05\\u6670"};')

OLD_LAST = '                {5, 4, 0, -1, 0, 2, 3, 4, 4, 3}\n        };'
NEW_LAST = ('                {5, 4, 0, -1, 0, 2, 3, 4, 4, 3},\n'
            '                {4, 5, 4, 2, 1, 0, 1, 2, 2, 3},\n'
            '                {2, 3, 2, 1, 0, 1, 2, 2, 1, 0},\n'
            '                {2, 2, 1, 0, 0, 1, 3, 3, 2, 1}\n        };')

OLD_LOOP = '''        LinearLayout ps = row();
        for (int i = 0; i < names.length; i++) {
            final float[] pr = presets[i];
            final String nm = names[i];
            ps.addView(btn(nm, new View.OnClickListener() {
                public void onClick(View v) { applyPreset(pr, nm); }
            }), lp1());
        }
        root.addView(ps);'''
NEW_LOOP = '''        for (int r = 0; r < 2; r++) {
            LinearLayout ps = row();
            for (int c = 0; c < 4; c++) {
                int i = r * 4 + c;
                if (i >= names.length) break;
                final float[] pr = presets[i];
                final String nm = names[i];
                ps.addView(btn(nm, new View.OnClickListener() {
                    public void onClick(View v) { applyPreset(pr, nm); }
                }), lp1());
            }
            root.addView(ps);
        }'''


def main():
    src = io.open(J, encoding='utf-8').read()
    if '\\u9752\\u5e74\\u6d3b\\u529b' in src:
        print('already patched')
        return
    for old, new in [(OLD_NAMES, NEW_NAMES), (OLD_LAST, NEW_LAST), (OLD_LOOP, NEW_LOOP)]:
        if old not in src:
            sys.exit('ANCHOR MISSING: ' + old.splitlines()[0][:60])
        src = src.replace(old, new, 1)
    with io.open(J, 'w', encoding='utf-8', newline='\n') as f:
        f.write(src)

    g = io.open(G, encoding='utf-8').read()
    if 'versionCode 22' not in g:
        g = g.replace('versionCode 21', 'versionCode 22').replace('versionName "3.1"', 'versionName "3.2"')
        with io.open(G, 'w', encoding='utf-8', newline='\n') as f:
            f.write(g)
    print('patched', J, len(src))


if __name__ == '__main__':
    main()
