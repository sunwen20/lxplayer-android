#!/usr/bin/env python3
# v71: 小迪语音助手（比亚迪宋 PLUS / DiLink）支持
#  - MediaSession 在 App 存活期间即激活（之前只有正在播放才激活），
#    这样"小迪：播放"这类指令才会路由到云谣
#  - 新增 MediaKeyReceiver：接收 ACTION_MEDIA_BUTTON，App 未在前台也能被唤起
#  - setMediaButtonReceiver / setSessionActivity：车机卡片与小迪可回到 App
#  - 实现 onPlayFromSearch：小迪"播放 晴天"直接搜歌并开播
#  - 播放/暂停/上一首/下一首 在未激活会话时也能响应（互斥仍靠音频焦点）
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAVA = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer")
ISLAND = os.path.join(JAVA, "IslandService.java")
MAIN = os.path.join(JAVA, "MainActivity.java")
CAR = os.path.join(JAVA, "CarControl.java")
MKEY = os.path.join(JAVA, "MediaKeyReceiver.java")
MANIFEST = os.path.join(ROOT, "app/src/main/AndroidManifest.xml")
GRADLE = os.path.join(ROOT, "app/build.gradle")


def must_replace(src, old, new, count=1):
    if old not in src:
        raise SystemExit("anchor not found: %r" % old[:90])
    return src.replace(old, new, count)


CAR_JAVA = '''package com.local.lxplayer;

import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.SystemClock;

/**
 * 方向盘 / 车机媒体按键 + 小迪语音（比亚迪宋 PLUS 等 DiLink 车机）。
 *
 * 小迪免唤醒要点：
 *  1. 会话在 App 存活时就 setActive(true)，否则"播放/暂停/上下曲"不会路由到云谣；
 *  2. setMediaButtonReceiver 指向 MediaKeyReceiver，App 没在前台也能被唤起；
 *  3. setSessionActivity 让车机卡片 / 小迪能回到 App；
 *  4. onPlayFromSearch 支持"播放 歌名"直接搜歌开播。
 *
 * 互斥思路：别的播放器抢走音频焦点时立刻 setActive(false) 让位，
 * 不会出现两个播放器同时被方向盘控制。
 */
class CarControl {

    private static MediaSession session;
    private static boolean enabled = true;
    private static boolean active = false;
    private static Context appCtx;
    private static final int PI = PendingIntent.FLAG_UPDATE_CURRENT
            | PendingIntent.FLAG_IMMUTABLE;

    /** 媒体键广播到达时 App 还没起来，先记下要做什么，等 onCreate 后执行。 */
    static int pendingKey = 0;
    static String pendingQuery = "";

    static void init(Context c) {
        if (session != null) return;
        try {
            appCtx = c.getApplicationContext();
            enabled = c.getSharedPreferences("lx", Context.MODE_PRIVATE).getBoolean("bydKeys", true);
            session = new MediaSession(appCtx, "yunyao");
            session.setFlags(MediaSession.FLAG_HANDLES_MEDIA_BUTTONS
                    | MediaSession.FLAG_HANDLES_TRANSPORT_CONTROLS);
            session.setCallback(new MediaSession.Callback() {
                @Override
                public void onPlay() { MainActivity.sCarPlay(); }

                @Override
                public void onPause() { MainActivity.sCarPause(); }

                @Override
                public void onStop() { MainActivity.sCarPause(); }

                @Override
                public void onSkipToNext() { MainActivity.sCarNext(); }

                @Override
                public void onSkipToPrevious() { MainActivity.sCarPrev(); }

                @Override
                public void onPlayFromMediaId(String id, android.os.Bundle extras) {
                    MainActivity.sCarPlay();
                }

                /** 小迪"播放 晴天"这类带内容的指令走这里。 */
                @Override
                public void onPlayFromSearch(String query, android.os.Bundle extras) {
                    MainActivity.sCarPlayFrom(query);
                }

                /** 同一颗媒体键在不同车机上可能发 PLAY 也可能发 PLAY_PAUSE。 */
                @Override
                public boolean onMediaButtonEvent(Intent it) {
                    try {
                        if (it != null && Intent.ACTION_MEDIA_BUTTON.equals(it.getAction())) {
                            android.view.KeyEvent e = (android.view.KeyEvent)
                                    it.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
                            if (e != null && e.getAction() == android.view.KeyEvent.ACTION_DOWN
                                    && e.getRepeatCount() == 0) {
                                handleKey(e.getKeyCode());
                                return true;
                            }
                        }
                    } catch (Throwable ignored) {
                    }
                    return super.onMediaButtonEvent(it);
                }
            });
            session.setSessionActivity(PendingIntent.getActivity(appCtx, 0,
                    new Intent(appCtx, MainActivity.class)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                                    | Intent.FLAG_ACTIVITY_SINGLE_TOP
                                    | Intent.FLAG_ACTIVITY_CLEAR_TOP), PI));
            session.setMediaButtonReceiver(PendingIntent.getBroadcast(appCtx, 0,
                    new Intent(Intent.ACTION_MEDIA_BUTTON)
                            .setClass(appCtx, MediaKeyReceiver.class), PI));
            session.setPlaybackState(state(false));
            if (enabled) {
                session.setActive(true);
                active = true;
            }
        } catch (Throwable ignored) {
        }
    }

    static void setEnabled(boolean on) {
        enabled = on;
        if (!on) setActive(false);
        else setActive(true);
    }

    static boolean isEnabled() {
        return enabled;
    }

    static boolean isActive() {
        return active && enabled;
    }

    static void setActive(boolean on) {
        if (session == null) return;
        try {
            if (on && enabled) {
                if (!active) {
                    session.setActive(true);
                    active = true;
                }
            } else {
                if (active) {
                    session.setActive(false);
                    active = false;
                }
            }
        } catch (Throwable ignored) {
        }
    }

    /** 播放中 → 活跃 + PLAYING；暂停时保留会话，方向盘/小迪还能续播。 */
    static void setPlaying(boolean playing, Track t) {
        if (session == null) return;
        if (playing) setActive(true);
        try {
            if (t != null) session.setMetadata(meta(t));
            session.setPlaybackState(state(playing));
        } catch (Throwable ignored) {
        }
    }

    /** 统一处理媒体键：MediaKeyReceiver / onMediaButtonEvent 都走这里。 */
    static void handleKey(int code) {
        switch (code) {
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY:
                MainActivity.sCarPlay();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PAUSE:
                MainActivity.sCarPause();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case android.view.KeyEvent.KEYCODE_HEADSETHOOK:
                MainActivity.sCarToggle();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_NEXT:
                MainActivity.sCarNext();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                MainActivity.sCarPrev();
                break;
            default:
                break;
        }
    }

    /** App 没在前台时把界面拉起来，命令等 onCreate 之后再执行。 */
    static void startApp() {
        try {
            if (appCtx == null) return;
            Intent i = new Intent(appCtx, MainActivity.class);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
            appCtx.startActivity(i);
        } catch (Throwable ignored) {
        }
    }

    private static MediaMetadata meta(Track t) {
        MediaMetadata.Builder b = new MediaMetadata.Builder();
        b.putString(MediaMetadata.METADATA_KEY_TITLE, t.title == null ? "" : t.title);
        b.putString(MediaMetadata.METADATA_KEY_ARTIST, t.artist == null ? "" : t.artist);
        b.putString(MediaMetadata.METADATA_KEY_ALBUM, t.album == null ? "" : t.album);
        b.putLong(MediaMetadata.METADATA_KEY_DURATION, -1L);
        return b.build();
    }

    private static PlaybackState state(boolean playing) {
        PlaybackState.Builder b = new PlaybackState.Builder();
        b.setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE
                | PlaybackState.ACTION_PLAY_PAUSE | PlaybackState.ACTION_SKIP_TO_NEXT
                | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_STOP
                | PlaybackState.ACTION_PLAY_FROM_SEARCH);
        b.setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED,
                -1L, playing ? 1f : 0f, SystemClock.elapsedRealtime());
        return b.build();
    }

    static void release() {
        try {
            if (session != null) {
                session.setActive(false);
                session.release();
            }
        } catch (Throwable ignored) {
        }
        session = null;
        active = false;
    }
}
'''

