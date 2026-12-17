package com.local.lxplayer;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/** \u5927\u5b57\u6b4c\u8bcd\u9875\uff1a\u4ece\u4e3b\u9875\u6b4c\u8bcd\u6761\u70b9\u8fdb\u6765\uff0c\u9010\u884c\u9ad8\u4eae\u5e76\u81ea\u52a8\u5c45\u4e2d\u3002 */
public class LyricsActivity extends Activity {

    private final Handler ui = new Handler(Looper.getMainLooper());
    private TextView titleV;
    private TextView timeV;
    private Button playBtn;
    private ScrollView scroll;
    private LinearLayout box;
    private final List<TextView> lines = new ArrayList<>();
    private String key = "";
    private int size = -1;
    private int hi = -1;
    private ImageView cover;
    private String coverKey = "";

    private final Runnable tick = new Runnable() {
        public void run() {
            refresh();
            ui.postDelayed(this, 200);
        }
    };

    @Override
    protected void onResume() {
        super.onResume();
        IslandService.onUiResume(this);
    }

    protected void onPause() {
        super.onPause();
        IslandService.onUiPause(getApplicationContext());
    }

    protected void onCreate(Bundle b) {
        super.onCreate(b);
        setContentView(buildUi());
        ui.post(tick);
    }

    @Override
    protected void onDestroy() {
        ui.removeCallbacks(tick);
        super.onDestroy();
    }

    private int dp(int x) {
        return (int) (x * getResources().getDisplayMetrics().density);
    }

    private Button btn(String t, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setAllCaps(false);
        b.setTextSize(15);
        b.setTextColor(Color.rgb(235, 240, 255));
        GradientDrawable g = new GradientDrawable();
        g.setColor(0xFF232743);
        g.setCornerRadius(dp(12));
        b.setBackground(g);
        b.setOnClickListener(l);
        return b;
    }

