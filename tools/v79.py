#!/usr/bin/env python3
# v79: \u8bfb\u901a BYDAutoEventValue \u901a\u9053 + \u5f8b\u52a8\u8bd5\u5199\u6309\u94ae
import io, os, re, sys

ROOT = os.environ.get("LXROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/CarProbeActivity.java")
GRA = os.path.join(ROOT, "app/build.gradle")
s = io.open(F, encoding="utf-8").read()

if "import java.lang.reflect.Constructor;" not in s:
    s = s.replace("import java.lang.reflect.Field;", "import java.lang.reflect.Constructor;\nimport java.lang.reflect.Field;", 1)

old_call = "        s.append(sigDump(dev));\n        s.append(fullTable(dev));\n"
if "s.append(evDump(dev));" not in s:
    if old_call not in s:
        raise SystemExit("v79: call anchor missing")
    s = s.replace(old_call, old_call + "        s.append(evDump(dev));\n", 1)

btn_anchor = "        root.addView(bar);\n"
if "rhythmTest()" not in s:
    if btn_anchor not in s:
        raise SystemExit("v79: bar anchor missing")
    s = s.replace(btn_anchor,
                  "        bar.addView(mk(\"\\u5f8b\\u52a8\\u6d4b\\u8bd5\", new View.OnClickListener() {\n"
                  "            public void onClick(View v) { rhythmTest(); }\n"
                  "        }));\n" + btn_anchor, 1)

