package com.local.lxplayer;

import android.app.Activity;
import android.content.res.ColorStateList;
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

    private static final int C_TEXT = 0xFFF2F5FF;
    private static final int C_SUB = 0xFF98A2C4;
    private static final int C_DIM = 0xFF737E9E;
    private static final int C_ACCENT_A = 0xFFFF5F7E;
    private static final int C_ACCENT_B = 0xFF8A5CF6;
    private static final int C_HI = 0xFFFF6B85;

    private final Handler ui = new Handler(Looper.getMainLooper());

    private ImageView coverImg;
    private TextView coverLetter;
    private TextView titleV;
    private TextView artistV;
    private TextView timeV;
    private TextView timeNowV;
    private TextView playBtn;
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

    /** 玻璃质感圆形按钮（返回 / 上一首 / 下一首）。 */
    private TextView glassKey(String glyph, int size, int textSize) {
        TextView t = new TextView(this);
        t.setText(glyph);
        t.setTextColor(C_TEXT);
        t.setTextSize(textSize);
        t.setGravity(Gravity.CENTER);
        t.setIncludeFontPadding(false);
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(0x1FFFFFFF);
        g.setStroke(dp(1), 0x2EFFFFFF);
        t.setBackground(g);
        t.setClickable(true);
        t.setFocusable(true);
        t.setLayoutParams(new LinearLayout.LayoutParams(dp(size), dp(size)));
        return t;
    }

    /** 主播放键：渐变实心圆 + 柔和外光。 */
    private TextView playKey(int size) {
        TextView t = new TextView(this);
        t.setTextColor(Color.WHITE);
        t.setTextSize(26);
        t.setGravity(Gravity.CENTER);
        t.setIncludeFontPadding(false);
        GradientDrawable g = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{C_ACCENT_A, C_ACCENT_B});
        g.setShape(GradientDrawable.OVAL);
        g.setStroke(dp(1), 0x40FFFFFF);
        t.setBackground(g);
        t.setElevation(dp(10));
        t.setClickable(true);
        t.setFocusable(true);
        t.setLayoutParams(new LinearLayout.LayoutParams(dp(size), dp(size)));
        return t;
    }

    private View buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable bg = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF070A14, 0xFF120F2B, 0xFF23102C});
        root.setBackground(bg);
        root.setPadding(dp(24), dp(12), dp(24), dp(18));

        // ---------- 顶栏 ----------
        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);

        TextView back = glassKey("⌄", 44, 24);
        back.setPadding(0, 0, 0, dp(6));
        back.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { finish(); }
        });
        top.addView(back);

        TextView cap = new TextView(this);
        cap.setText("正在播放");
        cap.setTextColor(C_SUB);
        cap.setTextSize(12);
        cap.setLetterSpacing(0.22f);
        cap.setGravity(Gravity.CENTER);
        top.addView(cap, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        View gapR = new View(this);
        top.addView(gapR, new LinearLayout.LayoutParams(dp(44), dp(44)));
        root.addView(top);

        // ---------- 封面 ----------
        FrameLayout box = new FrameLayout(this);
        LinearLayout.LayoutParams boxLp = new LinearLayout.LayoutParams(dp(272), dp(272));
        boxLp.gravity = Gravity.CENTER_HORIZONTAL;
        boxLp.topMargin = dp(14);
        GradientDrawable round = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{0xFF343A66, 0xFF1A1D36});
        round.setCornerRadius(dp(26));
        round.setStroke(dp(1), 0x22FFFFFF);
        box.setBackground(round);
        box.setClipToOutline(true);
        box.setElevation(dp(14));

        coverImg = new ImageView(this);
        coverImg.setScaleType(ImageView.ScaleType.CENTER_CROP);
        box.addView(coverImg, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));

        coverLetter = new TextView(this);
        coverLetter.setTextColor(0x66FFFFFF);
        coverLetter.setTextSize(76);
        coverLetter.setTypeface(Typeface.DEFAULT_BOLD);
        coverLetter.setGravity(Gravity.CENTER);
        box.addView(coverLetter, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        root.addView(box, boxLp);

        // ---------- 歌名 / 歌手 ----------
        titleV = new TextView(this);
        titleV.setTextColor(C_TEXT);
        titleV.setTextSize(20);
        titleV.setTypeface(Typeface.DEFAULT_BOLD);
        titleV.setGravity(Gravity.CENTER);
        titleV.setSingleLine(true);
        titleV.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams tLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        tLp.topMargin = dp(16);
        root.addView(titleV, tLp);

        artistV = new TextView(this);
        artistV.setTextColor(C_SUB);
        artistV.setTextSize(13);
        artistV.setLetterSpacing(0.04f);
        artistV.setGravity(Gravity.CENTER);
        artistV.setPadding(0, dp(5), 0, dp(8));
        root.addView(artistV);

        // ---------- 歌词 ----------
        lyricScroll = new ScrollView(this);
        lyricScroll.setVerticalScrollBarEnabled(false);
        lyricScroll.setFillViewport(true);
        lyricScroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        lyricBox = new LinearLayout(this);
        lyricBox.setOrientation(LinearLayout.VERTICAL);
        lyricBox.setPadding(0, dp(26), 0, dp(26));
        lyricScroll.addView(lyricBox);
        root.addView(lyricScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // ---------- 进度 ----------
        progress = new SeekBar(this);
        progress.setPadding(0, 0, 0, 0);
        progress.setMax(1000);
        progress.setProgressTintList(ColorStateList.valueOf(C_ACCENT_A));
        progress.setProgressBackgroundTintList(ColorStateList.valueOf(0x33FFFFFF));
        progress.setThumbTintList(ColorStateList.valueOf(0xFFFFFFFF));
        progress.setSplitTrack(false);
        progress.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            public void onProgressChanged(SeekBar s, int p, boolean fromUser) {
                if (fromUser) {
                    MainActivity a = MainActivity.inst;
                    if (a != null && a.durNow() > 0) timeNowV.setText(fmt(p));
                }
            }
            public void onStartTrackingTouch(SeekBar s) { dragging = true; }
            public void onStopTrackingTouch(SeekBar s) {
                dragging = false;
                MainActivity a = MainActivity.inst;
                if (a != null) a.uiSeek(s.getProgress());
            }
        });
        root.addView(progress, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(26)));

        LinearLayout timeRow = new LinearLayout(this);
        timeRow.setOrientation(LinearLayout.HORIZONTAL);
        timeRow.setPadding(dp(4), 0, dp(4), 0);
        timeNowV = new TextView(this);
        timeNowV.setText("00:00");
        timeNowV.setTextColor(C_DIM);
        timeNowV.setTextSize(11);
        timeRow.addView(timeNowV, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        timeV = new TextView(this);
        timeV.setText("00:00");
        timeV.setTextColor(C_DIM);
        timeV.setTextSize(11);
        timeV.setGravity(Gravity.RIGHT);
        timeRow.addView(timeV, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        root.addView(timeRow);

        // ---------- 控制区：上一首 / 播放 / 下一首 ----------
        LinearLayout ctl = new LinearLayout(this);
        ctl.setOrientation(LinearLayout.HORIZONTAL);
        ctl.setGravity(Gravity.CENTER);
        ctl.setPadding(0, dp(12), 0, dp(2));

        TextView prev = glassKey("⏮", 56, 20);
        prev.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiPrev(); }
        });
        LinearLayout.LayoutParams prevLp = new LinearLayout.LayoutParams(dp(56), dp(56));
        prevLp.rightMargin = dp(30);
        ctl.addView(prev, prevLp);

        playBtn = playKey(78);
        playBtn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiToggle(); }
        });
        ctl.addView(playBtn, new LinearLayout.LayoutParams(dp(78), dp(78)));

        TextView next = glassKey("⏭", 56, 20);
        next.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { MainActivity a = MainActivity.inst; if (a != null) a.uiNext(); }
        });
        LinearLayout.LayoutParams nextLp = new LinearLayout.LayoutParams(dp(56), dp(56));
        nextLp.leftMargin = dp(30);
        ctl.addView(next, nextLp);

        root.addView(ctl);
        return root;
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
            titleV.setText("未播放");
            artistV.setText("");
            coverLetter.setText("♪");
            timeV.setText("00:00");
            timeNowV.setText("00:00");
            return;
        }
        String key = t.display() + "#" + t.songmid;
        if (!key.equals(trackKey)) {
            trackKey = key;
            titleV.setText(t.title);
            String who = t.artist;
            if (who == null || who.length() == 0) {
                who = t.online ? "在线" : "本地";
            }
            artistV.setText(who);
            hi = -1;
            loadCover(t);
        }

        playBtn.setText(a.isPlayingNow() ? "⏸" : "▶");
        int dur = a.durNow();
        int pos = a.posNow();
        if (dur > 0) {
            if (!dragging) {
                progress.setMax(dur);
                progress.setProgress(pos);
                timeNowV.setText(fmt(pos));
                timeV.setText(fmt(dur));
            }
        } else {
            timeV.setText("解析中…");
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
            e.setText("正在找歌词…（本地没有会自动在线匹配）");
            e.setTextColor(C_DIM);
            e.setTextSize(13);
            e.setGravity(Gravity.CENTER);
            e.setPadding(0, dp(46), 0, dp(46));
            lyricBox.addView(e);
            return;
        }
        for (int i = 0; i < tx.size(); i++) {
            TextView v = new TextView(this);
            v.setText(tx.get(i).length() == 0 ? "♪" : tx.get(i));
            v.setTextColor(0xFFC7CEE6);
            v.setTextSize(15);
            v.setGravity(Gravity.CENTER);
            v.setPadding(dp(8), dp(10), dp(8), dp(10));
            lyricBox.addView(v, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            lines.add(v);
        }
    }

    private void styleLines(int idx) {
        for (int i = 0; i < lines.size(); i++) {
            TextView v = lines.get(i);
            if (i == idx) {
                v.setTextColor(C_HI);
                v.setTextSize(20);
                v.setTypeface(Typeface.DEFAULT_BOLD);
                v.setAlpha(1f);
            } else {
                v.setTextColor(0xFFC7CEE6);
                v.setTextSize(15);
                v.setTypeface(Typeface.DEFAULT);
                v.setAlpha(i < idx ? 0.55f : 0.92f);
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
        coverLetter.setText(name.length() == 0 ? "♪" : name.substring(0, 1).toUpperCase());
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
