package com.local.lxplayer;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Typeface;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * v76 \u8f66\u8f86\u706f\u5149\u63a2\u6d4b\u9875\u3002
 * \u53ea\u7528\u53cd\u5c04\u8bbf\u95ee android.hardware.bydauto.*\uff0c\u7f16\u8bd1\u671f\u4e0d\u4f9d\u8d56\u6bd4\u4e9a\u8fea SDK\u3002
 * \u8bbe\u8ba1\u539f\u5219\uff1a\u53ea\u8bfb\u4e3a\u4e3b\uff1b\u5199\u5165\u5fc5\u987b\u7528\u6237\u70b9\u300c\u5199\u5165\u6d4b\u8bd5\u300d\uff0c\u4e14\u53ea\u78b0\u6c1b\u56f4\u706f\uff0c\u5199\u5b8c\u7acb\u523b\u8bfb\u56de\u3002
 */
public class CarProbeActivity extends Activity {

    private final Handler ui = new Handler(Looper.getMainLooper());
    private TextView out;
    private String report = "";
    private String head = "";
    private final Map<String, Integer> fids = new LinkedHashMap<String, Integer>();
    private Object dev;

    protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xFF0E1018);
        int p = dp(10);
        root.setPadding(p, p, p, p);

        TextView title = new TextView(this);
        title.setText("\u8f66\u8f86\u706f\u5149\u63a2\u6d4b v76");
        title.setTextColor(0xFFE9EDF9);
        title.setTextSize(16);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(title);

        TextView sub = new TextView(this);
        sub.setText("\u5148\u8dd1\u201c\u91cd\u65b0\u63a2\u6d4b\u201d\uff0c\u628a\u7ed3\u679c\u62cd\u7ed9\u6211\uff1b\u60f3\u8bd5\u5199\u518d\u70b9\u201c\u5199\u5165\u6d4b\u8bd5\u201d");
        sub.setTextColor(0xFF7D8AA5);
        sub.setTextSize(10);
        root.addView(sub);

        ScrollView sv = new ScrollView(this);
        out = new TextView(this);
        out.setTextColor(0xFFB9C2D8);
        out.setTextSize(10);
        out.setTypeface(Typeface.MONOSPACE);
        out.setTextIsSelectable(true);
        sv.addView(out);
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f);
        root.addView(sv, sp);

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.addView(mk("\u91cd\u65b0\u63a2\u6d4b", new View.OnClickListener() {
            public void onClick(View v) { start(); }
        }));
        bar.addView(mk("\u590d\u5236", new View.OnClickListener() {
            public void onClick(View v) { copy(); }
        }));
        bar.addView(mk("\u5199\u5165\u6d4b\u8bd5", new View.OnClickListener() {
            public void onClick(View v) { writeTest(); }
        }));
        bar.addView(mk("\u4fdd\u5b58", new View.OnClickListener() {
            public void onClick(View v) { save(); }
        }));
        root.addView(bar);

        setContentView(root);
        start();
    }

    private Button mk(String t, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setTextSize(11);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        b.setLayoutParams(lp);
        return b;
    }

    private int dp(int x) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, x,
                getResources().getDisplayMetrics());
    }

    // ---------------- \u63a2\u6d4b ----------------

    private void start() {
        out.setText("\u63a2\u6d4b\u4e2d\u2026");
        new Thread(new Runnable() {
            public void run() {
                final String r;
                try {
                    r = probe();
                } catch (Throwable t) {
                    r = "\u63a2\u6d4b\u5f02\u5e38: " + t;
                }
                ui.post(new Runnable() {
                    public void run() {
                        report = r;
                        out.setText(head + "\n" + r);
                    }
                });
            }
        }).start();
    }

    private String probe() {
        fids.clear();
        StringBuilder s = new StringBuilder();
        StringBuilder h = new StringBuilder();
        h.append("\u8bbe\u5907 ").append(Build.MANUFACTURER).append(" ").append(Build.MODEL)
                .append(" / Android ").append(Build.VERSION.RELEASE)
                .append(" (API ").append(Build.VERSION.SDK_INT).append(")\n");

        s.append("\n== 1. \u7cfb\u7edf\u5c5e\u6027 ==\n");
        for (String k : new String[]{"EXIST_ATMOSPHERE_LIGHT", "EXIST_MULTICOLOR_LIGHT",
                "EXIST_READING_LIGHT", "EXIST_FOOT_LIGHT", "EXIST_AMBIENT_LIGHT"}) {
            s.append(k).append(" = ").append(prop(k)).append("\n");
        }

        s.append("\n== 2. BYD \u6846\u67b6\u7c7b ==\n");
        String[] cls = {
                "android.hardware.bydauto.BYDAutoManager",
                "android.hardware.bydauto.AbsBYDAutoDevice",
                "android.hardware.bydauto.light.BYDAutoLightDevice",
                "android.hardware.bydauto.light.AbsBYDAutoLightListener",
                "android.hardware.bydauto.BYDAutoFeatureIds",
                "android.hardware.bydauto.BYDAutoFeatureIds$Light"
        };
        for (String cn : cls) {
            try {
                Class<?> c = Class.forName(cn);
                s.append("\u2713 ").append(cn).append("  m=")
                        .append(c.getMethods().length).append(" f=")
                        .append(c.getFields().length).append("\n");
            } catch (Throwable t) {
                s.append("\u2717 ").append(cn).append("  ").append(err(t)).append("\n");
            }
        }

        s.append("\n== 3. \u8bbe\u5907\u5b9e\u4f8b ==\n");
        dev = lightDevice(s);
        if (dev != null) {
            s.append("dev class = ").append(dev.getClass().getName()).append("\n");
            Method[] ms = dev.getClass().getMethods();
            StringBuilder names = new StringBuilder();
            for (Method m : ms) {
                String n = m.getName();
                if (n.startsWith("get") || n.startsWith("set")) {
                    names.append(n).append("(").append(m.getParameterTypes().length).append(") ");
                }
            }
            s.append("methods: ").append(names.toString().trim()).append("\n");
        } else {
            s.append("\u672a\u53d6\u5230\u8f66\u706f\u8bbe\u5907\u5b9e\u4f8b\n");
        }

        s.append("\n== 4. \u7279\u5f81\u4f4d\u8868 (Light) ==\n");
        int total = 0, live = 0;
        try {
            Class<?> fc = Class.forName("android.hardware.bydauto.BYDAutoFeatureIds$Light");
            List<String> keys = new ArrayList<String>();
            for (Field f : fc.getFields()) {
                if (f.getType() != int.class) continue;
                total++;
                int v;
                try { v = f.getInt(null); } catch (Throwable t) { continue; }
                if (v == 0) continue;
                live++;
                fids.put(f.getName(), Integer.valueOf(v));
                String up = f.getName().toUpperCase();
                if (up.contains("ATMOSPHERE") || up.contains("AMBIENT") || up.contains("RHYTHM")
                        || up.contains("ATOM") || up.contains("FOOT") || up.contains("MULTICOLOR")) {
                    keys.add(f.getName());
                }
            }
            s.append("\u5b57\u6bb5 ").append(total).append(" \u4e2a\uff0c\u975e\u96f6 ")
                    .append(live).append(" \u4e2a\n");
            if (live == 0) {
                s.append("\u5b57\u6bb5\u503c\u5168\u4e3a 0\uff08\u6b64\u56fa\u4ef6\u88ab\u6df7\u6dc6/\u672a\u5bfc\u51fa\u771f\u5b9e id\uff09\n");
            }
            for (String k : keys) {
                int v = fids.get(k).intValue();
                s.append(hex(v)).append("  ").append(k).append("  ").append(readFid(dev, v)).append("\n");
            }
        } catch (Throwable t) {
            s.append("\u7279\u5f81\u4f4d\u7c7b\u4e0d\u53ef\u7528: ").append(err(t)).append("\n");
        }

        s.append("\n== 5. \u5df2\u77e5\u539f\u59cb FID \u8bfb\u53d6 ==\n");
        s.append(hex(0x0780A040) + "  LIGHT_ATOM_ATMOSPHERE_LIGHT_SWITCH  " + readFid(dev, 0x0780A040) + "\n");
        s.append(hex(0x38A00008) + "  LIGHT_SIDE (\u5bf9\u7167\u7528)            " + readFid(dev, 0x38A00008) + "\n");
        s.append(hex(0x3AC00024) + "  DRL_AUTO_STATE (\u5bf9\u7167\u7528)        " + readFid(dev, 0x3AC00024) + "\n");

        s.append("\n== 6. \u5199\u5165\u80fd\u529b ==\n");
        s.append(dev == null ? "\u65e0\u8bbe\u5907\uff0c\u65e0\u6cd5\u5199\n"
                : "\u5df2\u5c31\u7eea\uff1a\u70b9\u4e0b\u65b9\u300c\u5199\u5165\u6d4b\u8bd5\u300d\u53ea\u8bd5\u6c1b\u56f4\u706f\u5f00\u5173\n");

        head = h.toString();
        return s.toString();
    }

    private String prop(String k) {
        try {
            Class<?> c = Class.forName("android.os.SystemProperties");
            Method m = c.getMethod("get", String.class);
            Object r = m.invoke(null, k);
            String v = r == null ? "" : r.toString();
            return v.length() == 0 ? "(\u7a7a)" : v;
        } catch (Throwable t) {
            return "? " + err(t);
        }
    }

    private Object lightDevice(StringBuilder s) {
        try {
            Class<?> mc = Class.forName("android.hardware.bydauto.BYDAutoManager");
            Method gi = findM(mc, "getInstance", new Class[]{Context.class});
            Object mgr = gi == null ? null : gi.invoke(null, this);
            s.append("BYDAutoManager.getInstance: ").append(mgr == null ? "null" : "ok").append("\n");
            if (mgr != null) {
                for (Method m : mc.getMethods()) {
                    if (m.getParameterTypes().length != 0) continue;
                    String rn = m.getReturnType() == null ? "" : m.getReturnType().getName();
                    if (rn.toLowerCase().indexOf("light") < 0
                            && m.getName().toLowerCase().indexOf("light") < 0) continue;
                    try {
                        Object o = m.invoke(mgr);
                        if (o != null) {
                            s.append("\u53d6\u6d4b\u8bd5\u6210\u529f: ").append(m.getName()).append("() -> ")
                                    .append(rn).append("\n");
                            return o;
                        }
                    } catch (Throwable t) {
                        s.append("  ").append(m.getName()).append("() ").append(err(t)).append("\n");
                    }
                }
                for (Method m : mc.getMethods()) {
                    Class<?>[] ps = m.getParameterTypes();
                    if (ps.length != 1 || ps[0] != int.class) continue;
                    try {
                        Object o = m.invoke(mgr, Integer.valueOf(1004));
                        if (o != null) {
                            s.append("\u53d6\u6d4b\u8bd5\u6210\u529f: ").append(m.getName()).append("(1004) -> ")
                                    .append(o.getClass().getName()).append("\n");
                            return o;
                        }
                    } catch (Throwable t) {
                        s.append("  ").append(m.getName()).append("(1004) ").append(err(t)).append("\n");
                    }
                }
            }
        } catch (Throwable t) {
            s.append("BYDAutoManager \u4e0d\u53ef\u7528: ").append(err(t)).append("\n");
        }
        try {
            Class<?> dc = Class.forName("android.hardware.bydauto.light.BYDAutoLightDevice");
            Method gi = findM(dc, "getInstance", new Class[]{Context.class});
            if (gi != null) {
                Object o = gi.invoke(null, this);
                s.append("BYDAutoLightDevice.getInstance: ").append(o == null ? "null" : "ok").append("\n");
                return o;
            }
            s.append("BYDAutoLightDevice.getInstance \u4e0d\u5b58\u5728\n");
        } catch (Throwable t) {
            s.append("BYDAutoLightDevice \u4e0d\u53ef\u7528: ").append(err(t)).append("\n");
        }
        return null;
    }

    private String readFid(Object d, int id) {
        if (d == null) return "\u65e0\u8bbe\u5907";
        String[] nn = {"getInt", "get", "getValue", "getIntValue"};
        for (int i = 0; i < nn.length; i++) {
            Method m = findM(d.getClass(), nn[i], new Class[]{int.class});
            if (m == null) continue;
            try {
                return String.valueOf(m.invoke(d, Integer.valueOf(id)));
            } catch (Throwable t) {
                return "ERR " + err(t);
            }
        }
        for (int i = 0; i < nn.length; i++) {
            Method m = findM(d.getClass(), nn[i], new Class[]{int.class, int.class});
            if (m == null) continue;
            try {
                return String.valueOf(m.invoke(d, Integer.valueOf(1004), Integer.valueOf(id)));
            } catch (Throwable t) {
                return "ERR " + err(t);
            }
        }
        return "\u65e0 get \u65b9\u6cd5";
    }

    private String writeFid(Object d, int id, int val) {
        if (d == null) return "\u65e0\u8bbe\u5907";
        String[] nn = {"set", "setInt", "setValue"};
        for (int i = 0; i < nn.length; i++) {
            Method m = findM(d.getClass(), nn[i], new Class[]{int.class, int.class});
            if (m == null) continue;
            try {
                return String.valueOf(m.invoke(d, Integer.valueOf(id), Integer.valueOf(val)));
            } catch (Throwable t) {
                return "ERR " + err(t);
            }
        }
        for (int i = 0; i < nn.length; i++) {
            Method m = findM(d.getClass(), nn[i], new Class[]{int.class, int.class, int.class});
            if (m == null) continue;
            try {
                return String.valueOf(m.invoke(d, Integer.valueOf(1004),
                        Integer.valueOf(id), Integer.valueOf(val)));
            } catch (Throwable t) {
                return "ERR " + err(t);
            }
        }
        return "\u65e0 set \u65b9\u6cd5";
    }

    private void writeTest() {
        if (dev == null) {
            Toast.makeText(this, "\u5f02\u5e38\uff1a\u5c1a\u672a\u53d6\u5230\u8f66\u706f\u8bbe\u5907\uff0c\u5148\u70b9\u91cd\u65b0\u63a2\u6d4b",
                    Toast.LENGTH_SHORT).show();
            return;
        }
        List<String> targets = new ArrayList<String>();
        for (String k : fids.keySet()) {
            String up = k.toUpperCase();
            if (up.contains("MUSIC_RHYTHM_SWITCH_SET")
                    || up.contains("ATMOSPHERE_MAIN_SWITCH_SET")
                    || up.contains("ATMOSPHERE_LIGHT_MAIN_SWITCH")
                    || up.equals("LIGHT_ATOM_ATMOSPHERE_LIGHT_SWITCH_SET")) {
                targets.add(k);
            }
        }
        StringBuilder s = new StringBuilder(report);
        s.append("\n\n== 7. \u5199\u5165\u6d4b\u8bd5\uff08\u4ec5\u6c1b\u56f4\u706f\u5f00\u5173\uff09==\n");
        if (targets.isEmpty()) {
            s.append("\u7279\u5f81\u4f4d\u8868\u91cc\u6ca1\u627e\u5230\u6c1b\u56f4\u706f\u5f00\u5173\u9879\uff0c\u6539\u7528\u56fa\u5b9a id 0x0780A040 \u8bd5\u4e00\u6b21\n");
            int id = 0x0780A040;
            String before = readFid(dev, id);
            String w = writeFid(dev, id, 1);
            s.append(hex(id)).append("  set(1) -> ").append(w)
                    .append("  readback ").append(readFid(dev, id)).append("  (before ").append(before).append(")\n");
            s.append("set(0) -> ").append(writeFid(dev, id, 0))
                    .append("  readback ").append(readFid(dev, id)).append("\n");
        } else {
            for (String k : targets) {
                int id = fids.get(k).intValue();
                String before = readFid(dev, id);
                s.append("\n[ ").append(k).append(" ").append(hex(id)).append(" ]\n");
                s.append("  before  ").append(before).append("\n");
                s.append("  set(1)  ").append(writeFid(dev, id, 1)).append("\n");
                s.append("  readback").append(readFid(dev, id)).append("\n");
                s.append("  set(0)  ").append(writeFid(dev, id, 0)).append("\n");
                s.append("  readback").append(readFid(dev, id)).append("\n");
            }
        }
        report = s.toString();
        out.setText(report);
        Toast.makeText(this, "\u5199\u5165\u6d4b\u8bd5\u5b8c\u6210\uff0c\u770b\u7ed3\u679c\u533a", Toast.LENGTH_SHORT).show();
    }

    private void copy() {
        try {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            cm.setPrimaryClip(ClipData.newPlainText("car-probe", head + "\n" + report));
            Toast.makeText(this, "\u5df2\u590d\u5236", Toast.LENGTH_SHORT).show();
        } catch (Throwable t) {
            Toast.makeText(this, "\u590d\u5236\u5931\u8d25: " + err(t), Toast.LENGTH_SHORT).show();
        }
    }

    private void save() {
        try {
            File dir = getExternalFilesDir(null);
            if (dir == null) dir = getFilesDir();
            File f = new File(dir, "car-probe.txt");
            FileOutputStream fo = new FileOutputStream(f, false);
            fo.write((head + "\n" + report).getBytes("UTF-8"));
            fo.close();
            Toast.makeText(this, "\u5df2\u4fdd\u5b58 " + f.getAbsolutePath(), Toast.LENGTH_LONG).show();
        } catch (Throwable t) {
            Toast.makeText(this, "\u4fdd\u5b58\u5931\u8d25: " + err(t), Toast.LENGTH_SHORT).show();
        }
    }

    private static Method findM(Class<?> c, String name, Class<?>[] ps) {
        Method[] ms = c.getMethods();
        for (int i = 0; i < ms.length; i++) {
            Method m = ms[i];
            if (!m.getName().equals(name)) continue;
            Class<?>[] q = m.getParameterTypes();
            if (q.length != ps.length) continue;
            boolean ok = true;
            for (int j = 0; j < q.length; j++) {
                if (q[j] != ps[j]) { ok = false; break; }
            }
            if (ok) return m;
        }
        return null;
    }

    private static String hex(int v) {
        String s = Integer.toHexString(v).toUpperCase();
        while (s.length() < 8) s = "0" + s;
        return "0x" + s;
    }

    private static String err(Throwable t) {
        Throwable c = t.getCause() == null ? t : t.getCause();
        String n = c.getClass().getSimpleName();
        String m = c.getMessage();
        if (m == null) m = "";
        if (m.length() > 90) m = m.substring(0, 90);
        return n + " " + m;
    }
}
