package com.local.lxplayer;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;

/** 二级播放页：封面 + 动态歌词 + 进度 + 控制。 */
public class NowPlayingActivity extends Activity {

    private final Handler ui = new Handler(Looper.getMainLooper());

    private ImageView coverImg;
    private TextView coverLetter;
    private TextView titleV;
    private TextView artistV;
    private TextView timeV;
    private Button playBtn;
    private SeekBar progress;
    private ScrollView lyricScroll;
    private LinearLayout lyricBox;

    private final List<TextView> lines = new ArrayList<>();
    private String trackKey = "";
    private String coverKey = "";
    private int lyrSize = -1;
    private String lyrTrack = "";
    private int hi = -1;
    private boolean dragging = false;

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

    private View buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF080B16, 0xFF141033, 0xFF2A1230});
        root.setBackground(bg);
        root.setPadding(dp(22), dp(14), dp(22), dp(16));

        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        Button back = circleIcon("▾", new View.OnClickListener() {
            public void onClick(View v) { finish(); }
        });
        top.addView(back, new LinearLayout.LayoutParams(dp(42), dp(42)));
        TextView cap = new TextView(this);
        cap.setText("正在播放");
        cap.setTextColor(Color.rgb(150, 160, 190));
        cap.setTextSize(12);
        cap.setLetterSpacing(0.18f);
        cap.setGravity(Gravity.CENTER);
        top.addView(cap, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        View gapR = new View(this);
        top.addView(gapR, new LinearLayout.LayoutParams(dp(42), dp(42)));
        root.addView(top);

        FrameLayout box = new FrameLayout(this);
        LinearLayout.LayoutParams boxLp = new LinearLayout.LayoutParams(dp(270), dp(270));
        boxLp.gravity = Gravity.CENTER_HORIZONTAL;
        boxLp.topMargin = dp(10);
        GradientDrawable round = new GradientDrawable();
        round.setShape(GradientDrawable.RECTANGLE);
        round.setCornerRadius(dp(22));
        round.setColors(new int[]{0xFF2B2F52, 0xFF1B1F3A});
        box.setBackground(round);
        box.setClipToOutline(true);

        coverImg = new ImageView(this);
        coverImg.setScaleType(ImageView.ScaleType.CENTER_CROP);
        box.addView(coverImg, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        coverLetter = new TextView(this);
        coverLetter.setTextColor(Color.rgb(255, 255, 255));
        coverLetter.setTextSize(64);
        coverLetter.setTypeface(Typeface.DEFAULT_BOLD);
        coverLetter.setGravity(Gravity.CENTER);
        box.addView(coverLetter, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        root.addView(box, boxLp);

        titleV = new TextView(this);
        titleV.setTextColor(Color.rgb(240, 244, 255));
        titleV.setTextSize(20);
        titleV.setTypeface(Typeface.DEFAULT_BOLD);
        titleV.setGravity(Gravity.CENTER);
        titleV.setSingleLine(true);
        titleV.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams tLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tLp.topMargin = dp(14);
        root.addView(titleV, tLp);

        artistV = new TextView(this);
        artistV.setTextColor(Color.rgb(140, 150, 180));
        artistV.setTextSize(14);
        artistV.setGravity(Gravity.CENTER);
        artistV.setPadding(0, dp(4), 0, dp(6));
        root.addView(artistV);

        lyricScroll = new ScrollView(this);
        lyricScroll.setVerticalScrollBarEnabled(false);
        lyricScroll.setFillViewport(true);
        lyricBox = new LinearLayout(this);
        lyricBox.setOrientation(LinearLayout.VERTICAL);
        lyricBox.setPadding(0, dp(30), 0, dp(30));
        lyricScroll.addView(lyricBox);
        root.addView(lyricScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        LinearLayout timeRow = new LinearLayout(this);
        timeRow.setOrientation(LinearLayout.HORIZONTAL);
        timeRow.setGravity(Gravity.CENTER_VERTICAL);
        progress = new SeekBar(this);
        progress.setPadding(0, 0, 0, 0);
        progress.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                if (fromUser) {
                    MainActivity a = MainActivity.inst;
                    if (a != null && a.durNow() > 0) timeV.setText(fmt(p) + " / " + fmt(a.durNow()));
                }
            }
            public void onStartTrackingTouch(SeekBar s) { dragging = true; }
            public void onStopTrackingTouch(SeekBar s) { dragging = false; MainActivity a = MainActivity.inst; if (a != null) a.uiSeek(s.getProgress()); }
        });
        timeRow.addView(progress, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        timeV = new TextView(this);
        timeV.setTextColor(Color.rgb(140, 150, 180));
        timeV.setTextSize(12);
        timeV.setText("00:00 / 00:00");
        timeV.setPadding(dp(10), 0, 0, 0);
        timeRow.addView(timeV);
        root.addView(timeRow);

        LinearLayout ctl = new LinearLayout(this);
        ctl.setOrientation(LinearLayout.HORIZONTAL);
        ctl.setGravity(Gravity.CENTER_VERTICAL);
        ctl.setPadding(0, dp(6), 0, 0);
        ctl.addView(btn("\u4e0a\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiPrev(); }
        }), new LinearLayout.LayoutParams(0, dp(54), 1f));
        playBtn = btn("\u25b6  \u64ad\u653e", new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiToggle(); }
        });
        playBtn.setTextSize(15);
        LinearLayout.LayoutParams pb = new LinearLayout.LayoutParams(0, dp(54), 1.5f);
        pb.leftMargin = dp(10);
        pb.rightMargin = dp(10);
        ctl.addView(playBtn, pb);
        ctl.addView(btn("\u4e0b\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiNext(); }
        }), new LinearLayout.LayoutParams(0, dp(54), 1f));
        root.addView(ctl);

        return root;
    }

    private Button btn(String t, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setTextSize(14);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        return b;
    }

    private static String fmt(int ms) {
        if (ms < 0) ms = 0;
        int s = ms / 1000;
        return String.format("%02d:%02d", s / 60, s % 60);
    }

    private void refresh() {
        MainActivity a = MainActivity.inst;
        if (a == null) {
            finish();
            return;
        }
        Track t = a.nowTrack();
        if (t == null) {
            titleV.setText("\u672a\u64ad\u653e");
            artistV.setText("");
            coverLetter.setText("\u266a");
            timeV.setText("00:00 / 00:00");
            return;
        }
        String key = t.display() + "#" + t.songmid;
        if (!key.equals(trackKey)) {
            trackKey = key;
            titleV.setText(t.title);
            String who = t.artist;
            if (who == null || who.length() == 0) {
                who = t.online ? "\u5728\u7ebf" : "\u672c\u5730";
            }
            artistV.setText(who);
            hi = -1;
            loadCover(t);
        }

        playBtn.setText(a.isPlayingNow() ? "\u23f8  \u6682\u505c" : "\u25b6  \u64ad\u653e");
        int dur = a.durNow();
        int pos = a.posNow();
        if (dur > 0) {
            if (!dragging) {
                progress.setMax(dur);
                progress.setProgress(pos);
                timeV.setText(fmt(pos) + " / " + fmt(dur));
            }
        } else {
            timeV.setText("\u89e3\u6790\u4e2d\u2026");
        }

        List<Long> ts = a.lrcTimes();
        List<String> tx = a.lrcLines();
        if (ts.size() != lyrSize || !key.equals(lyrTrack)) {
            lyrSize = ts.size();
            lyrTrack = key;
            rebuildLyrics(tx);
            hi = -1;
        }
        if (ts.isEmpty()) return;
        int idx = -1;
        for (int i = 0; i < ts.size(); i++) {
            if (ts.get(i) <= pos) idx = i;
            else break;
        }
        if (idx != hi) {
            hi = idx;
            styleLines(idx);
            scrollToLine(idx);
        }
    }

    private void rebuildLyrics(List<String> tx) {
        lyricBox.removeAllViews();
        lines.clear();
        lyricScroll.scrollTo(0, 0);
        if (tx.isEmpty()) {
            TextView e = new TextView(this);
            e.setText("\u6682\u65e0\u6b4c\u8bcd\uff08\u5728\u7ebf\u6b4c\u6709\u6b4c\u8bcd\u65f6\u4f1a\u81ea\u52a8\u52a0\u8f7d\uff09");
            e.setTextColor(Color.rgb(110, 120, 150));
            e.setTextSize(14);
            e.setGravity(Gravity.CENTER);
            e.setPadding(0, dp(40), 0, dp(40));
            lyricBox.addView(e);
            return;
        }
        for (int i = 0; i < tx.size(); i++) {
            TextView v = new TextView(this);
            v.setText(tx.get(i).length() == 0 ? "\u266a" : tx.get(i));
            v.setTextColor(Color.rgb(120, 130, 160));
            v.setTextSize(15);
            v.setGravity(Gravity.CENTER);
            v.setPadding(dp(6), dp(9), dp(6), dp(9));
            lyricBox.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }
    }

    private void styleLines(int idx) {
        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            if (i == idx) {
                v.setTextColor(Color.rgb(255, 88, 108));
                v.setTextSize(19);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else {
                v.setTextColor(Color.rgb(196, 204, 230));
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(0.9f);
            }
        }
    }

    private void scrollToLine(int idx) {
        if (idx < 0 || idx >= lines.size()) return;
        TextView v = lines.get(idx);
        int y = v.getTop() + v.getHeight() / 2 - lyricScroll.getHeight() / 2;
        if (y < 0) y = 0;
        lyricScroll.smoothScrollTo(0, y);
    }

    private void loadCover(final Track t) {
        final String key = coverKeyFor(t);
        if (key.equals(coverKey)) return;
        coverKey = key;
        coverImg.setImageDrawable(null);
        String name = t.title == null ? "" : t.title.trim();
        coverLetter.setText(name.length() == 0 ? "\u266a" : name.substring(0, 1).toUpperCase());
        new Thread(new Runnable() {
            public void run() {
                Bitmap bm = null;
                try {
                    if (t.online && t.pic != null && t.pic.length() > 0) {
                        bm = fromUrl(t.pic);
                    } else if (!t.online && t.songmid != null && t.songmid.length() > 0) {
                        bm = fromMedia(t.songmid);
                    }
                } catch (Throwable ignored) {
                }
                final Bitmap fb = bm;
                if (fb == null) return;
                ui.post(new Runnable() {
                    public void run() {
                        if (!key.equals(coverKey)) return;
                        coverImg.setImageBitmap(fb);
                        coverLetter.setText("");
                    }
                });
            }
        }).start();
    }

    private static String coverKeyFor(Track t) {
        String title = t.title == null ? "" : t.title;
        return title + "|" + t.pic + "|" + t.songmid;
    }

    private static Bitmap fromUrl(String u) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(u).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(10000);
            c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) LXPlayer");
            c.setInstanceFollowRedirects(true);
            InputStream in = c.getInputStream();
            Bitmap bm = BitmapFactory.decodeStream(in);
            in.close();
            return bm;
        } catch (Throwable e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private Bitmap fromMedia(String uriStr) {
        MediaMetadataRetriever r = new MediaMetadataRetriever();
        try {
            r.setDataSource(this, Uri.parse(uriStr));
            byte[] art = r.getEmbeddedPicture();
            if (art == null) return null;
            return BitmapFactory.decodeByteArray(art, 0, art.length);
        } catch (Throwable e) {
            return null;
        } finally {
            try {
                r.release();
            } catch (Throwable ignored) {
            }
        }
    }
}
