# -*- coding: utf-8 -*-
"""v61: 应用名“云瑶”更正为“云谣”（含 app_name 资源与文案），版本 4.4。"""
import os

GRADLE = "app/build.gradle"
ROOT = "app/src/main"
FIX = [("云瑶", "云谣"),
       ("\\u4e91\\u7476", "\\u4e91\\u8c23")]

# ---------------- build.gradle ----------------
g = open(GRADLE, encoding="utf-8").read()
if 'resValue "string", "app_name", "\\u4e91\\u7476"' not in g:
    raise SystemExit("anchor fail [app_name]")
g = g.replace('resValue "string", "app_name", "\\u4e91\\u7476"',
              'resValue "string", "app_name", "\\u4e91\\u8c23"')
if 'versionCode 33' not in g or '// v60' not in g:
    raise SystemExit("anchor fail [version]")
g = g.replace('        versionCode 33', '        versionCode 34')
g = g.replace('        versionName "4.3" // v60', '        versionName "4.4" // v61')
open(GRADLE, "w", encoding="utf-8").write(g)

# ---------------- 文案：云瑶 -> 云谣 ----------------
hits = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    for fn in filenames:
        if not fn.endswith((".java", ".xml")):
            continue
        p = os.path.join(dirpath, fn)
        s = open(p, encoding="utf-8").read()
        t = s
        for a, b in FIX:
            if a in t:
                hits += t.count(a)
                t = t.replace(a, b)
        if t != s:
            open(p, "w", encoding="utf-8").write(t)

print("v61 patched ok, replaced=%d" % hits)
