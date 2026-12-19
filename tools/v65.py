# -*- coding: utf-8 -*-
"""v65: 主页三个模式键（今日新歌/本地歌曲/设置）选中态凸显；歌词三色三个目标键选中态凸显。版本 4.8。"""
F = "app/src/main/java/com/local/lxplayer/MainActivity.java"
GRADLE = "app/build.gradle"

s = open(F, encoding="utf-8").read()

# ---------- 1. 字段 ----------
a = '    private String viewMode = "local"; // local | online | search'
if a not in s:
    raise SystemExit("anchor fail [viewMode]")
s = s.replace(a, a + "\n    private Button tabNew, tabLocal, tabSet;\n    private int tabSel = 1;", 1)

# ---------- 2. 三个模式键存引用 ----------
old = r'''        row2b.addView(btn("\ud83d\udd25  \u4eca\u65e5\u65b0\u6b4c\uff08\u8054\u7f51\uff09", new View.OnClickListener() {
            public void onClick(View v) { loadNewSongs(); }
        }), lp1());
        row2b.addView(btn("\ud83c\udfb5  \u672c\u5730\u6b4c\u66f2", new View.OnClickListener() {
            public void onClick(View v) { showLocal(); }
        }), lp1());
        row2b.addView(btn("\u2699  \u8bbe\u7f6e", new View.OnClickListener() {
            public void onClick(View v) { showSettings(); }
        }), lp1());'''
new = r'''        tabNew = btn("\ud83d\udd25  \u4eca\u65e5\u65b0\u6b4c\uff08\u8054\u7f51\uff09", new View.OnClickListener() {
            public void onClick(View v) { loadNewSongs(); }
        });
        row2b.addView(tabNew, lp1());
        tabLocal = btn("\ud83c\udfb5  \u672c\u5730\u6b4c\u66f2", new View.OnClickListener() {
            public void onClick(View v) { showLocal(); }
        });
        row2b.addView(tabLocal, lp1());
        tabSet = btn("\u2699  \u8bbe\u7f6e", new View.OnClickListener() {
            public void onClick(View v) { showSettings(); }
        });
        row2b.addView(tabSet, lp1());'''
if old not in s:
    raise SystemExit("anchor fail [tabs]")
s = s.replace(old, new)

# ---------- 3. refresh 里同步选中态 ----------
a = '''        adapter.notifyDataSetChanged();
    }

    private void updateStatus() {'''
if a not in s:
    raise SystemExit("anchor fail [refresh]")
s = s.replace(a, '''        adapter.notifyDataSetChanged();
        tabSel = "online".equals(viewMode) ? 0 : 1;
        paintTabs();
    }

    private void updateStatus() {''')

# ---------- 4. paintTabs ----------
CODE = r'''    /** v65：三个模式键谁被选中，谁就是粉紫渐变+白字加粗，其余是暗底灰字。 */
    private void paintTabs() {
        Button[] bs = {tabNew, tabLocal, tabSet};
        for (int i = 0; i < 3; i++) {
            Button b = bs[i];
            if (b == null) continue;
            GradientDrawable g = new GradientDrawable();
            g.setCornerRadius(dp(14));
            if (i == tabSel) {
                g.setOrientation(GradientDrawable.Orientation.TL_BR);
                g.setColors(new int[]{0xFFFF5A70, 0xFFB23BFF});
                b.setTextColor(Color.WHITE);
                b.setTypeface(Typeface.DEFAULT_BOLD);
                b.setElevation(dp(11));
            } else {
                g.setColor(0xC21A2038);
                g.setStroke(dp(1), 0x2EFFFFFF);
                b.setTextColor(0xFF98A1BC);
                b.setTypeface(Typeface.DEFAULT);
                b.setElevation(dp(3));
            }
            b.setBackground(g);
        }
    }

'''
anchor = "    private LinearLayout row() {"
if anchor not in s:
    raise SystemExit("anchor fail [row]")
s = s.replace(anchor, CODE + anchor, 1)

# ---------- 5. 设置弹窗打开时高亮设置键 ----------
a = '''    private void showSettings() {
        final Dialog d = new Dialog(this);'''
if a not in s:
    raise SystemExit("anchor fail [showSettings]")
s = s.replace(a, '''    private void showSettings() {
        final Dialog d = new Dialog(this);
        tabSel = 2;
        paintTabs();
        d.setOnDismissListener(new DialogInterface.OnDismissListener() {
            public void onDismiss(DialogInterface x) {
                tabSel = "online".equals(viewMode) ? 0 : 1;
                paintTabs();
            }
        });''', 1)

# ---------- 6. 歌词三色三个目标键选中态 ----------
old = "                for (int k = 0; k < 3; k++) tbtns[k].setAlpha(k == sel[0] ? 1f : 0.45f);"
if old not in s:
    raise SystemExit("anchor fail [tbtns]")
new = r'''                for (int k = 0; k < 3; k++) {
                    GradientDrawable tg = new GradientDrawable();
                    tg.setCornerRadius(dp(12));
                    if (k == sel[0]) {
                        tg.setOrientation(GradientDrawable.Orientation.TL_BR);
                        tg.setColors(new int[]{0xFFFF5A70, 0xFFB23BFF});
                        tbtns[k].setTextColor(Color.WHITE);
                        tbtns[k].setTypeface(Typeface.DEFAULT_BOLD);
                        tbtns[k].setElevation(dp(10));
                    } else {
                        tg.setColor(0xC21A2038);
                        tg.setStroke(dp(1), 0x33FFFFFF);
                        tbtns[k].setTextColor(0xFF98A1BC);
                        tbtns[k].setTypeface(Typeface.DEFAULT);
                        tbtns[k].setElevation(dp(3));
                    }
                    tbtns[k].setBackground(tg);
                    tbtns[k].setAlpha(1f);
                }'''
s = s.replace(old, new)

open(F, "w", encoding="utf-8").write(s)

# ---------- 7. 版本 ----------
g = open(GRADLE, encoding="utf-8").read()
if "versionCode 37" not in g or "// v64" not in g:
    raise SystemExit("anchor fail [version]")
g = g.replace("        versionCode 37", "        versionCode 38")
g = g.replace('        versionName "4.7" // v64', '        versionName "4.8" // v65')
open(GRADLE, "w", encoding="utf-8").write(g)
print("v65 patched ok")
