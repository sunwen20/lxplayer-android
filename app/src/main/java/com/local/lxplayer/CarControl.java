package com.local.lxplayer;

import android.content.Context;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.SystemClock;

/**
 * 方向盘 / 车机媒体按键（比亚迪宋 PLUS 等 DiLink 车机、蓝牙 AVRCP）。
 *
 * 互斥思路：只有"我们拿到音频焦点、并且把自己设为当前媒体会话"时才响应方向盘；
 * 一旦别的播放器抢走焦点，立刻 setActive(false) 退出，方向盘的播放/上下曲就归对方，
 * 不会出现两个播放器同时被控制。
 */
class CarControl {

    private static MediaSession session;
    private static boolean enabled = true;
    private static boolean active = false;

    static void init(Context c) {
        if (session != null) return;
        try {
            enabled = c.getSharedPreferences("lx", Context.MODE_PRIVATE).getBoolean("bydKeys", true);
            session = new MediaSession(c.getApplicationContext(), "shengyu");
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
            });
            session.setPlaybackState(state(false));
            session.setActive(false);
        } catch (Throwable ignored) {
        }
    }

    static void setEnabled(boolean on) {
        enabled = on;
        if (!on) setActive(false);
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

    /** 播放中 → 活跃 + PLAYING；我们主动暂停时只改状态，会话仍留着好让方向盘能续播。 */
    static void setPlaying(boolean playing, Track t) {
        if (session == null) return;
        if (playing) setActive(true);
        try {
            if (t != null) session.setMetadata(meta(t));
            session.setPlaybackState(state(playing));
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
                | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_STOP);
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
