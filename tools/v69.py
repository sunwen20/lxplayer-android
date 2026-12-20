# -*- coding: utf-8 -*-
"""v69: 音效二级菜单（选择音效弹窗 + 详细调节页）预设按钮选中态凸显；点选后不关闭弹窗，可直接看到高亮。版本 5.2。"""
F = "app/src/main/java/com/local/lxplayer/MainActivity.java"
G = "app/build.gradle"

s = open(F, encoding="utf-8").read()

# ---------- 1. 成员字段 ----------
a = "    private Equalizer eq;\n"
assert a in s
s = s.replace(a, a + "    private List<Button> eqDlgBtns = new ArrayList<>();\n", 1)

# ---------- 2. 选中态样式工具（插在 row() 前） ----------
anchor = "    private LinearLayout row() {"
assert anchor in s
HELPER = '''    /** v69：音效预设按钮选中态——粉紫渐变白字加粗，未选中暗底灰字。 */
    private void paintEqBtn(Button b, boolean on) {
        GradientDrawable g = new GradientDrawable();
        g.setCornerRadius(dp(14));
        if (on) {
            g.setOrientation(GradientDrawable.Orientation.TL_BR);
            g.setColors(new int[]{0xFFFF5A70, 0xFFB23BFF});
            b.setTextColor(Color.WHITE);
            b.setTypeface(Typeface.DEFAULT_BOLD);
            b.setElevation(dp(10));
        } else {
            g.setColor(0xC21A2038);
            g.setStroke(dp(1), 0x2EFFFFFF);
            b.setTextColor(0xFF98A1BC);
            b.setTypeface(Typeface.DEFAULT);
            b.setElevation(dp(3));
        }
        b.setBackground(g);
    }

    private void refreshEqGrid(List<Button> bs) {
        if (bs == null) return;
        int k = presetIndex();
        for (int i = 0; i < bs.size(); i++) paintEqBtn(bs.get(i), i == k);
    }

'''
s = s.replace(anchor, HELPER + anchor, 1)

# ---------- 3. 选择音效弹窗：保留弹窗、记录按钮、选中高亮 ----------
old1 = '''        for (int r = 0; r < 3; r++) {
            LinearLayout ps = row();
            for (int c = 0; c < 4; c++) {
                int i = r * 4 + c;
                if (i >= NAMES.length) {
                    ps.addView(new View(this), lp1());
                    continue;
                }
                final float[] pr = PVALS[i];
                final String nm = NAMES[i];
                ps.addView(btn(nm, new View.OnClickListener() {
                    public void onClick(View v) {
                        applyPreset(pr, nm);
                        d.dismiss();
                    }
                }), lp1());
            }
            root.addView(ps);
        }'''
new1 = '''        final List<Button> eqBtns = new ArrayList<>();
        for (int r = 0; r < 3; r++) {
            LinearLayout ps = row();
            for (int c = 0; c < 4; c++) {
                int i = r * 4 + c;
                if (i >= NAMES.length) {
                    ps.addView(new View(this), lp1());
                    continue;
                }
                final float[] pr = PVALS[i];
                final String nm = NAMES[i];
                Button eb = btn(nm, new View.OnClickListener() {
                    public void onClick(View v) {
                        applyPreset(pr, nm);
                        refreshEqGrid(eqBtns);
                    }
                });
                eqBtns.add(eb);
                ps.addView(eb, lp1());
            }
            root.addView(ps);
        }
        refreshEqGrid(eqBtns);'''
assert old1 in s, "anchor eqPicker"
s = s.replace(old1, new1, 1)

# ---------- 4. 详细调节页：记录按钮、选中高亮 ----------
old2 = '''        for (int r = 0; r < 3; r++) {
            LinearLayout ps = row();
            for (int c = 0; c < 4; c++) {
                final int i = r * 4 + c;
                if (i >= NAMES.length) {
                    ps.addView(new View(this), lp1());
                    continue;
                }
                final float[] pr = PVALS[i];
                final String nm = NAMES[i];
                Button pb = btn(nm, new View.OnClickListener() {
                    public void onClick(View v) { applyPreset(pr, nm); }
                });
                pb.setTextSize(ts(14));
                ps.addView(pb, new LinearLayout.LayoutParams(0, dp(52), 1f));
            }
            box.addView(ps);
        }'''
new2 = '''        eqDlgBtns = new ArrayList<>();
        for (int r = 0; r < 3; r++) {
            LinearLayout ps = row();
            for (int c = 0; c < 4; c++) {
                final int i = r * 4 + c;
                if (i >= NAMES.length) {
                    ps.addView(new View(this), lp1());
                    continue;
                }
                final float[] pr = PVALS[i];
                final String nm = NAMES[i];
                Button pb = btn(nm, new View.OnClickListener() {
                    public void onClick(View v) {
                        applyPreset(pr, nm);
                        refreshEqGrid(eqDlgBtns);
                    }
                });
                pb.setTextSize(ts(14));
                eqDlgBtns.add(pb);
                ps.addView(pb, new LinearLayout.LayoutParams(0, dp(52), 1f));
            }
            box.addView(ps);
        }
        refreshEqGrid(eqDlgBtns);'''
assert old2 in s, "anchor eqDetail"
s = s.replace(old2, new2, 1)

# ---------- 5. 拖动 EQ 滑条变“自定义”后清除预设高亮 ----------
old3 = '''                        presetName = "\\u81ea\\u5b9a\\u4e49";
                        saveEqPref();'''
new3 = '''                        presetName = "\\u81ea\\u5b9a\\u4e49";
                        refreshEqGrid(eqDlgBtns);
                        saveEqPref();'''
assert old3 in s, "anchor slider"
s = s.replace(old3, new3, 1)

open(F, "w", encoding="utf-8").write(s)

# ---------- 6. 版本 ----------
g = open(G, encoding="utf-8").read()
assert "versionCode 41" in g and "// v68" in g
g = g.replace("        versionCode 41", "        versionCode 42")
g = g.replace('        versionName "5.1" // v68', '        versionName "5.2" // v69')
open(G, "w", encoding="utf-8").write(g)
print("v69 patched ok")
