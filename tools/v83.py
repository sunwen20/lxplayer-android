import io, os, re
ROOT = os.environ.get("LXROOT") or "."
p = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
s = io.open(p, encoding="utf-8").read()

a1 = "        s.append(permDump(dev));\n"
if a1 not in s:
    raise SystemExit("v83 anchor missing: permDump call")
s = s.replace(a1, a1 + "        s.append(mediaDump(dev));\n", 1)

anchor = "    private static String err(Throwable t) {"
if anchor not in s:
    raise SystemExit("v83 anchor missing: err()")
method = '''    private String mediaDump(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\\n== 12. PERM DEF + MEDIA ==\\n");
        String[] ps = {"android.permission.BYDAUTO_LIGHT_GET",
                "android.permission.BYDAUTO_LIGHT_SET",
                "android.permission.BYDAUTO_LIGHT_COMMON",
                "android.permission.BYDAUTO_COMMON"};
        for (int i = 0; i < ps.length; i++) {
            try {
                android.content.pm.PermissionInfo info =
                        getPackageManager().getPermissionInfo(ps[i], 0);
                s.append("def ").append(ps[i]).append(" level=")
                        .append(info.protectionLevel).append(" pkg=")
                        .append(info.packageName).append("\\n");
            } catch (Throwable t) {
                s.append("def ").append(ps[i]).append(" -> ").append(err(t)).append("\\n");
            }
        }
        try {
            int fl = getApplicationInfo().flags;
            s.append("self flags=").append(fl)
                    .append(" system=").append((fl & 1) != 0)
                    .append(" updatedSys=").append((fl & 128) != 0).append("\\n");
        } catch (Throwable t) {
            s.append("self flags ERR ").append(err(t)).append("\\n");
        }
        if (d == null) {
            s.append("no-dev\\n");
            return s.toString();
        }
        Class<?> dc = d.getClass();
        Method ms = findM(dc, "setMediaState", new Class[]{int.class, int.class, int.class});
        if (ms == null) {
            s.append("setMediaState -> missing\\n");
        } else {
            try {
                s.append("setMediaState(3,1,0) -> ").append(ms.invoke(d, 3, 1, 0)).append("\\n");
            } catch (Throwable t) {
                s.append("setMediaState -> ERR ").append(err(t)).append("\\n");
            }
        }
        byte[] buf = new byte[256];
        for (int i = 0; i < buf.length; i++) buf[i] = (byte) (i % 64);
        Method mi = findM(dc, "setMediaInfo", new Class[]{int.class, int.class, byte[].class});
        if (mi == null) {
            s.append("setMediaInfo -> missing\\n");
        } else {
            try {
                s.append("setMediaInfo(1,256,buf) -> ").append(mi.invoke(d, 1, 256, buf)).append("\\n");
            } catch (Throwable t) {
                s.append("setMediaInfo -> ERR ").append(err(t)).append("\\n");
            }
        }
        Method g = findM(dc, "get", new Class[]{int[].class, Class.class});
        Class<?> ec = evClass();
        if (g != null && ec != null) {
            s.append("re12 0x28800150 -> ").append(readEv(g, ec, 0x28800150, d)).append("\\n");
        }
        return s.toString();
    }

'''
s = s.replace(anchor, method + anchor, 1)
io.open(p, "w", encoding="utf-8").write(s)

g = os.path.join(ROOT, "app/build.gradle")
t = io.open(g, encoding="utf-8").read()
t2 = re.sub(r"versionCode\\s+55", "versionCode 56", t, count=1)
t2 = re.sub(r'versionName\\s+"6\\.5"', 'versionName "6.6"', t2, count=1)
if t2 == t:
    raise SystemExit("v83 anchor missing: gradle version")
io.open(g, "w", encoding="utf-8").write(t2)
print("v83 -> 56 / 6.6 (perm definition probe + setMediaInfo/setMediaState)")