m_anchor = "    private static String err(Throwable t) {\n"
methods = r'''    private String evDump(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\n== 9. BYDAutoEventValue ==\n");
        Class<?> ec = evClass();
        if (ec == null) {
            s.append("BYDAutoEventValue not found\n");
            return s.toString();
        }
        s.append("ctors: ");
        for (Constructor<?> c : ec.getConstructors()) {
            s.append("(");
            Class<?>[] ps = c.getParameterTypes();
            for (int i = 0; i < ps.length; i++) {
                if (i > 0) s.append(",");
                s.append(ps[i].getSimpleName());
            }
            s.append(") ");
        }
        s.append("\nfields: ");
        for (Field f : ec.getFields()) {
            s.append(f.getName()).append(":").append(f.getType().getSimpleName()).append(" ");
        }
        s.append("\nmethods: ");
        for (Method m : ec.getMethods()) {
            if (m.getDeclaringClass() == Object.class) continue;
            s.append(m.getName()).append("/").append(m.getParameterTypes().length).append(" ");
        }
        s.append("\n");
        Method g = findM(d == null ? Object.class : d.getClass(), "get",
                new Class[]{int[].class, Class.class});
        s.append("get(int[],Class): ").append(g == null ? "MISSING" : "ok").append("\n");
        int[] ids = {0x28800150, 0x4C109024, 0x12D00038, 0x4EF42044, 0x0780A040};
        for (int i = 0; i < ids.length; i++) {
            s.append(hex(ids[i])).append(" -> ").append(readEv(g, ec, ids[i], d)).append("\n");
        }
        return s.toString();
    }

    private Class<?> evClass() {
        try {
            return Class.forName("android.hardware.bydauto.BYDAutoEventValue");
        } catch (Throwable t) {
            return null;
        }
    }

    private String dumpEv(Class<?> ec, Object ev) {
        if (ec == null || ev == null) return "";
        StringBuilder s = new StringBuilder();
        for (Field f : ec.getFields()) {
            try {
                Object v = f.get(ev);
                String t;
                if (v instanceof int[]) t = Arrays.toString((int[]) v);
                else t = String.valueOf(v);
                s.append(f.getName()).append("=").append(t).append(" ");
            } catch (Throwable ignored) {
            }
        }
        return s.toString();
    }

    private String readEv(Method g, Class<?> ec, int id, Object d) {
        if (g == null) return "no-get";
        try {
            Object ev = g.invoke(d, new int[]{id}, ec);
            if (ev == null) return "null";
            return String.valueOf(ev) + " | " + dumpEv(ec, ev);
        } catch (Throwable t) {
            return "ERR " + err(t);
        }
    }

    private Object mkEv(Class<?> ec, int val) {
        if (ec == null) return null;
        try {
            Constructor<?> c = ec.getConstructor(int.class);
            return c.newInstance(Integer.valueOf(val));
        } catch (Throwable ignored) {
        }
        try {
            Constructor<?> c = ec.getConstructor(int[].class);
            return c.newInstance((Object) new int[]{val});
        } catch (Throwable ignored) {
        }
        try {
            Constructor<?> c = ec.getConstructor();
            Object o = c.newInstance();
            for (Field f : ec.getFields()) {
                if (f.getType() == int.class) {
                    f.setInt(o, val);
                    return o;
                }
            }
            for (Field f : ec.getFields()) {
                if (f.getType() == int[].class) {
                    f.set(o, new int[]{val});
                    return o;
                }
            }
            return o;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private String invSet(Method m, Object d, int id, Object ev) {
        if (m == null) return "no-set";
        try {
            return String.valueOf(m.invoke(d, new int[]{id}, ev));
        } catch (Throwable t) {
            return "ERR " + err(t);
        }
    }

    private void rhythmTest() {
        if (dev == null) {
            Toast.makeText(this, "\u5148\u70b9\u91cd\u65b0\u63a2\u6d4b", Toast.LENGTH_SHORT).show();
            return;
        }
        Toast.makeText(this, "\u6b63\u5728\u8bd5\u5199\u5f8b\u52a8\u5f00\u5173\u2026", Toast.LENGTH_SHORT).show();
        final Object d = dev;
        new Thread(new Runnable() {
            public void run() {
                final String r = rhythmRun(d);
                ui.post(new Runnable() {
                    public void run() {
                        report = report + "\n" + r;
                        out.setText(report);
                    }
                });
            }
        }).start();
    }

    private String rhythmRun(Object d) {
        StringBuilder s = new StringBuilder();
        s.append("\n== 10. RHYTHM TEST ==\n");
        Class<?> ec = evClass();
        if (ec == null) {
            s.append("no event class\n");
            return s.toString();
        }
        Method g = findM(d.getClass(), "get", new Class[]{int[].class, Class.class});
        Method st = findM(d.getClass(), "set", new Class[]{int[].class, ec});
        s.append("set(int[],EV) ").append(st == null ? "MISSING" : "ok").append("\n");
        int[] ids = {0x4C109024, 0x28800150, 0x12D00038};
        for (int i = 0; i < ids.length; i++) {
            int id = ids[i];
            s.append("[").append(hex(id)).append("]\n");
            s.append("  before ").append(readEv(g, ec, id, d)).append("\n");
            s.append("  set(1) ").append(invSet(st, d, id, mkEv(ec, 1))).append("\n");
            try {
                Thread.sleep(300);
            } catch (Throwable ignored) {
            }
            s.append("  after1 ").append(readEv(g, ec, id, d)).append("\n");
            s.append("  set(0) ").append(invSet(st, d, id, mkEv(ec, 0))).append("\n");
            try {
                Thread.sleep(300);
            } catch (Throwable ignored) {
            }
            s.append("  after0 ").append(readEv(g, ec, id, d)).append("\n");
        }
        return s.toString();
    }

'''
if "private String evDump(" not in s:
    if m_anchor not in s:
        raise SystemExit("v79: method anchor missing")
    s = s.replace(m_anchor, methods + m_anchor, 1)

s = s.replace(" v77", " v79")
io.open(F, "w", encoding="utf-8").write(s)

g = io.open(GRA, encoding="utf-8").read()
g = re.sub(r"versionCode \d+", "versionCode 52", g)
g = re.sub(r'versionName "[^"]*"', 'versionName "6.2"', g)
io.open(GRA, "w", encoding="utf-8").write(g)
print("v79 -> 52 / 6.2 (event channel + rhythm test)")
