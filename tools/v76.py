#!/usr/bin/env python3
# v76 \u6ce8\u518c\u8f66\u8f86\u706f\u5149\u63a2\u6d4b\u9875\uff08CarProbeActivity \u5df2\u4f5c\u4e3a\u666e\u901a\u6e90\u7801\u6587\u4ef6\u653e\u5728 app/src/main/java\uff09
#   \u53ea\u505a\u4e09\u4ef6\u4e8b\uff1a\u6e05\u5355\u6ce8\u518c Activity\u3001\u8bbe\u7f6e\u9762\u677f\u52a0\u5165\u53e3\u3001\u7248\u672c\u53f7 -> 49 / 5.9
import io, os, re

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer")
MAI = os.path.join(JAVA, "MainActivity.java")
MAN = os.path.join(ROOT, "app/src/main/AndroidManifest.xml")
GRA = os.path.join(ROOT, "app/build.gradle")

if not os.path.exists(os.path.join(JAVA, "CarProbeActivity.java")):
    raise SystemExit("v76: CarProbeActivity.java missing")

# 1) manifest
x = io.open(MAN, encoding="utf-8").read()
mAnchor = ('        <activity\n'
           '            android:name=".LyricsActivity"\n'
           '            android:exported="false"\n'
           '            android:configChanges="orientation|screenSize|keyboardHidden"\n'
           '            android:theme="@android:style/Theme.Material.NoActionBar" />\n')
addAct = ('        <activity\n'
          '            android:name=".CarProbeActivity"\n'
          '            android:exported="false"\n'
          '            android:configChanges="orientation|screenSize|keyboardHidden"\n'
          '            android:theme="@android:style/Theme.Material.NoActionBar" />\n')
if 'android:name=".CarProbeActivity"' not in x:
    if mAnchor not in x:
        raise SystemExit("v76 anchor missing in AndroidManifest")
    io.open(MAN, "w", encoding="utf-8").write(x.replace(mAnchor, mAnchor + addAct, 1))

# 2) settings entry
m = io.open(MAI, encoding="utf-8").read()
anchor = "        root.addView(rowLc2);\n"
add = ('        LinearLayout rowCar = row();\n'
       '        rowCar.addView(btn("\\u8f66\\u8f86\\u706f\\u5149", new View.OnClickListener() {\n'
       '            public void onClick(View v) {\n'
       '                startActivity(new Intent(MainActivity.this, CarProbeActivity.class));\n'
       '            }\n'
       '        }), lp1());\n'
       '        root.addView(rowCar);\n')
if "CarProbeActivity.class" not in m:
    if anchor not in m:
        raise SystemExit("v76 anchor missing in MainActivity")
    io.open(MAI, "w", encoding="utf-8").write(m.replace(anchor, anchor + add, 1))

# 3) version
g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 49", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.9"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v76 -> 49 / 5.9 (CarProbeActivity registered)")