MKEY_JAVA = '''package com.local.lxplayer;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.view.KeyEvent;

/**
 * 媒体键广播：小迪语音 / 蓝牙 AVRCP / 车机按键在没有活跃会话时也会发到这里。
 * App 没起来就先拉起界面，并把命令排队，等 onCreate 后执行。
 */
public class MediaKeyReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent in) {
        try {
            if (in == null || !Intent.ACTION_MEDIA_BUTTON.equals(in.getAction())) return;
            Object o = in.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
            if (!(o instanceof KeyEvent)) return;
            KeyEvent e = (KeyEvent) o;
            if (e.getAction() != KeyEvent.ACTION_DOWN || e.getRepeatCount() > 0) return;
            if (MainActivity.inst == null) {
                CarControl.pendingKey = e.getKeyCode();
                CarControl.startApp();
            } else {
                CarControl.handleKey(e.getKeyCode());
            }
        } catch (Throwable ignored) {
        }
    }
}
'''

# ---------- 1) CarControl 重写 ----------
io.open(CAR, "w", encoding="utf-8").write(CAR_JAVA)

# ---------- 2) 新增 MediaKeyReceiver ----------
io.open(MKEY, "w", encoding="utf-8").write(MKEY_JAVA)

# ---------- 3) Manifest 注册 receiver ----------
m = io.open(MANIFEST, encoding="utf-8").read()
if "MediaKeyReceiver" not in m:
    m = must_replace(m, "    </application>",
                     "        <receiver\n"
                     "            android:name=\".MediaKeyReceiver\"\n"
                     "            android:exported=\"true\">\n"
                     "            <intent-filter>\n"
                     "                <action android:name=\"android.intent.action.MEDIA_BUTTON\" />\n"
                     "            </intent-filter>\n"
                     "        </receiver>\n"
                     "    </application>")
    io.open(MANIFEST, "w", encoding="utf-8").write(m)
    print("manifest: MediaKeyReceiver ok")

