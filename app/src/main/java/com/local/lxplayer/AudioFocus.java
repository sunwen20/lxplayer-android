package com.local.lxplayer;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.os.Build;

/**
 * Mutual exclusion with other music apps: request audio focus while playing,
 * auto pause when another app takes it over, resume when focus comes back.
 */
class AudioFocus {

    private static AudioManager am;
    private static AudioFocusRequest req;
    private static AudioManager.OnAudioFocusChangeListener listener;
    private static boolean granted;

    static void init(Context c) {
        if (am != null) return;
        am = (AudioManager) c.getApplicationContext().getSystemService(Context.AUDIO_SERVICE);
        listener = new AudioManager.OnAudioFocusChangeListener() {
            public void onAudioFocusChange(int f) {
                if (f == AudioManager.AUDIOFOCUS_LOSS) {
                    MainActivity.sFocusPause();
                    MainActivity.sCarYield();
                    abandon();
                } else if (f == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
                    MainActivity.sFocusPause();
                } else if (f == AudioManager.AUDIOFOCUS_GAIN) {
                    MainActivity.sFocusResume();
                }
            }
        };
    }

    static boolean request() {
        if (am == null) return false;
        if (granted) return true;
        int r = AudioManager.AUDIOFOCUS_REQUEST_FAILED;
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                if (req == null) {
                    req = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                            .setAudioAttributes(new AudioAttributes.Builder()
                                    .setUsage(AudioAttributes.USAGE_MEDIA)
                                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                                    .build())
                            .setWillPauseWhenDucked(true)
                            .setOnAudioFocusChangeListener(listener)
                            .build();
                }
                r = am.requestAudioFocus(req);
            } else {
                r = am.requestAudioFocus(listener, AudioManager.STREAM_MUSIC,
                        AudioManager.AUDIOFOCUS_GAIN);
            }
        } catch (Throwable ignored) {}
        granted = r == AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
        return granted;
    }

    static void abandon() {
        if (am == null || !granted) { granted = false; return; }
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                if (req != null) am.abandonAudioFocusRequest(req);
            } else {
                am.abandonAudioFocus(listener);
            }
        } catch (Throwable ignored) {}
        granted = false;
    }
}
