# -*- coding: utf-8 -*-
# v3.1：音源管理弹框高度随音源数量自适应，去掉大片空白
import io

M = 'app/src/main/java/com/local/lxplayer/MainActivity.java'
s = io.open(M, encoding='utf-8').read()

OLD = '        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(280)));'
NEW = '''        int listH = fs.length == 0 ? dp(86) : Math.min(dp(300), fs.length * dp(48) + dp(10));
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, listH));'''

if 'int listH = fs.length' in s:
    print('already patched v31')
else:
    if OLD not in s:
        raise SystemExit('marker missing: list height')
    s = s.replace(OLD, NEW, 1)
    io.open(M, 'w', encoding='utf-8').write(s)
    print('patched v31')
