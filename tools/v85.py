import io, os, re
ROOT = os.environ.get("LXROOT") or "."

# 1) Manifest: drop BYDAUTO permissions and the probe activity declaration
m = os.path.join(ROOT, "app/src/main/AndroidManifest.xml")
s = io.open(m, encoding="utf-8").read()
perms = [
    '    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_GET" />\n',
    '    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_SET" />\n',
    '    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_COMMON" />\n',
    '    <uses-permission android:name="android.permission.BYDAUTO_COMMON" />\n',
]
for p in perms:
    if p not in s:
        raise SystemExit("v85 anchor missing: " + p.strip())
    s = s.replace(p, "", 1)
act = ('        <activity\n'
       '            android:name=".CarProbeActivity"\n'
       '            android:exported="false"\n'
       '            android:configChanges="orientation|screenSize|keyboardHidden"\n'
       '            android:theme="@android:style/Theme.Material.NoActionBar" />\n')
if act not in s:
    raise SystemExit("v85 anchor missing: CarProbeActivity declaration")
s = s.replace(act, "", 1)
io.open(m, "w", encoding="utf-8").write(s)

# 2) MainActivity: drop the settings entry button
a = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/MainActivity.java")
t = io.open(a, encoding="utf-8").read()
row = ('        LinearLayout rowCar = row();\n'
       '        rowCar.addView(btn("\\u8f66\\u8f86\\u706f\\u5149", new View.OnClickListener() {\n'
       '            public void onClick(View v) {\n'
       '                startActivity(new Intent(MainActivity.this, CarProbeActivity.class));\n'
       '            }\n'
       '        }), lp1());\n'
       '        root.addView(rowCar);\n')
if row not in t:
    raise SystemExit("v85 anchor missing: car light button")
t = t.replace(row, "", 1)
io.open(a, "w", encoding="utf-8").write(t)

# 3) CarProbeActivity: reduce to an empty shell, no BYDAUTO reflection left
c = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
old = io.open(c, encoding="utf-8").read()
if "BYDAuto" not in old:
    raise SystemExit("v85 anchor missing: probe source already gone")
io.open(c, "w", encoding="utf-8").write(
    "package com.local.lxplayer;\n\n"
    "/** v85: BYD light probe removed - the light API needs platform-signed permissions. */\n"
    "public class CarProbeActivity extends android.app.Activity {\n"
    "}\n")

g = os.path.join(ROOT, "app/build.gradle")
b = io.open(g, encoding="utf-8").read()
b2 = re.sub(r"versionCode\s+57", "versionCode 58", b, count=1)
b2 = re.sub(r'versionName\s+"6\.7"', 'versionName "6.8"', b2, count=1)
if b2 == b:
    raise SystemExit("v85 anchor missing: gradle version")
io.open(g, "w", encoding="utf-8").write(b2)
print("v85 -> 58 / 6.8 (car light probe removed)")
