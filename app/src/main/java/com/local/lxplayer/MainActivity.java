package com.local.lxplayer;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Color;
import android.media.MediaPlayer;
import android.media.audiofx.Equalizer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.SeekBar;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;

public class MainActivity extends Activity {

    private static final int REQ_PERM = 11;
    private static final int REQ_SRC = 12;
    private static final int REQ_LIST = 13;
    private static final String PREFS = "lx";

    private final List<Track> tracks = new ArrayList<>();
    private ArrayAdapter<String> adapter;
    private TextView statusView;
    private TextView lyricView;
    private Button playBtn;
    private final SeekBar[] bars = new SeekBar[10];
    private final float[] gains = new float[10];
    private final int[] FREQS = {31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000};

    private MediaPlayer mp;
    private Equalizer eq;
    private int cur = -1;
    private LxEngine engine;
    private String engineName = "\u672a\u5bfc\u5165\u97f3\u6e90";
    private String quality = "320k";
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final List<Long> lrcTs = new ArrayList<>();
    private final List<String> lrcTx = new ArrayList<>();
    private int lrcCur = -2;

    private final Runnable ticker = new Runnable() {
        @Override
        public void run() {
            updateLyric();
            ui.postDelayed(this, 250);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        setContentView(buildUi());
        String p = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        if (p != null && new File(p).exists()) {
            engineName = new File(p).getName();
        }
        updateStatus();
        if (Build.VERSION.SDK_INT >= 33) {
            if (checkSelfPermission(Manifest.permission.READ_MEDIA_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{Manifest.permission.READ_MEDIA_AUDIO}, REQ_PERM);
            }
        } else if (checkSelfPermission(Manifest.permission.READ_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.READ_EXTERNAL_STORAGE}, REQ_PERM);
        }
        ui.post(ticker);
        ui.postDelayed(new Runnable() {
            public void run() { autoInbox(); }
        }, 800);
    }

