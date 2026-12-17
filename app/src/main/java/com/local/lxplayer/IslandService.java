package com.local.lxplayer;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Island lyric overlay. Service is started while the UI is still in foreground
 * (so background-service restrictions do not apply); the window is attached only
 * when the UI goes to background.
 */
public class IslandService extends Service {

    private static int vis = 0;
    private static IslandService me;
    private static final Handler H = new Handler(Looper.getMainLooper());
    private static Runnable pending;

    private WindowManager wm;
    private LinearLayout root;
    private TextView lrcTv;
    private TextView titleTv;
    private TextView playTv;
    private LinearLayout ctl;
    private boolean expanded;
    private boolean attached;

    private final Runnable tick = new Runnable() {
        public void run() {
            if (!alive()) { stopSelf(); return; }
            refreshUi();
            H.postDelayed(this, 400);
        }
    };

    private final Runnable fold = new Runnable() {
        public void run() { setExpanded(false); }
    };

    public static void onUiResume(Context c) {
        vis++;
        H.removeCallbacks(pending);
        prepare(c);
        if (me != null) me.detach();
    }

    public static void onUiPause(final Context c) {
        vis--;
        if (vis < 0) vis = 0;
        if (vis > 0) return;
        H.removeCallbacks(pending);
        pending = new Runnable() {
            public void run() {
                if (vis > 0) return;
                prepare(c);
                if (me != null) me.attach();
            }
        };
        H.postDelayed(pending, 700);
    }

