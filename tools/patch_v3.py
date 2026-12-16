# -*- coding: utf-8 -*-
# v3 补丁：主页歌词点击进歌词页 / 无音源直连 / 音源管理（查看・切换・导入）
import io
import sys

E = 'app/src/main/java/com/local/lxplayer/LxEngine.java'
M = 'app/src/main/java/com/local/lxplayer/MainActivity.java'


def rep(s, old, new, tag):
    if old not in s:
        raise SystemExit('marker missing: ' + tag)
    return s.replace(old, new, 1)


# ---------- 1. LxEngine：暴露无源直连 ----------
e = io.open(E, encoding='utf-8').read()
if 'public static String direct(' in e:
    print('LxEngine already patched')
else:
    marker = '    private static String levelOf(String quality) {'
    add = r'''    /** \u4e0d\u52a0\u8f7d\u97f3\u6e90\u811a\u672c\uff0c\u76f4\u63a5\u62fc\u9177\u6211\u76f4\u8fde\u5730\u5740\u3002 */
    public static String direct(String source, String songmid, String quality) {
        if (songmid == null || songmid.length() == 0) return null;
        JSONObject o = new JSONObject();
        try {
            o.put("songmid", songmid);
            o.put("source", source == null ? "" : source);
        } catch (Exception ignored) {
        }
        try {
            return tryDirect(source, o.toString(), quality);
        } catch (Throwable t) {
            return null;
        }
    }

'''
    e = rep(e, marker, add + marker, 'levelOf')
    io.open(E, 'w', encoding='utf-8').write(e)
    print('LxEngine patched')

# ---------- 2. MainActivity ----------
m = io.open(M, encoding='utf-8').read()

if 'LyricsActivity.class' in m:
    print('MainActivity already patched')
    sys.exit(0)

# 2.1 无音源时先试直连
old_resolve = '''    private String resolve(Track t) throws Exception {
        LxEngine e = engine();'''
new_resolve = r'''    private String resolve(Track t) throws Exception {
        String sp = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        if (sp == null || !new File(sp).exists()) {
            String d = LxEngine.direct(t.source, t.songmid, quality);
            if (d != null) {
                return d;
            }
            throw new Exception("\u6ca1\u5bfc\u5165\u97f3\u6e90\uff1a\u53ea\u6709\u9177\u6211\u7684\u6b4c\u80fd\u514d\u6e90\u76f4\u8fde");
        }
        LxEngine e = engine();'''
m = rep(m, old_resolve, new_resolve, 'resolve')

# 2.2 点歌词条进大字歌词页
old_lv = '        root.addView(lyricView);'
new_lv = r'''        root.addView(lyricView);
        lyricView.setText("\u70b9\u6b64\u770b\u5927\u5b57\u6b4c\u8bcd");
        lyricView.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                if (nowTrack() == null) {
                    toast("\u5148\u70b9\u4e00\u9996\u6b4c");
                    return;
                }
                try {
                    startActivity(new Intent(MainActivity.this, LyricsActivity.class));
                } catch (Exception ignored) {
                }
            }
        });'''
m = rep(m, old_lv, new_lv, 'lyricView')

# 2.3 导入音源按钮 -> 音源管理
old_btn = '''        row1.addView(btn("\u5bfc\u5165\u97f3\u6e90", new View.OnClickListener() {
            public void onClick(View v) { pickFile(REQ_SRC); }
        }), lp1());'''
new_btn = '''        row1.addView(btn("\u97f3\u6e90\u7ba1\u7406", new View.OnClickListener() {
            public void onClick(View v) { showSources(); }
        }), lp1());'''
m = rep(m, old_btn, new_btn, 'importBtn')

