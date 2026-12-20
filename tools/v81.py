#!/usr/bin/env python3
# v81: add BYDAUTO_LIGHT permissions + permission diagnostics
import io, os, re

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
MAN = os.path.join(ROOT, "app/src/main/AndroidManifest.xml")
GRA = os.path.join(ROOT, "app/build.gradle")

x = io.open(MAN, encoding="utf-8").read()
anchor = '    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />\n'
perms = ('    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_GET" />\n'
         '    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_SET" />\n'
         '    <uses-permission android:name="android.permission.BYDAUTO_LIGHT_COMMON" />\n'
         '    <uses-permission android:name="android.permission.BYDAUTO_COMMON" />\n')
if "BYDAUTO_LIGHT_GET" not in x:
    if anchor not in x:
        raise SystemExit("v81: manifest anchor missing")
    x = x.replace(anchor, anchor + perms, 1)
    io.open(MAN, "w", encoding="utf-8").write(x)

s = io.open(F, encoding="utf-8").read()
if "permDump" not in s:
    old = "        s.append(evDump(dev));\n"
    if old not in s:
        raise SystemExit("v81: call anchor missing")
    s = s.replace(old, old + "        s.append(permDump(dev));\n", 1)

methods = r'''    private String call0(Object d, String name) {
        if (d == null) return "no-dev";
        try {
            Method m = findM(d.getClass(), name, new Class[]{});
            if (m == null) return "missing";
            return String.valueOf(m.invoke(d));
        } catch (Throwable t) {
            return "ERR " + err(t);
        }
    }

    private String permDump(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\n== 11. PERMISSION ==\n");
        s.append("getPermission()    = ").append(call0(d, "getPermission")).append("\n");
        s.append("getSetPermission() = ").append(call0(d, "getSetPermission")).append("\n");
        s.append("getDeviceType()    = ").append(call0(d, "getDeviceType")).append("\n");
        s.append("getType()          = ").append(call0(d, "getType")).append("\n");
        String[] ps = {"android.permission.BYDAUTO_LIGHT_GET",
                "android.permission.BYDAUTO_LIGHT_SET",
                "android.permission.BYDAUTO_LIGHT_COMMON",
                "android.permission.BYDAUTO_COMMON"};
        for (int i = 0; i < ps.length; i++) {
            int st;
            try {
                st = checkSelfPermission(ps[i]);
            } catch (Throwable t) {
                st = -9;
            }
            s.append("self ").append(ps[i]).append(" = ").append(st).append("\n");
        }
        try {
            android.content.pm.PackageInfo pi = getPackageManager()
                    .getPackageInfo(getPackageName(), 4096);
            String[] req = pi.requestedPermissions;
            s.append("requested:");
            if (req != null) {
                for (int i = 0; i < req.length; i++) {
                    if (req[i].indexOf("BYDAUTO") >= 0) s.append(" ").append(req[i]);
                }
            }
            s.append("\n");
        } catch (Throwable t) {
            s.append("pkginfo ERR ").append(err(t)).append("\n");
        }
        Class<?> ec = evClass();
        Method g = findM(d == null ? Object.class : d.getClass(), "get",
                new Class[]{int[].class, Class.class});
        if (g != null && d != null && ec != null) {
            s.append("reread 0x28800150 -> ").append(readEv(g, ec, 0x28800150, d)).append("\n");
            s.append("reread 0x12D00038 -> ").append(readEv(g, ec, 0x12D00038, d)).append("\n");
        }
        return s.toString();
    }

'''
m_anchor = "    private static String err(Throwable t) {\n"
if "private String permDump(" not in s:
    if m_anchor not in s:
        raise SystemExit("v81: method anchor missing")
    s = s.replace(m_anchor, methods + m_anchor, 1)

s = s.replace(" v79", " v81")
io.open(F, "w", encoding="utf-8").write(s)

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 54", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "6.4"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v81 -> 54 / 6.4 (bydauto light permissions + perm dump)")