    public static void prepare(Context c) {
        if (MainActivity.inst == null || !MainActivity.hasTrack()) return;
        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(c)) return;
        if (me != null) return;
        try {
            Intent i = new Intent(c, IslandService.class);
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
        } catch (Throwable t) {
            try { c.startService(new Intent(c, IslandService.class)); } catch (Throwable ignored) {}
        }
    }

    public IBinder onBind(Intent i) { return null; }

    public void onCreate() {
        super.onCreate();
        me = this;
        fg();
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        build();
        if (vis == 0) attach();
        H.post(tick);
    }

    public void onDestroy() {
        if (me == this) me = null;
        H.removeCallbacks(tick);
        H.removeCallbacks(fold);
        detach();
        super.onDestroy();
    }

    private void fg() {
        try {
            String cid = "island";
            Notification.Builder b;
            if (Build.VERSION.SDK_INT >= 26) {
                NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                NotificationChannel ch = new NotificationChannel(cid, "悬浮歌词",
                        NotificationManager.IMPORTANCE_MIN);
                ch.setShowBadge(false);
                nm.createNotificationChannel(ch);
                b = new Notification.Builder(this, cid);
            } else {
                b = new Notification.Builder(this);
            }
            b.setContentTitle("声屿");
            b.setContentText("悬浮歌词运行中");
            b.setSmallIcon(android.R.drawable.ic_media_play);
            startForeground(9, b.build());
        } catch (Throwable ignored) {}
    }

    private void attach() {
        if (attached || wm == null || root == null) return;
        if (!alive()) return;
        if (Build.VERSION.SDK_INT >= 23 && !Settings.canDrawOverlays(this)) return;
        try {
            setExpanded(false);
            wm.addView(root, lp());
            attached = true;
            if (!H.hasCallbacks(tick)) H.post(tick);
        } catch (Throwable ignored) {}
    }

    private void detach() {
        if (!attached || wm == null || root == null) { attached = false; return; }
        try { wm.removeView(root); } catch (Throwable ignored) {}
        attached = false;
    }

    private boolean alive() {
        return MainActivity.inst != null && MainActivity.hasTrack();
    }

    private int dp(float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v,
                getResources().getDisplayMetrics());
    }

    private int screenW() {
        return getResources().getDisplayMetrics().widthPixels;
    }

    private int statusBar() {
        int id = getResources().getIdentifier("status_bar_height", "dimen", "android");
        return id > 0 ? getResources().getDimensionPixelSize(id) : dp(24);
    }

    private WindowManager.LayoutParams lp() {
        int type = Build.VERSION.SDK_INT >= 26
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        p.y = statusBar() + dp(6);
        return p;
    }

    private void build() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xF2151726);
        bg.setCornerRadius(dp(40));
        bg.setStroke(dp(1), 0x33FFFFFF);
        root.setBackground(bg);
        root.setMinimumWidth((int) (screenW() * 0.46f));
        root.setPadding(dp(34), dp(11), dp(34), dp(11));
        root.setElevation(dp(10));

        lrcTv = new TextView(this);
        lrcTv.setTextColor(0xFFE9EDF9);
        lrcTv.setTextSize(16);
        lrcTv.setSingleLine(true);
        lrcTv.setEllipsize(android.text.TextUtils.TruncateAt.END);
        lrcTv.setMaxWidth((int) (screenW() * 0.88f));
        lrcTv.setGravity(Gravity.CENTER);
        lrcTv.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) { setExpanded(!expanded); }
        });
        root.addView(lrcTv);

        ctl = new LinearLayout(this);
        ctl.setOrientation(LinearLayout.VERTICAL);
        ctl.setGravity(Gravity.CENTER_HORIZONTAL);
        ctl.setVisibility(View.GONE);
        root.addView(ctl);

        titleTv = new TextView(this);
        titleTv.setTextColor(0xFF9FB0D0);
        titleTv.setTextSize(11);
        titleTv.setSingleLine(true);
        titleTv.setEllipsize(android.text.TextUtils.TruncateAt.END);
        titleTv.setMaxWidth((int) (screenW() * 0.9f));
        titleTv.setGravity(Gravity.CENTER);
        titleTv.setPadding(0, dp(6), 0, 0);
        ctl.addView(titleTv);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER);
        row.setPadding(0, dp(9), 0, dp(2));
        ctl.addView(row);

        row.addView(key("⏮", new View.OnClickListener() {
            public void onClick(View v) { MainActivity.sPrev(); poke(); }
        }));
        playTv = key("▶", new View.OnClickListener() {
            public void onClick(View v) { MainActivity.sToggle(); poke(); }
        });
        row.addView(playTv);
        row.addView(key("⏭", new View.OnClickListener() {
            public void onClick(View v) { MainActivity.sNext(); poke(); }
        }));
    }

    private TextView key(String g, View.OnClickListener l) {
        TextView t = new TextView(this);
        t.setText(g);
        t.setTextColor(0xFFE9EDF9);
        t.setTextSize(17);
        t.setGravity(Gravity.CENTER);
        GradientDrawable bg = new GradientDrawable();
        bg.setShape(GradientDrawable.OVAL);
        bg.setColor(0x1FFFFFFF);
        bg.setStroke(dp(1), 0x33FFFFFF);
        t.setBackground(bg);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(48), dp(48));
        p.setMargins(dp(16), 0, dp(16), 0);
        t.setLayoutParams(p);
        t.setOnClickListener(l);
        return t;
    }

    private void setExpanded(boolean e) {
        expanded = e;
        if (ctl == null) return;
        ctl.setVisibility(e ? View.VISIBLE : View.GONE);
        root.setPadding(dp(34), dp(11), dp(34), dp(e ? 15 : 11));
        lrcTv.setTextSize(e ? 18 : 16);
        H.removeCallbacks(fold);
        if (e) H.postDelayed(fold, 9000);
    }

    private void poke() {
        H.removeCallbacks(fold);
        H.postDelayed(fold, 9000);
    }

    private void refreshUi() {
        if (lrcTv == null) return;
        String l = MainActivity.sLrc();
        if (l == null) l = "";
        boolean hasLrc = l.trim().length() > 0;
        String t = MainActivity.sTitle();
        lrcTv.setText(hasLrc ? l : t);
        if (expanded) {
            titleTv.setText(t);
            titleTv.setVisibility(hasLrc ? View.VISIBLE : View.GONE);
            playTv.setText(MainActivity.sPlaying() ? "⏸" : "▶");
        }
    }
}