    private View buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(12, 14, 26));
        root.setPadding(dp(10), dp(10), dp(10), dp(10));

        TextView title = new TextView(this);
        title.setText("\u97f3\u6e90\u64ad\u653e\u5668  \u672c\u5730+\u6d1b\u96ea\u97f3\u6e90 \u00b7 10\u6bb5EQ \u00b7 \u6b4c\u8bcd");
        title.setTextColor(Color.rgb(232, 236, 255));
        title.setTextSize(15);
        root.addView(title);

        statusView = new TextView(this);
        statusView.setTextColor(Color.rgb(140, 200, 255));
        statusView.setTextSize(12);
        statusView.setPadding(0, dp(4), 0, dp(4));
        root.addView(statusView);

        LinearLayout row1 = row();
        row1.addView(btn("\u626b\u63cf\u672c\u5730", new View.OnClickListener() {
            public void onClick(View v) { scanLocal(); }
        }));
        row1.addView(btn("\u5bfc\u5165\u97f3\u6e90.js", new View.OnClickListener() {
            public void onClick(View v) { pickFile(REQ_SRC); }
        }));
        row1.addView(btn("\u5bfc\u5165\u6b4c\u5355", new View.OnClickListener() {
            public void onClick(View v) { pickFile(REQ_LIST); }
        }));
        row1.addView(btn("\u6536\u4ef6\u7bb1\u5bfc\u5165", new View.OnClickListener() {
            public void onClick(View v) { autoInbox(); }
        }));
        root.addView(row1);

        LinearLayout row2 = row();
        TextView ql = new TextView(this);
        ql.setText("\u97f3\u8d28 ");
        ql.setTextColor(Color.rgb(200, 200, 220));
        row2.addView(ql);
        Spinner sp = new Spinner(this);
        ArrayAdapter<String> qa = new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item,
                new String[]{"128k", "320k", "flac"});
        sp.setAdapter(qa);
        sp.setSelection(1);
        sp.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            public void onItemSelected(AdapterView<?> p, View v, int i, long id) {
                quality = (String) p.getItemAtPosition(i);
            }
            public void onNothingSelected(AdapterView<?> p) { }
        });
        row2.addView(sp, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        row2.addView(btn("\u4e0b\u8f7d\u5f53\u524d", new View.OnClickListener() {
            public void onClick(View v) { download(); }
        }));
        root.addView(row2);

        ListView list = new ListView(this);
        adapter = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, new ArrayList<String>());
        list.setAdapter(adapter);
        list.setOnItemClickListener(new AdapterView.OnItemClickListener() {
            public void onItemClick(AdapterView<?> p, View v, int i, long id) { play(i); }
        });
        root.addView(list, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        lyricView = new TextView(this);
        lyricView.setTextColor(Color.rgb(120, 230, 240));
        lyricView.setTextSize(16);
        lyricView.setGravity(Gravity.CENTER);
        lyricView.setMinLines(2);
        lyricView.setMaxLines(3);
        root.addView(lyricView);

        LinearLayout row3 = row();
        row3.addView(btn("\u4e0a\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { prev(); }
        }));
        playBtn = btn("\u25b6", new View.OnClickListener() {
            public void onClick(View v) { toggle(); }
        });
        row3.addView(playBtn);
        row3.addView(btn("\u4e0b\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { next(); }
        }));
        root.addView(row3);

        HorizontalScrollView hs = new HorizontalScrollView(this);
        LinearLayout eqRow = row();
        for (int i = 0; i < 10; i++) {
            final int idx = i;
            LinearLayout col = new LinearLayout(this);
            col.setOrientation(LinearLayout.VERTICAL);
            SeekBar sb = new SeekBar(this);
            sb.setMax(240);
            sb.setProgress(120);
            sb.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {
                    gains[idx] = (pr - 120) / 10f;
                    applyEq();
                }
                public void onStartTrackingTouch(SeekBar s) { }
                public void onStopTrackingTouch(SeekBar s) { }
            });
            bars[i] = sb;
            TextView lb = new TextView(this);
            lb.setText(FREQS[i] >= 1000 ? (FREQS[i] / 1000) + "k" : String.valueOf(FREQS[i]));
            lb.setTextColor(Color.rgb(170, 170, 200));
            lb.setTextSize(9);
            lb.setGravity(Gravity.CENTER);
            col.addView(sb, new LinearLayout.LayoutParams(dp(48), dp(90)));
            col.addView(lb, new LinearLayout.LayoutParams(dp(48), ViewGroup.LayoutParams.WRAP_CONTENT));
            eqRow.addView(col);
        }
        hs.addView(eqRow);
        root.addView(hs);

        LinearLayout row4 = row();
        String[] names = {"\u539f\u58f0", "\u6d41\u884c", "\u91cd\u4f4e\u97f3", "\u4eba\u58f0", "\u7535\u5b50"};
        final float[][] presets = {
                {0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
                {2, 3, 1, 0, 0, 1, 2, 3, 3, 2},
                {8, 7, 5, 2, 0, -2, -1, 1, 2, 3},
                {-3, -2, 0, 2, 4, 4, 3, 1, -1, -2},
                {5, 4, 0, -1, 0, 2, 3, 4, 4, 3}
        };
        for (int i = 0; i < names.length; i++) {
            final float[] pr = presets[i];
            row4.addView(btn(names[i], new View.OnClickListener() {
                public void onClick(View v) { applyPreset(pr); }
            }));
        }
        root.addView(row4);

        return root;
    }

    private LinearLayout row() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.HORIZONTAL);
        return l;
    }

    private Button btn(String t, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setTextSize(12);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        return b;
    }

    private int dp(int x) {
        return (int) (x * getResources().getDisplayMetrics().density);
    }

    private void autoInbox() {
        try {
            File dir = new File(getExternalFilesDir(null), "inbox");
            if (!dir.exists()) {
                dir.mkdirs();
                toast("\u6536\u4ef6\u7bb1\uff1a" + dir.getAbsolutePath());
                return;
            }
            File[] fs = dir.listFiles();
            if (fs == null || fs.length == 0) {
                toast("\u6536\u4ef6\u7bb1\u662f\u7a7a\u7684\uff1a" + dir.getAbsolutePath());
                return;
            }
            Arrays.sort(fs, new Comparator<File>() {
                public int compare(File a, File b) {
                    return Long.compare(b.lastModified(), a.lastModified());
                }
            });
            int got = 0;
            int pl = 0;
            for (File f : fs) {
                String n = f.getName().toLowerCase();
                if (n.endsWith(".js")) {
                    File dst = new File(new File(getFilesDir(), "sources"), f.getName());
                    dst.getParentFile().mkdirs();
                    copy(f, dst);
                    if (engine != null) {
                        engine.close();
                        engine = null;
                    }
                    getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("src", dst.getAbsolutePath()).apply();
                    engineName = f.getName();
                    got++;
                } else if (n.endsWith(".json")) {
                    pl += importPlaylistText(readFile(f));
                }
            }
            refresh();
            updateStatus();
            toast("\u6536\u4ef6\u7bb1\uff1a\u97f3\u6e90 " + got + " \u4e2a\uff0c\u6b4c\u66f2 " + pl + " \u9996");
        } catch (Exception e) {
            toast("\u6536\u4ef6\u7bb1\u5bfc\u5165\u5931\u8d25\uff1a" + e.getMessage());
        }
    }

    private void copy(File src, File dst) throws Exception {
        FileInputStream in = new FileInputStream(src);
        FileOutputStream os = new FileOutputStream(dst);
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) os.write(b, 0, n);
        os.close();
        in.close();
    }

    private void applyPreset(float[] pr) {
        for (int i = 0; i < 10; i++) {
            gains[i] = pr[i];
            bars[i].setProgress((int) (120 + pr[i] * 10));
        }
        applyEq();
    }

    private void applyEq() {
        if (eq == null) return;
        try {
            short[] range = eq.getBandLevelRange();
            int n = eq.getNumberOfBands();
            for (short i = 0; i < n; i++) {
                int f = eq.getCenterFreq(i) / 1000;
                int best = 0;
                int bestd = Integer.MAX_VALUE;
                for (int j = 0; j < 10; j++) {
                    int d = Math.abs(FREQS[j] - f);
                    if (d < bestd) {
                        bestd = d;
                        best = j;
                    }
                }
                int lvl = (int) (gains[best] * 100);
                if (lvl > range[1]) lvl = range[1];
                if (lvl < range[0]) lvl = range[0];
                eq.setBandLevel(i, (short) lvl);
            }
            eq.setEnabled(true);
        } catch (Exception ignored) {
        }
    }

    private void scanLocal() {
        tracks.clear();
        String[] cols = {MediaStore.Audio.Media._ID, MediaStore.Audio.Media.TITLE,
                MediaStore.Audio.Media.ARTIST, MediaStore.Audio.Media.ALBUM,
                MediaStore.Audio.Media.DURATION, MediaStore.Audio.Media.DATA};
        Cursor c = null;
        try {
            c = getContentResolver().query(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, cols, null, null,
                    MediaStore.Audio.Media.TITLE);
        } catch (Exception e) {
            toast("\u8bfb\u672c\u5730\u97f3\u4e50\u5931\u8d25\uff1a" + e.getMessage());
        }
        int n = 0;
        if (c != null) {
            while (c.moveToNext() && n < 1000) {
                Track t = new Track();
                long id = c.getLong(0);
                t.title = c.getString(1);
                t.artist = c.getString(2);
                t.album = c.getString(3);
                try {
                    t.path = c.getString(5);
                } catch (Exception ignored) {
                }
                t.online = false;
                t.songmid = "content://media/external/audio/media/" + id;
                t.lrcPath = "";
                if (t.path != null && t.path.length() > 4) {
                    String l = t.path.replaceAll("\\.[^.]*$", ".lrc");
                    if (new File(l).exists()) t.lrcPath = l;
                }
                tracks.add(t);
                n++;
            }
            c.close();
        }
        refresh();
        updateStatus();
        toast("\u672c\u5730\u6b4c\u66f2 " + tracks.size() + " \u9996");
    }

    private void refresh() {
        List<String> s = new ArrayList<>();
        for (Track t : tracks) {
            s.add((t.online ? "[\u97f3\u6e90] " : "[\u672c\u5730] ") + t.display());
        }
        adapter.clear();
        adapter.addAll(s);
        adapter.notifyDataSetChanged();
    }

    private void updateStatus() {
        String now = cur >= 0 && cur < tracks.size() ? tracks.get(cur).display() : "\u672a\u9009\u6b4c";
        statusView.setText("\u97f3\u6e90\uff1a" + engineName + "  |  \u5217\u8868\uff1a" + tracks.size()
                + " \u9996  |  \u8d1f\u8f7d\uff1a" + now);
    }

    private void play(int i) {
        if (i < 0 || i >= tracks.size()) return;
        cur = i;
        Track t = tracks.get(i);
        updateStatus();
        if (t.online) {
            playOnline(t);
        } else {
            startUri(Uri.parse(t.songmid), t);
        }
    }

    private void startUri(Uri uri, Track t) {
        stopPlayer();
        try {
            mp = new MediaPlayer();
            mp.setDataSource(this, uri);
            mp.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                public void onPrepared(MediaPlayer m) {
                    attachEq();
                    m.start();
                    playBtn.setText("\u23f8");
                }
            });
            mp.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
                public void onCompletion(MediaPlayer m) { next(); }
            });
            mp.setOnErrorListener(new MediaPlayer.OnErrorListener() {
                public boolean onError(MediaPlayer m, int w, int e) {
                    toast("\u64ad\u653e\u5931\u8d25 \u4ee3\u7801 " + w + "/" + e);
                    return true;
                }
            });
            mp.prepareAsync();
            loadLrc(t.lrcPath);
        } catch (Exception e) {
            toast("\u6253\u4e0d\u5f00\uff1a" + e.getMessage());
        }
    }

    private void startUrl(String url, final Track t) {
        stopPlayer();
        try {
            mp = new MediaPlayer();
            mp.setDataSource(url);
            mp.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                public void onPrepared(MediaPlayer m) {
                    attachEq();
                    m.start();
                    playBtn.setText("\u23f8");
                    toast("\u5f00\u64ad\uff1a" + t.title);
                }
            });
            mp.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
                public void onCompletion(MediaPlayer m) { next(); }
            });
            mp.setOnErrorListener(new MediaPlayer.OnErrorListener() {
                public boolean onError(MediaPlayer m, int w, int e) {
                    toast("\u5728\u7ebf\u64ad\u653e\u5931\u8d25 " + w + "/" + e);
                    return true;
                }
            });
            mp.prepareAsync();
            loadLrc("");
        } catch (Exception e) {
            toast("\u94fe\u63a5\u65e0\u6cd5\u64ad\u653e\uff1a" + e.getMessage());
        }
    }

    private void playOnline(final Track t) {
        toast("\u89e3\u6790\u4e2d\uff1a" + t.title);
        new Thread(new Runnable() {
            public void run() {
                try {
                    final String url = resolve(t);
                    ui.post(new Runnable() {
                        public void run() { startUrl(url, t); }
                    });
                } catch (final Exception e) {
                    ui.post(new Runnable() {
                        public void run() { toast("\u89e3\u6790\u5931\u8d25\uff1a" + e.getMessage()); }
                    });
                }
            }
        }).start();
    }

    private String resolve(Track t) throws Exception {
        LxEngine e = engine();
        JSONObject mi = new JSONObject();
        mi.put("name", t.title);
        mi.put("singer", t.artist);
        mi.put("source", t.source);
        mi.put("songmid", t.songmid);
        mi.put("interval", t.interval);
        mi.put("albumName", t.album);
        return e.resolveUrl(t.source, mi.toString(), quality);
    }

    private LxEngine engine() throws Exception {
        if (engine != null) return engine;
        String p = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        if (p == null) throw new Exception("\u8fd8\u6ca1\u5bfc\u5165\u6d1b\u96ea\u97f3\u6e90 .js");
        engine = new LxEngine(readFile(new File(p)));
        return engine;
    }

    private void attachEq() {
        try {
            if (eq != null) {
                eq.release();
                eq = null;
            }
            eq = new Equalizer(0, mp.getAudioSessionId());
            eq.setEnabled(true);
            applyEq();
        } catch (Exception ignored) {
        }
    }

    private void stopPlayer() {
        if (mp != null) {
            try {
                mp.stop();
            } catch (Exception ignored) {
            }
            try {
                mp.release();
            } catch (Exception ignored) {
            }
            mp = null;
        }
        if (eq != null) {
            try {
                eq.release();
            } catch (Exception ignored) {
            }
            eq = null;
        }
        if (playBtn != null) playBtn.setText("\u25b6");
        lrcCur = -2;
    }

    private void toggle() {
        if (mp == null) {
            if (cur >= 0) play(cur);
            else if (!tracks.isEmpty()) play(0);
            return;
        }
        try {
            if (mp.isPlaying()) {
                mp.pause();
                playBtn.setText("\u25b6");
            } else {
                mp.start();
                playBtn.setText("\u23f8");
            }
        } catch (Exception ignored) {
        }
    }

    private void next() {
        if (tracks.isEmpty()) return;
        play((cur + 1) % tracks.size());
    }

    private void prev() {
        if (tracks.isEmpty()) return;
        play((cur - 1 + tracks.size()) % tracks.size());
    }

    private void loadLrc(String path) {
        lrcTs.clear();
        lrcTx.clear();
        lrcCur = -2;
        if (lyricView != null) lyricView.setText("");
        if (path == null || path.length() == 0) return;
        File f = new File(path);
        if (!f.exists()) return;
        try {
            BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(f), "UTF-8"));
            String line;
            while ((line = r.readLine()) != null) {
                int a = line.indexOf('[');
                int z = line.indexOf(']');
                if (a < 0 || z <= a) continue;
                String tag = line.substring(a + 1, z);
                String txt = line.substring(z + 1).trim();
                String[] parts = tag.split(":");
                if (parts.length < 2) continue;
                try {
                    long mm = Long.parseLong(parts[0].trim());
                    long ss = (long) (Double.parseDouble(parts[1].trim()) * 1000);
                    lrcTs.add(mm * 60000L + ss);
                    lrcTx.add(txt);
                } catch (Exception ignored) {
                }
            }
            r.close();
        } catch (Exception ignored) {
        }
    }

    private void updateLyric() {
        if (mp == null || lrcTs.isEmpty() || lyricView == null) return;
        try {
            long pos = mp.getCurrentPosition();
            int idx = -1;
            for (int i = 0; i < lrcTs.size(); i++) {
                if (lrcTs.get(i) <= pos) idx = i;
                else break;
            }
            if (idx != lrcCur) {
                lrcCur = idx;
                if (idx >= 0 && idx < lrcTx.size()) {
                    String s = lrcTx.get(idx);
                    String nx = idx + 1 < lrcTx.size() ? lrcTx.get(idx + 1) : "";
                    lyricView.setText(nx.length() > 0 ? s + "\n" + nx : s);
                }
            }
        } catch (Exception ignored) {
        }
    }

    private void download() {
        if (cur < 0 || cur >= tracks.size()) {
            toast("\u5148\u9009\u4e00\u9996\u6b4c");
            return;
        }
        final Track t = tracks.get(cur);
        if (!t.online) {
            toast("\u672c\u5730\u6b4c\u5df2\u5728\u786c\u76d8\uff0c\u65e0\u9700\u4e0b\u8f7d");
            return;
        }
        toast("\u5f00\u59cb\u4e0b\u8f7d\uff1a" + t.title);
        new Thread(new Runnable() {
            public void run() {
                try {
                    String url = resolve(t);
                    File dir = new File(getExternalFilesDir(Environment.DIRECTORY_MUSIC), "\u4e0b\u8f7d");
                    dir.mkdirs();
                    String ext = url.contains(".flac") ? ".flac" : ".mp3";
                    File out = new File(dir, safe(t.title) + " - " + safe(t.artist) + ext);
                    HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                    c.setRequestProperty("User-Agent", "Mozilla/5.0");
                    c.setConnectTimeout(15000);
                    c.connect();
                    InputStream in = c.getInputStream();
                    OutputStream os = new FileOutputStream(out);
                    byte[] buf = new byte[16384];
                    int n;
                    while ((n = in.read(buf)) > 0) os.write(buf, 0, n);
                    os.close();
                    in.close();
                    final String p = out.getAbsolutePath();
                    ui.post(new Runnable() {
                        public void run() { toast("\u5df2\u5b58\uff1a" + p); }
                    });
                } catch (final Exception e) {
                    ui.post(new Runnable() {
                        public void run() { toast("\u4e0b\u8f7d\u5931\u8d25\uff1a" + e.getMessage()); }
                    });
                }
            }
        }).start();
    }

    private void pickFile(int req) {
        Intent it = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        it.addCategory(Intent.CATEGORY_OPENABLE);
        it.setType("*/*");
        try {
            startActivityForResult(it, req);
        } catch (Exception e) {
            toast("\u6253\u4e0d\u5f00\u6587\u4ef6\u9009\u62e9\u5668");
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (res != RESULT_OK || data == null || data.getData() == null) return;
        if (req == REQ_SRC) {
            importSource(data.getData());
        } else if (req == REQ_LIST) {
            try {
                int n = importPlaylistText(readStream(data.getData()));
                refresh();
                updateStatus();
                toast("\u5bfc\u5165 " + n + " \u9996");
            } catch (Exception e) {
                toast("\u6b4c\u5355\u89e3\u6790\u5931\u8d25\uff1a" + e.getMessage());
            }
        }
    }

    private void importSource(Uri uri) {
        try {
            String js = readStream(uri);
            File dir = new File(getFilesDir(), "sources");
            dir.mkdirs();
            String name = uri.getLastPathSegment();
            if (name == null) name = "lx.js";
            name = safe(name);
            if (!name.toLowerCase().endsWith(".js")) name = name + ".js";
            File f = new File(dir, name);
            FileOutputStream os = new FileOutputStream(f);
            os.write(js.getBytes("UTF-8"));
            os.close();
            if (engine != null) {
                engine.close();
                engine = null;
            }
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("src", f.getAbsolutePath()).apply();
            engineName = name;
            updateStatus();
            toast("\u97f3\u6e90\u5df2\u5bfc\u5165\uff1a" + name);
        } catch (Exception e) {
            toast("\u5bfc\u5165\u97f3\u6e90\u5931\u8d25\uff1a" + e.getMessage());
        }
    }

    private int importPlaylistText(String txt) throws Exception {
        JSONArray arr = null;
        String t = txt.trim();
        if (t.startsWith("[")) {
            arr = new JSONArray(t);
        } else {
            JSONObject o = new JSONObject(t);
            JSONObject d = o.optJSONObject("data");
            if (d != null && d.optJSONArray("tracks") != null) arr = d.getJSONArray("tracks");
            else if (o.optJSONArray("tracks") != null) arr = o.getJSONArray("tracks");
        }
        if (arr == null) throw new Exception("\u6ca1\u627e\u5230 tracks \u6570\u7ec4");
        int add = 0;
        for (int i = 0; i < arr.length(); i++) {
            JSONObject s = arr.getJSONObject(i);
            Track t2 = new Track();
            t2.title = s.optString("name", "\u672a\u77e5");
            t2.artist = s.optString("singer", "");
            t2.album = s.optString("albumName", "");
            t2.interval = s.optString("interval", "");
            t2.source = s.optString("source", "");
            t2.songmid = s.optString("songmid", s.optString("songId", ""));
            t2.online = true;
            tracks.add(t2);
            add++;
        }
        return add;
    }

    private String readStream(Uri uri) throws Exception {
        InputStream in = getContentResolver().openInputStream(uri);
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bos.write(b, 0, n);
        in.close();
        return new String(bos.toByteArray(), "UTF-8");
    }

    private String readFile(File f) throws Exception {
        FileInputStream in = new FileInputStream(f);
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bos.write(b, 0, n);
        in.close();
        return new String(bos.toByteArray(), "UTF-8");
    }

    private String safe(String s) {
        if (s == null) return "x";
        return s.replaceAll("[\\\\/:*?\"<>|]", "_").trim();
    }

    private void toast(String s) {
        Toast.makeText(this, s, Toast.LENGTH_SHORT).show();
    }

    @Override
    protected void onDestroy() {
        ui.removeCallbacks(ticker);
        stopPlayer();
        if (engine != null) engine.close();
        super.onDestroy();
    }
}
