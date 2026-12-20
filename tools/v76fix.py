#!/usr/bin/env python3
# v76fix: CarProbeActivity.start() \u91cc final String r \u5728 try/catch \u4e24\u8def\u8d4b\u503c\u4f1a\u62a5
#   "variable r might already have been assigned"\uff0c\u6539\u4e3a\u5148\u843d\u5230\u4e34\u65f6\u53d8\u91cf\u518d final \u4e00\u6b21\u3002
import io, os, sys

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
if not os.path.exists(F):
    raise SystemExit("v76fix: CarProbeActivity.java missing")
s = io.open(F, encoding="utf-8").read()
if "final String r = rt;" in s:
    print("v76fix: already applied")
    sys.exit(0)

old1 = "                final String r;\n"
new1 = "                String rt = null;\n"
if old1 not in s:
    raise SystemExit("v76fix anchor1 missing")
s = s.replace(old1, new1, 1)
if "                    r = probe();\n" not in s:
    raise SystemExit("v76fix anchor2 missing")
s = s.replace("                    r = probe();\n", "                    rt = probe();\n", 1)
i = s.find("                    rt = probe();\n")
j = s.find("                    r = ", i)
if j < 0:
    raise SystemExit("v76fix anchor3 missing")
s = s[:j] + "                    rt = " + s[j + len("                    r = "):]
k = s.find("                }\n                ui.post(new Runnable() {", j)
if k < 0:
    raise SystemExit("v76fix anchor4 missing")
ins = "                }\n                final String r = rt;\n                ui.post(new Runnable() {"
s = s[:k] + ins + s[k + len("                }\n                ui.post(new Runnable() {"):]
io.open(F, "w", encoding="utf-8").write(s)
print("v76fix applied")