# ---------- 4) MainActivity ----------
s = io.open(MAIN, encoding="utf-8").read()

if "sCarToggle" not in s:
    anchor = ("    public static void sCarPrev() {\n"
              "        if (inst != null) inst.carPrev();\n"
              "    }\n")
    add = anchor + '''
    /** 小迪 / 耳机键：一颗键既可能是 PLAY 也可能是 PAUSE，这里做切换。 */
    public static void sCarToggle() {
        if (inst == null) {
            CarControl.pendingKey = android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE;
            CarControl.startApp();
            return;
        }
        if (inst.isPlayingNow()) inst.carPause(); else inst.carPlay();
    }

    /** 小迪"播放 <歌名>"：空查询续播，有查询就搜第一首直接放。 */
    public static void sCarPlayFrom(String q) {
        final String kw = q == null ? "" : q.trim();
        if (inst == null) {
            CarControl.pendingKey = android.view.KeyEvent.KEYCODE_MEDIA_PLAY;
            CarControl.pendingQuery = kw;
            CarControl.startApp();
            return;
        }
        if (kw.length() == 0) { inst.carPlay(); return; }
        inst.doSearchAndPlay(kw);
    }

    /** App 被媒体键/小迪拉起后，补执行排队的那条命令。 */
    private void handleCarPending() {
        String q = CarControl.pendingQuery;
        CarControl.pendingQuery = "";
        if (q != null && q.length() > 0) { doSearchAndPlay(q); return; }
        int k = CarControl.pendingKey;
        CarControl.pendingKey = 0;
        if (k != 0) handleCarKey(k);
    }

    private void handleCarKey(int code) {
        switch (code) {
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case android.view.KeyEvent.KEYCODE_HEADSETHOOK:
                if (isPlayingNow()) carPause(); else carPlay();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY:
                carPlay();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PAUSE:
                carPause();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_NEXT:
                carNext();
                break;
            case android.view.KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                carPrev();
                break;
            default:
                break;
        }
    }

    /** 语音搜歌：搜完直接播第一首（小迪"播放 晴天"）。 */
    private void doSearchAndPlay(final String kw) {
        if (kw == null || kw.length() == 0) return;
        toast("\\u8bed\\u97f3\\u641c\\u7d22\\uff1a" + kw);
        new Thread(new Runnable() {
            public void run() {
                final List<Track> r = SearchApi.searchAll(kw);
                ui.post(new Runnable() {
                    public void run() {
                        if (r == null || r.isEmpty()) {
                            toast("\\u6ca1\\u641c\\u5230\\uff1a" + kw);
                            return;
                        }
                        stopPlayer();
                        viewMode = "search";
                        cur = -1;
                        tracks.clear();
                        tracks.addAll(filterSource(r));
                        refresh();
                        updateStatus();
                        if (!tracks.isEmpty()) play(0);
                    }
                });
            }
        }).start();
    }
'''
    s = must_replace(s, anchor, add)

# 会话未激活（被别的播放器占用）时也要能响应语音指令
s = must_replace(s, "        if (!CarControl.isActive()) return;\n",
                 "        if (!CarControl.isEnabled()) return;\n", 2)
s = must_replace(s, "        if (CarControl.isActive()) next();",
                 "        if (CarControl.isEnabled()) next();")
s = must_replace(s, "        if (CarControl.isActive()) prev();",
                 "        if (CarControl.isEnabled()) prev();")
s = must_replace(s, "        if (CarControl.isActive()) {\n"
                    "            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE) {",
                 "        if (CarControl.isEnabled()) {\n"
                 "            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE) {")

# onCreate 末尾补一条排队命令的执行
if "run() { handleCarPending(); }" not in s:
    s = must_replace(
        s,
        "        ui.postDelayed(new Runnable() {\n"
        "            public void run() { bootResume(); }\n"
        "        }, 2600);\n    }",
        "        ui.postDelayed(new Runnable() {\n"
        "            public void run() { bootResume(); }\n"
        "        }, 2600);\n"
        "        ui.postDelayed(new Runnable() {\n"
        "            public void run() { handleCarPending(); }\n"
        "        }, 3200);\n    }")

io.open(MAIN, "w", encoding="utf-8").write(s)
print("MainActivity patched ok")

# ---------- 5) 版本号 ----------
g = io.open(GRADLE, encoding="utf-8").read()
g = re.sub(r'versionCode \d+', 'versionCode 44', g)
g = re.sub(r'versionName "[^"]*"', 'versionName "5.4" // v71', g)
io.open(GRADLE, "w", encoding="utf-8").write(g)
print("gradle -> 44 / 5.4")
