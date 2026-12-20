#!/usr/bin/env python3
# v77: CarProbeActivity \u6df1\u5ea6\u63a2\u6d4b\uff08\u53ea\u8bfb\uff09\uff1a\u6253\u5370\u5168\u90e8\u65b9\u6cd5\u7b7e\u540d\u3001Light \u5168\u90e8\u7279\u5f81\u4f4d + \u81ea\u52a8\u5339\u914d get \u8bfb\u503c\u3001getAllStatus/getFeatureList
import io, os, re, sys

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
GRA = os.path.join(ROOT, "app/build.gradle")
if not os.path.exists(F):
    raise SystemExit("v77: CarProbeActivity.java missing")
s = io.open(F, encoding="utf-8").read()

if "import java.util.Arrays;" not in s:
    s = s.replace("import java.util.LinkedHashMap;", "import java.util.Arrays;\nimport java.util.LinkedHashMap;", 1)

call_anchor = "        head = h.toString();\n"
if "s.append(sigDump(dev));" not in s:
    if call_anchor not in s:
        raise SystemExit("v77: call anchor missing")
    s = s.replace(call_anchor, "        s.append(sigDump(dev));\n        s.append(fullTable(dev));\n" + call_anchor, 1)

m_anchor = "    private static String err(Throwable t) {\n"
methods = r'''    private String sigDump(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\n== 7. method signatures ==\n");
        if (d == null) {
            s.append("no device\n");
            return s.toString();
        }
        for (Method m : d.getClass().getMethods()) {
            String n = m.getName();
            if (!(n.startsWith("get") || n.startsWith("set") || n.startsWith("send")
                    || n.startsWith("request") || n.startsWith("notify") || n.startsWith("media"))) continue;
            s.append(n).append("(");
            Class<?>[] ps = m.getParameterTypes();
            for (int j = 0; j < ps.length; j++) {
                if (j > 0) s.append(", ");
                s.append(ps[j].getSimpleName());
            }
            s.append(") -> ").append(m.getReturnType().getSimpleName()).append("\n");
        }
        return s.toString();
    }

    private String fullTable(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\n== 8. Light fields + autoGet ==\n");
        try {
            Class<?> fc = Class.forName("android.hardware.bydauto.BYDAutoFeatureIds$Light");
            int n = 0;
            for (Field f : fc.getFields()) {
                if (f.getType() != int.class) continue;
                n++;
                int v;
                try {
                    v = f.getInt(null);
                } catch (Throwable t) {
                    continue;
                }
                s.append(hex(v)).append(" ").append(f.getName())
                        .append(" = ").append(autoGet(d, v)).append("\n");
            }
            s.append("total fields ").append(n).append("\n");
        } catch (Throwable t) {
            s.append("fields ERR ").append(err(t)).append("\n");
        }
        try {
            Method gs = findM(d.getClass(), "getAllStatus", new Class[]{});
            if (gs != null) s.append("\ngetAllStatus -> ").append(String.valueOf(gs.invoke(d))).append("\n");
            else s.append("\ngetAllStatus missing\n");
            Method fl = findM(d.getClass(), "getFeatureList", new Class[]{});
            if (fl != null) s.append("getFeatureList -> ").append(Arrays.toString((int[]) fl.invoke(d))).append("\n");
            else s.append("getFeatureList missing\n");
        } catch (Throwable t) {
            s.append("allStatus ERR ").append(err(t)).append("\n");
        }
        return s.toString();
    }

    private String autoGet(Object d, int fid) {
        if (d == null) return "no-dev";
        for (Method m : d.getClass().getMethods()) {
            String n = m.getName();
            if (!n.startsWith("get") || n.equals("getClass")) continue;
            Class<?> rt = m.getReturnType();
            if (rt != int.class && rt != long.class && rt != String.class) continue;
            Class<?>[] ps = m.getParameterTypes();
            if (ps.length == 0 || ps[0] != int.class) continue;
            Object[] args = fill(ps, fid, 0);
            if (args == null) continue;
            try {
                return String.valueOf(m.invoke(d, args)) + " [" + n + "]";
            } catch (Throwable t) {
                // keep trying
            }
        }
        return "no-match";
    }

    private static Object[] fill(Class<?>[] ps, int a, int b) {
        Object[] r = new Object[ps.length];
        for (int i = 0; i < ps.length; i++) {
            Class<?> p = ps[i];
            if (p == int.class) r[i] = Integer.valueOf(i == 0 ? a : b);
            else if (p == long.class) r[i] = Long.valueOf(i == 0 ? a : b);
            else if (p == boolean.class) r[i] = Boolean.FALSE;
            else if (p == int[].class) r[i] = new int[8];
            else if (p == String.class) r[i] = "";
            else return null;
        }
        return r;
    }

'''
if "private String sigDump(" not in s:
    if m_anchor not in s:
        raise SystemExit("v77: method anchor missing")
    s = s.replace(m_anchor, methods + m_anchor, 1)

s = s.replace(" v76", " v77").replace("v76 \\u8f66\\u8f86", "v77 \\u8f66\\u8f86")

io.open(F, "w", encoding="utf-8").write(s)

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 50", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "6.0"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v77 -> 50 / 6.0 (deep probe)")