# 2.4 插入音源管理相关方法
old_eq = '    private void showEq() {'
add_src = r'''    /** \u67e5\u770b / \u5207\u6362 / \u5bfc\u5165\u97f3\u6e90\u3002 */
    private void showSources() {
        final Dialog d = new Dialog(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(18, 20, 34));
        root.setPadding(dp(14), dp(12), dp(14), dp(12));

        TextView t = new TextView(this);
        t.setText("\u97f3\u6e90\u7ba1\u7406");
        t.setTextColor(Color.rgb(235, 240, 255));
        t.setTextSize(17);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(t);

        TextView tip = new TextView(this);
        tip.setText("\u70b9\u4e00\u4e2a\u5373\u5207\u6362\uff1b\u6ca1\u97f3\u6e90\u4e5f\u80fd\u64ad\u9177\u6211\u7684\u6b4c");
        tip.setTextColor(Color.rgb(150, 160, 190));
        tip.setTextSize(12);
        tip.setPadding(0, dp(6), 0, dp(8));
        root.addView(tip);

        String curSrc = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        File dir = new File(getFilesDir(), "sources");
        File[] fs = dir.listFiles();
        if (fs == null) fs = new File[0];
        Arrays.sort(fs, new Comparator<File>() {
            public int compare(File a, File b) { return a.getName().compareToIgnoreCase(b.getName()); }
        });

        ScrollView sv = new ScrollView(this);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(280)));

        if (fs.length == 0) {
            TextView e = new TextView(this);
            e.setText("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\u3002\u73b0\u5728\u53ef\u4ee5\u5148\u7528\u9177\u6211\u76f4\u8fde\u542c\u6b4c\u3002");
            e.setTextColor(Color.rgb(180, 190, 215));
            e.setTextSize(13);
            e.setPadding(0, dp(10), 0, dp(10));
            box.addView(e);
        }
        for (final File f : fs) {
            boolean on = curSrc != null && curSrc.equals(f.getAbsolutePath());
            Button b = btn((on ? "\u2714  " : "") + f.getName() + "    " + (f.length() / 1024) + " KB", new View.OnClickListener() {
                public void onClick(View v) {
                    useSource(f);
                    d.dismiss();
                }
            });
            b.setTextSize(14);
            b.setGravity(Gravity.LEFT | Gravity.CENTER_VERTICAL);
            box.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48)));
        }

        LinearLayout rowA = row();
        rowA.addView(btn("\u5bfc\u5165\u65b0\u97f3\u6e90", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_SRC);
            }
        }), lp1());
        rowA.addView(btn("\u7528\u514d\u6e90\u76f4\u8fde", new View.OnClickListener() {
            public void onClick(View v) {
                clearSource();
                d.dismiss();
            }
        }), lp1());
        root.addView(rowA);

        root.addView(btn("\u5173\u95ed", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }), new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)));

        d.setContentView(root);
        try {
            d.getWindow().setBackgroundDrawableResource(android.R.color.transparent);
            d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        } catch (Exception ignored) {
        }
        d.show();
    }

    private void useSource(File f) {
        try {
            if (engine != null) {
                engine.close();
                engine = null;
            }
        } catch (Exception ignored) {
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("src", f.getAbsolutePath()).apply();
        engineName = f.getName();
        updateStatus();
        toast("\u5df2\u5207\u6362\u97f3\u6e90\uff1a" + f.getName());
    }

    private void clearSource() {
        try {
            if (engine != null) {
                engine.close();
                engine = null;
            }
        } catch (Exception ignored) {
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove("src").apply();
        engineName = "\u65e0\u97f3\u6e90\uff08\u9177\u6211\u76f4\u8fde\uff09";
        updateStatus();
        toast("\u5df2\u5207\u5230\u514d\u6e90\u76f4\u8fde");
    }

'''
m = rep(m, old_eq, add_src + old_eq, 'showEq')

# 2.5 默认音源名改成无源直连
m = rep(m, '    private String engineName = "\\u672a\\u5bfc\\u5165\\u97f3\\u6e90";',
        '    private String engineName = "\\u65e0\\u97f3\\u6e90\\uff08\\u9177\\u6211\\u76f4\\u8fde\\uff09";', 'engineName')

io.open(M, 'w', encoding='utf-8').write(m)
print('MainActivity patched')