    private View buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF070A14, 0xFF12102B, 0xFF25112B}));
        root.setPadding(dp(22), dp(14), dp(22), dp(16));

        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        Button back = circleIcon("▾", new View.OnClickListener() {
            public void onClick(View v) { finish(); }
        });
        top.addView(back, new LinearLayout.LayoutParams(dp(42), dp(42)));
        TextView cap = new TextView(this);
        cap.setText("歌词");
        cap.setTextColor(Color.rgb(150, 160, 190));
        cap.setTextSize(12);
        cap.setLetterSpacing(0.18f);
        cap.setGravity(Gravity.CENTER);
        top.addView(cap, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        View gapR = new View(this);
        top.addView(gapR, new LinearLayout.LayoutParams(dp(42), dp(42)));
        root.addView(top);

        titleV = new TextView(this);
        titleV.setTextColor(Color.rgb(240, 244, 255));
        titleV.setTextSize(17);
        titleV.setTypeface(Typeface.DEFAULT_BOLD);
        titleV.setGravity(Gravity.CENTER);
        titleV.setSingleLine(true);
        titleV.setEllipsize(android.text.TextUtils.TruncateAt.END);
        titleV.setPadding(0, dp(8), 0, 0);
        root.addView(titleV, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        FrameLayout cbox = new FrameLayout(this);
        LinearLayout.LayoutParams clp = new LinearLayout.LayoutParams(dp(132), dp(132));
        clp.gravity = Gravity.CENTER_HORIZONTAL;
        clp.topMargin = dp(12);
        GradientDrawable cbg = new GradientDrawable();
        cbg.setCornerRadius(dp(22));
        cbg.setColors(new int[]{0xFF2B2F52, 0xFF1B1F3A});
        cbox.setBackground(cbg);
        cbox.setClipToOutline(true);
        cover = new ImageView(this);
        cover.setScaleType(ImageView.ScaleType.CENTER_CROP);
        cbox.addView(cover, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        root.addView(cbox, clp);

        scroll = new ScrollView(this);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setFillViewport(true);
        box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(0, dp(60), 0, dp(60));
        scroll.addView(box);
        root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER);
        row.setPadding(0, dp(8), 0, dp(2));
        row.addView(iconBtn("⏮", false, new View.OnClickListener() {
            public void onClick(View v) {
                MainActivity a = MainActivity.inst;
                if (a != null) a.uiPrev();
            }
        }), new LinearLayout.LayoutParams(dp(64), dp(64)));
        playBtn = iconBtn("▶", true, new View.OnClickListener() {
            public void onClick(View v) {
                MainActivity a = MainActivity.inst;
                if (a != null) a.uiToggle();
            }
        });
        LinearLayout.LayoutParams pl = new LinearLayout.LayoutParams(dp(88), dp(88));
        pl.leftMargin = dp(52);
        pl.rightMargin = dp(52);
        row.addView(playBtn, pl);
        row.addView(iconBtn("⏭", false, new View.OnClickListener() {
            public void onClick(View v) {
                MainActivity a = MainActivity.inst;
                if (a != null) a.uiNext();
            }
        }), new LinearLayout.LayoutParams(dp(64), dp(64)));
        root.addView(row);

        timeV = new TextView(this);
        timeV.setTextColor(Color.rgb(140, 150, 180));
        timeV.setTextSize(12);
        timeV.setGravity(Gravity.CENTER);
        timeV.setPadding(0, dp(8), 0, 0);
        root.addView(timeV);

        return root;
    }

    private Button circleIcon(String glyph, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(glyph);
        b.setAllCaps(false);
        b.setTextColor(Color.rgb(234, 240, 253));
        b.setTextSize(17);
        b.setPadding(0, 0, 0, dp(3));
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(0x1FFFFFFF);
        g.setStroke(dp(1), 0x33FFFFFF);
        b.setBackground(g);
        b.setOnClickListener(l);
        return b;
    }

    private void loadCover(final Track t) {
        if (t == null) return;
        String k = t.display() + "#" + (t.pic == null ? "" : t.pic);
        if (k.equals(coverKey)) return;
        coverKey = k;
        if (cover != null) cover.setImageDrawable(null);
        new Thread(new Runnable() {
            public void run() {
                final android.graphics.Bitmap bm = coverBitmap(t);
                if (bm == null) return;
                ui.post(new Runnable() {
                    public void run() {
                        if (cover != null) cover.setImageBitmap(bm);
                    }
                });
            }
        }).start();
    }

    private android.graphics.Bitmap coverBitmap(Track t) {
        try {
            if (t.pic != null && t.pic.length() > 10) {
                java.net.HttpURLConnection c = (java.net.HttpURLConnection)
                        new java.net.URL(t.pic).openConnection();
                c.setConnectTimeout(8000);
                c.setReadTimeout(8000);
                c.setRequestProperty("User-Agent", "Mozilla/5.0");
                java.io.InputStream is = c.getInputStream();
                android.graphics.Bitmap bm = android.graphics.BitmapFactory.decodeStream(is);
                is.close();
                c.disconnect();
                if (bm != null) return bm;
            }
            if (!t.online && t.songmid != null && t.songmid.length() > 0) {
                android.media.MediaMetadataRetriever r = new android.media.MediaMetadataRetriever();
                r.setDataSource(LyricsActivity.this, android.net.Uri.parse(t.songmid));
                byte[] b = r.getEmbeddedPicture();
                r.release();
                if (b != null) return android.graphics.BitmapFactory.decodeByteArray(b, 0, b.length);
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private Button iconBtn(String glyph, boolean main, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(glyph);
        b.setAllCaps(false);
        b.setTextColor(main ? Color.WHITE : Color.rgb(226, 233, 250));
        b.setTextSize(main ? 25 : 19);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setPadding(0, 0, 0, 0);
        b.setMinWidth(0);
        b.setMinimumWidth(0);
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        b.setBackground(circleBg(main));
        b.setOnClickListener(l);
        return b;
    }

    private GradientDrawable circleBg(boolean main) {
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        if (main) {
            g.setOrientation(GradientDrawable.Orientation.TL_BR);
            g.setColors(new int[]{0xFFFF5A70, 0xFFFF3B6E});
        } else {
            g.setColor(0x2EFFFFFF);
            g.setStroke(dp(1), 0x3DFFFFFF);
        }
        return g;
    }

    private void refresh() {
        MainActivity a = MainActivity.inst;
        if (a == null) { finish(); return; }
        Track t = a.nowTrack();
        if (t == null) {
            titleV.setText("\u672a\u64ad\u653e");
            return;
        }
        String k = t.display() + "#" + t.songmid;
        if (!k.equals(key)) {
            key = k;
            String who = t.artist == null ? "" : t.artist;
            titleV.setText(who.length() == 0 ? t.title : t.title + "  \u00b7  " + who);
            hi = -1;
            loadCover(t);
        }
        List<Long> ts = a.lrcTimes();
        List<String> tx = a.lrcLines();
        if (ts.size() != size || lines.size() != tx.size()) {
            size = ts.size();
            build(tx);
        }
        playBtn.setText(a.isPlayingNow() ? "⏸" : "▶");
        int pos = a.posNow();
        int dur = a.durNow();
        timeV.setText(fmt(pos) + " / " + fmt(dur));
        if (ts.isEmpty()) return;
        int idx = -1;
        for (int i = 0; i < ts.size(); i++) {
            if (ts.get(i) <= pos) idx = i;
            else break;
        }
        if (idx != hi) {
            hi = idx;
            style();
            center(idx);
        }
    }

    private String fmt(int ms) {
        if (ms < 0) ms = 0;
        int s = ms / 1000;
        return String.format("%02d:%02d", s / 60, s % 60);
    }

    private void build(List<String> tx) {
        box.removeAllViews();
        lines.clear();
        scroll.scrollTo(0, 0);
        hi = -1;
        if (tx.isEmpty()) {
            TextView e = new TextView(this);
            e.setText("\u6682\u65e0\u6b4c\u8bcd");
            e.setTextColor(Color.rgb(110, 120, 150));
            e.setTextSize(15);
            e.setGravity(Gravity.CENTER);
            e.setPadding(0, dp(40), 0, dp(40));
            box.addView(e);
            return;
        }
        for (int i = 0; i < tx.size(); i++) {
            TextView v = new TextView(this);
            v.setText(tx.get(i).length() == 0 ? "\u266a" : tx.get(i));
            v.setTextColor(Color.rgb(120, 130, 160));
            v.setTextSize(18);
            v.setGravity(Gravity.CENTER);
            v.setPadding(dp(6), dp(10), dp(6), dp(10));
            box.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }
        style();
    }

    private void style() {
        final int HOT = Color.rgb(255, 88, 108);
        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            if (i == hi) {
                v.setTextColor(HOT);
                v.setTextSize(25);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else {
                v.setTextColor(Color.rgb(196, 204, 230));
                v.setTextSize(18);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(0.9f);
            }
        }
    }

    private void center(final int idx) {
        if (idx < 0 || idx >= lines.size()) return;
        scroll.post(new Runnable() {
            public void run() {
                View v = lines.get(idx);
                int y = v.getTop() + v.getHeight() / 2 - scroll.getHeight() / 2;
                scroll.smoothScrollTo(0, Math.max(0, y));
            }
        });
    }
}
