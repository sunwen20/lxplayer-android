package com.local.lxplayer;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.Dialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.Typeface;
import android.media.MediaPlayer;
import android.media.audiofx.Equalizer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ScrollView;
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

    private View rootView;

    private static final int REQ_PERM = 11;
    private static final int REQ_SRC = 12;
    private static final int REQ_LIST = 13;
    private static final int REQ_WALL = 14;
    private static final int REQ_CONVERT = 15;
    private static final String PREFS = "lx";

    /** 二级播放页靠它拿播放状态。 */
    public static MainActivity inst;

    private final List<Track> tracks = new ArrayList<>();
    private ArrayAdapter<String> adapter;
    private TextView statusView;
    private TextView lyricView;
    private Button playBtn;
    private Button eqBtn;

    private final float[] gains = new float[10];
    private final SeekBar[] dlgBars = new SeekBar[10];
    private final TextView[] dlgVals = new TextView[10];
    private final int[] FREQS = {31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000};
    private String presetName = "\u539f\u58f0";

    private static MediaPlayer mp;
    private Equalizer eq;
    private int cur = -1;
    private boolean duckResume = false;
    private static int playGen = 0;
    private static final List<MediaPlayer> liveMps = new ArrayList<>();
    private LxEngine engine;
    private String engineName = "\u672a\u5bfc\u5165\u97f3\u6e90";
    private String quality = "320k";
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final List<Long> lrcTs = new ArrayList<>();
    private final List<String> lrcTx = new ArrayList<>();
    private int lrcCur = -2;

    private int tickN = 0;

    private final Runnable ticker = new Runnable() {
        @Override
        public void run() {
            updateLyric();
            tickN++;
            if (tickN % 24 == 0) saveLast();
            ui.postDelayed(this, 250);
        }
    };

    @Override
    protected void onResume() {
        super.onResume();
        IslandService.onUiResume(this);
    }

    @Override
    protected void onPause() {
        super.onPause();
        saveLast();
        IslandService.onUiPause(getApplicationContext());
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        inst = this;
        AudioFocus.init(this);
        CarControl.init(this);
        setContentView(buildUi());
        autoNewDay();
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
        ui.postDelayed(new Runnable() {
            public void run() { askIsland(); }
        }, 1800);
        ui.postDelayed(new Runnable() {
            public void run() { bootResume(); }
        }, 2600);
    }

    private View buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        rootView = root;
        root.setBackgroundDrawable(appBg());
        root.setPadding(dp(12), dp(10), dp(12), dp(10));

        TextView title = new TextView(this);
        title.setText("\u58f0\u5c7f");
        title.setTextColor(Color.rgb(232, 236, 255));
        title.setTextSize(18);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(title);
        final long[] taps = new long[]{0L, 0L};
        title.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                long n = System.currentTimeMillis();
                if (n - taps[0] < 900L) taps[1]++;
                else taps[1] = 1L;
                taps[0] = n;
                if (taps[1] >= 3L) {
                    taps[1] = 0L;
                    taps[0] = 0L;
                    toggleDirect();
                }
            }
        });

        statusView = new TextView(this);
        statusView.setTextColor(Color.rgb(140, 200, 255));
        statusView.setTextSize(12);
        statusView.setPadding(0, dp(3), 0, dp(6));
        root.addView(statusView);

        LinearLayout rowS = row();
        Button sb = btn("\ud83d\udd0d  \u641c\u7d22\u5728\u7ebf\u6b4c\u66f2", new View.OnClickListener() {
            public void onClick(View v) { showSearch(); }
        });
        sb.setTextSize(15);
        rowS.addView(sb, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)));
        root.addView(rowS);

        LinearLayout row1 = row();
        row1.addView(btn("\u626b\u63cf\u672c\u5730", new View.OnClickListener() {
            public void onClick(View v) { scanLocal(); }
        }), lp1());
        row1.addView(btn("\u97f3\u6e90\u7ba1\u7406", new View.OnClickListener() {
            public void onClick(View v) { showSources(); }
        }), lp1());
        row1.addView(btn("\u5bfc\u5165\u6b4c\u5355", new View.OnClickListener() {
            public void onClick(View v) { pickFile(REQ_LIST); }
        }), lp1());
        row1.addView(btn("\u6536\u4ef6\u7bb1", new View.OnClickListener() {
            public void onClick(View v) { autoInbox(); }
        }), lp1());
        root.addView(row1);

        LinearLayout row2 = row();
        TextView ql = new TextView(this);
        ql.setText("\u97f3\u8d28");
        ql.setTextColor(Color.rgb(200, 200, 220));
        ql.setTextSize(13);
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
        row2.addView(sp, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 0.7f));

        eqBtn = btn("\u97f3\u6548\uff1a" + presetName, new View.OnClickListener() {
            public void onClick(View v) { showEq(); }
        });
        eqBtn.setTextSize(14);
        row2.addView(eqBtn, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1.2f));

        row2.addView(btn("\u4e0b\u8f7d\u5f53\u524d", new View.OnClickListener() {
            public void onClick(View v) { download(); }
        }), lp1());
        root.addView(row2);

        LinearLayout row2b = row();
        row2b.addView(btn("🔥  今日新歌", new View.OnClickListener() {
            public void onClick(View v) { loadNewSongs(); }
        }), lp1());
        row2b.addView(btn("🖼  换壁纸", new View.OnClickListener() {
            public void onClick(View v) { showWall(); }
        }), lp1());
        row2b.addView(btn("⚙  设置", new View.OnClickListener() {
            public void onClick(View v) { showSettings(); }
        }), lp1());
        root.addView(row2b);

        ListView list = new ListView(this);
        adapter = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, new ArrayList<String>());
        list.setAdapter(adapter);
        list.setBackgroundColor(0x73060A16);
        list.setOnItemClickListener(new AdapterView.OnItemClickListener() {
            public void onItemClick(AdapterView<?> p, View v, int i, long id) { playFromList(i); }
        });
        root.addView(list, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        lyricView = new TextView(this);
        lyricView.setTextColor(Color.rgb(120, 230, 240));
        lyricView.setTextSize(17);
        lyricView.setGravity(Gravity.CENTER);
        lyricView.setMinLines(2);
        lyricView.setMaxLines(3);
        lyricView.setPadding(0, dp(8), 0, dp(8));
        root.addView(lyricView);
        lyricView.setText("\u70b9\u6b64\u770b\u5927\u5b57\u6b4c\u8bcd");
        lyricView.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                if (nowTrack() == null) {
                    toast("\u5148\u70b9\u4e00\u9996\u6b4c");
                    return;
                }
                try {
                    startActivity(new Intent(MainActivity.this, LyricsActivity.class));
                } catch (Exception ignored) {
                }
            }
        });

        LinearLayout row3 = row();
        row3.addView(btn("\u4e0a\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { prev(); }
        }), lp1());
        playBtn = btn("\u25b6  \u64ad\u653e", new View.OnClickListener() {
            public void onClick(View v) { toggle(); }
        });
        LinearLayout.LayoutParams pb = new LinearLayout.LayoutParams(0, dp(52), 1.4f);
        row3.addView(playBtn, pb);
        row3.addView(btn("\u4e0b\u4e00\u9996", new View.OnClickListener() {
            public void onClick(View v) { next(); }
        }), lp1());
        root.addView(row3);

        return root;
    }

    private LinearLayout.LayoutParams lp1() {
        return new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
    }

    private LinearLayout row() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }

    private Button btn(String t, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(t);
        b.setTextSize(13);
        b.setAllCaps(false);
        b.setTextColor(Color.rgb(228, 234, 250));
        b.setPadding(dp(10), dp(4), dp(10), dp(4));
        b.setBackground(roundBg(0xC21A2038, 0x2EFFFFFF, dp(14)));
        b.setOnClickListener(l);
        return b;
    }

    private GradientDrawable roundBg(int fill, int stroke, float r) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(fill);
        g.setCornerRadius(r);
        if (stroke != 0) g.setStroke(dp(1), stroke);
        return g;
    }

    private Drawable appBg() {
        File f = new File(getFilesDir(), "wall.jpg");
        Drawable under = null;
        if (f.exists()) {
            try {
                BitmapFactory.Options o = new BitmapFactory.Options();
                o.inSampleSize = 2;
                android.graphics.Bitmap bm = BitmapFactory.decodeFile(f.getAbsolutePath(), o);
                if (bm != null) under = new BitmapDrawable(getResources(), bm);
            } catch (Throwable ignored) {
            }
        }
        boolean custom = under != null;
        if (!custom) {
            under = new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                    new int[]{0xFF06080F, 0xFF131130, 0xFF24102C});
        }
        Drawable scrim = new ColorDrawable(custom ? 0xA6060A16 : 0x00000000);
        return new LayerDrawable(new Drawable[]{under, scrim});
    }

    private void showWall() {
        final Dialog d = new Dialog(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(20, 23, 38));
        root.setPadding(dp(16), dp(14), dp(16), dp(14));
        TextView t = new TextView(this);
        t.setText("更换壁纸");
        t.setTextColor(Color.rgb(236, 240, 255));
        t.setTextSize(16);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(t);
        TextView tip = new TextView(this);
        tip.setText("选一张图片做主页面背景，会自动压暗保证文字清楚");
        tip.setTextColor(Color.rgb(150, 160, 190));
        tip.setTextSize(12);
        tip.setPadding(0, dp(6), 0, dp(12));
        root.addView(tip);
        LinearLayout r1 = row();
        r1.addView(btn("选图片", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickImage();
            }
        }), lp1());
        r1.addView(btn("恢复默认", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                try {
                    new File(getFilesDir(), "wall.jpg").delete();
                } catch (Throwable ignored) {
                }
                if (rootView != null) rootView.setBackgroundDrawable(appBg());
                toast("已恢复默认背景");
            }
        }), lp1());
        root.addView(r1);
        LinearLayout r2 = row();
        r2.addView(btn("关闭", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }), lp1());
        root.addView(r2);
        d.setContentView(root);
        d.show();
    }

    private void pickImage() {
        Intent it = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        it.addCategory(Intent.CATEGORY_OPENABLE);
        it.setType("image/*");
        try {
            startActivityForResult(it, REQ_WALL);
        } catch (Exception e) {
            toast("打不开图片选择器");
        }
    }

    private void importWall(Uri uri) {
        try {
            InputStream is = getContentResolver().openInputStream(uri);
            android.graphics.Bitmap bm = BitmapFactory.decodeStream(is);
            if (is != null) is.close();
            if (bm == null) {
                toast("这张图读不了");
                return;
            }
            int max = 2200;
            int w = bm.getWidth();
            int h = bm.getHeight();
            float k = 1f;
            if (w > max || h > max) k = Math.min((float) max / w, (float) max / h);
            if (k < 1f) {
                bm = android.graphics.Bitmap.createScaledBitmap(bm,
                        Math.max(1, (int) (w * k)), Math.max(1, (int) (h * k)), true);
            }
            FileOutputStream os = new FileOutputStream(new File(getFilesDir(), "wall.jpg"));
            bm.compress(android.graphics.Bitmap.CompressFormat.JPEG, 88, os);
            os.close();
            if (rootView != null) rootView.setBackgroundDrawable(appBg());
            toast("壁纸已更换");
        } catch (Exception e) {
            toast("设置壁纸失败：" + e.getMessage());
        }
    }

    private String todayStamp() {
        return new java.text.SimpleDateFormat("yyyyMMdd", java.util.Locale.CHINA)
                .format(new java.util.Date());
    }

    private void autoNewDay() {
        ui.postDelayed(new Runnable() {
            public void run() {
                if (tracks.isEmpty()) loadNewSongs();
            }
        }, 1200);
    }

    private void loadNewSongs() {
        toast("正在拉取今日新歌…");
        new Thread(new Runnable() {
            public void run() {
                final List<Track> got = new ArrayList<>();
                try {
                    String body = httpGetText("https://music.163.com/api/playlist/detail?id=3779629",
                            "https://music.163.com/");
                    JSONObject res = new JSONObject(body).optJSONObject("result");
                    JSONArray arr = res == null ? null : res.optJSONArray("tracks");
                    for (int i = 0; arr != null && i < arr.length() && i < 80; i++) {
                        JSONObject o = arr.getJSONObject(i);
                        Track t = new Track();
                        t.online = true;
                        t.source = "wy";
                        t.songmid = o.optString("id", "");
                        t.title = o.optString("name", "");
                        JSONArray ar = o.optJSONArray("artists");
                        if (ar != null && ar.length() > 0) t.artist = ar.getJSONObject(0).optString("name", "");
                        JSONObject al = o.optJSONObject("album");
                        if (al != null) {
                            t.album = al.optString("name", "");
                            t.pic = al.optString("picUrl", "");
                        }
                        long dt = o.optLong("duration", 0L);
                        if (dt > 0L) {
                            int sec = (int) (dt / 1000L);
                            t.interval = String.format("%02d:%02d", sec / 60, sec % 60);
                        }
                        if (o.optInt("fee", 0) == 1) continue;
                        if (t.title.length() > 0 && t.songmid.length() > 0) got.add(t);
                    }
                } catch (Throwable ignored) {
                }
                ui.post(new Runnable() {
                    public void run() {
                        if (got.isEmpty()) {
                            toast("拉取失败，稍后再试一次");
                            return;
                        }
                        cur = -1;
                        tracks.clear();
                        tracks.addAll(got);
                        refresh();
                        updateStatus();
                        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                                .putString("newday", todayStamp()).apply();
                        toast("今日新歌 " + got.size() + " 首，点一首就能听");
                    }
                });
            }
        }).start();
    }

    private int dp(int x) {
        return (int) (x * getResources().getDisplayMetrics().density);
    }

    private void showSearch() {
        final EditText et = new EditText(this);
        et.setHint("\u6b4c\u540d \u6216 \u6b4c\u624b\uff0c\u4f8b\uff1a\u6674\u5929 \u5468\u6770\u4f26");
        et.setSingleLine(true);
        et.setTextColor(Color.rgb(230, 235, 255));
        et.setHintTextColor(Color.rgb(120, 130, 155));
        et.setText(getSharedPreferences(PREFS, MODE_PRIVATE).getString("kw", ""));
        new AlertDialog.Builder(this)
                .setTitle("\u5728\u7ebf\u641c\u7d22\uff08\u9177\u6211 / QQ / \u7f51\u6613 / \u9177\u72d7\uff09")
                .setView(et)
                .setPositiveButton("\u641c\u7d22", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) {
                        doSearch(et.getText().toString().trim());
                    }
                })
                .setNegativeButton("\u53d6\u6d88", null)
                .show();
    }

    private void doSearch(final String kw) {
        if (kw.length() == 0) {
            toast("\u5148\u8f93\u5165\u5173\u952e\u8bcd");
            return;
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("kw", kw).apply();
        toast("\u641c\u7d22\u4e2d\uff1a" + kw);
        new Thread(new Runnable() {
            public void run() {
                final List<Track> r = SearchApi.searchAll(kw);
                ui.post(new Runnable() {
                    public void run() {
                        if (r == null || r.isEmpty()) {
                            toast("\u6ca1\u641c\u5230\uff0c\u6362\u4e2a\u5173\u952e\u8bcd\u6216\u68c0\u67e5\u7f51\u7edc");
                            return;
                        }
                        stopPlayer();
                        cur = -1;
                        tracks.clear();
                        tracks.addAll(r);
                        refresh();
                        updateStatus();
                        toast("\u641c\u5230 " + r.size() + " \u9996\uff0c\u70b9\u4e00\u9996\u64ad\u653e");
                    }
                });
            }
        }).start();
    }

    /** \u67e5\u770b / \u5207\u6362 / \u5bfc\u5165\u97f3\u6e90\u3002 */
    private void showSources() {
        final Dialog d = new Dialog(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(18, 20, 34));
        root.setPadding(dp(14), dp(12), dp(14), dp(12));

        TextView t = new TextView(this);
        t.setText("\u97f3\u6e90\u7ba1\u7406");
        t.setTextColor(Color.rgb(235, 240, 255));
        t.setTextSize(17);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(t);

        TextView tip = new TextView(this);
        tip.setText("\u70b9\u4e00\u4e2a\u5373\u5207\u6362\u97f3\u6e90\uff1b\u4e5f\u53ef\u4ee5\u5bfc\u5165\u65b0\u7684 .js");
        tip.setTextColor(Color.rgb(150, 160, 190));
        tip.setTextSize(12);
        tip.setPadding(0, dp(6), 0, dp(8));
        root.addView(tip);

        String curSrc = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        File dir = new File(getFilesDir(), "sources");
        File[] fs = dir.listFiles();
        if (fs == null) fs = new File[0];
        Arrays.sort(fs, new Comparator<File>() {
            public int compare(File a, File b) { return a.getName().compareToIgnoreCase(b.getName()); }
        });

        ScrollView sv = new ScrollView(this);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        sv.addView(box);
        int listH = fs.length == 0 ? dp(86) : Math.min(dp(300), fs.length * dp(48) + dp(10));
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, listH));

        if (fs.length == 0) {
            TextView e = new TextView(this);
            e.setText("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\u3002\u70b9\u4e0b\u9762\u5bfc\u5165\u4e00\u4e2a .js \u5373\u53ef\u5f00\u59cb\u542c\u6b4c\u3002");
            e.setTextColor(Color.rgb(180, 190, 215));
            e.setTextSize(13);
            e.setPadding(0, dp(10), 0, dp(10));
            box.addView(e);
        }
        for (final File f : fs) {
            boolean on = curSrc != null && curSrc.equals(f.getAbsolutePath());
            Button b = btn((on ? "\u2714  " : "") + f.getName() + "    " + (f.length() / 1024) + " KB", new View.OnClickListener() {
                public void onClick(View v) {
                    useSource(f);
                    d.dismiss();
                }
            });
            b.setTextSize(14);
            b.setGravity(Gravity.LEFT | Gravity.CENTER_VERTICAL);
            box.addView(b, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(48)));
        }

        LinearLayout rowA = row();
        rowA.addView(btn("\u5bfc\u5165\u65b0\u97f3\u6e90", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_SRC);
            }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        rowA.addView(btn("🔄  音源转换", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_CONVERT);
            }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        root.addView(rowA);

        root.addView(btn("\u5173\u95ed", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }), new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(44)));

        d.setContentView(root);
        try {
            d.getWindow().setBackgroundDrawableResource(android.R.color.transparent);
            d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        } catch (Exception ignored) {
        }
        d.show();
    }

    private void useSource(File f) {
        try {
            if (engine != null) {
                engine.close();
                engine = null;
            }
        } catch (Exception ignored) {
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("src", f.getAbsolutePath()).apply();
        engineName = f.getName();
        updateStatus();
        toast("\u5df2\u5207\u6362\u97f3\u6e90\uff1a" + f.getName());
    }

    private void clearSource() {
        try {
            if (engine != null) {
                engine.close();
                engine = null;
            }
        } catch (Exception ignored) {
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().remove("src").apply();
        engineName = "\u672a\u5bfc\u5165\u97f3\u6e90";
        updateStatus();
    }

    private boolean directOn() {
        return getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("direct", false);
    }

    private void toggleDirect() {
        boolean v = !directOn();
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("direct", v).apply();
        updateStatus();
    }

    private void showEq() {
        final Dialog d = new Dialog(this, android.R.style.Theme_Material_NoActionBar_Fullscreen);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(10, 12, 24));
        root.setPadding(dp(20), dp(14), dp(20), dp(14));

        LinearLayout head = row();
        TextView t = new TextView(this);
        t.setText("\u97f3\u6548\u8c03\u8282 \u00b7 10 \u6bb5\u5747\u8861\u5668");
        t.setTextColor(Color.rgb(235, 240, 255));
        t.setTextSize(19);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        head.addView(t, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        head.addView(btn("\u5173\u95ed", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }));
        root.addView(head);

        String[] names = {"\u539f\u58f0", "\u6d41\u884c", "\u91cd\u4f4e\u97f3", "\u4eba\u58f0", "\u7535\u5b50"};
        final float[][] presets = {
                {0, 0, 0, 0, 0, 0, 0, 0, 0, 0},
                {2, 3, 1, 0, 0, 1, 2, 3, 3, 2},
                {8, 7, 5, 2, 0, -2, -1, 1, 2, 3},
                {-3, -2, 0, 2, 4, 4, 3, 1, -1, -2},
                {5, 4, 0, -1, 0, 2, 3, 4, 4, 3}
        };
        LinearLayout ps = row();
        for (int i = 0; i < names.length; i++) {
            final float[] pr = presets[i];
            final String nm = names[i];
            ps.addView(btn(nm, new View.OnClickListener() {
                public void onClick(View v) { applyPreset(pr, nm); }
            }), lp1());
        }
        root.addView(ps);

        ScrollView sv = new ScrollView(this);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(0, dp(6), 0, dp(6));
        for (int i = 0; i < 10; i++) {
            final int idx = i;
            LinearLayout r = row();
            r.setPadding(0, dp(4), 0, dp(4));

            TextView f = new TextView(this);
            f.setText(FREQS[i] >= 1000 ? (FREQS[i] / 1000) + " kHz" : FREQS[i] + " Hz");
            f.setTextColor(Color.rgb(180, 190, 215));
            f.setTextSize(14);
            f.setWidth(dp(95));
            r.addView(f);

            SeekBar sbar = new SeekBar(this);
            sbar.setMax(240);
            sbar.setProgress((int) (120 + gains[i] * 10));
            sbar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                public void onProgressChanged(SeekBar s, int pr, boolean fromUser) {
                    gains[idx] = (pr - 120) / 10f;
                    if (dlgVals[idx] != null) dlgVals[idx].setText(fmt(gains[idx]));
                    presetName = "\u81ea\u5b9a\u4e49";
                    if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);
                    applyEq();
                }
                public void onStartTrackingTouch(SeekBar s) { }
                public void onStopTrackingTouch(SeekBar s) { }
            });
            dlgBars[i] = sbar;
            r.addView(sbar, new LinearLayout.LayoutParams(0, dp(66), 1f));

            TextView v2 = new TextView(this);
            v2.setText(fmt(gains[i]));
            v2.setTextColor(Color.rgb(120, 230, 240));
            v2.setTextSize(14);
            v2.setGravity(Gravity.END);
            v2.setWidth(dp(92));
            dlgVals[i] = v2;
            r.addView(v2);

            box.addView(r);
            View line = new View(this);
            line.setBackgroundColor(Color.rgb(32, 36, 56));
            box.addView(line, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(1)));
        }
        sv.addView(box);
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        TextView tip = new TextView(this);
        tip.setText("\u5de6\u4f4e\u97f3 \u2192 \u53f3\u9ad8\u97f3\uff0c\u62d6\u52a8\u5373\u65f6\u751f\u6548\uff08\u00b112 dB\uff09");
        tip.setTextColor(Color.rgb(130, 140, 165));
        tip.setTextSize(12);
        tip.setGravity(Gravity.CENTER);
        root.addView(tip);

        d.setContentView(root);
        d.show();
    }

    private String fmt(float db) {
        return String.format("%+.1f dB", db);
    }

    private void applyPreset(float[] pr, String nm) {
        for (int i = 0; i < 10; i++) {
            gains[i] = pr[i];
            if (dlgBars[i] != null) dlgBars[i].setProgress((int) (120 + pr[i] * 10));
            if (dlgVals[i] != null) dlgVals[i].setText(fmt(pr[i]));
        }
        presetName = nm;
        if (eqBtn != null) eqBtn.setText("\u97f3\u6548\uff1a" + presetName);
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

    private void autoInbox() {
        try {
            File dir = new File(getExternalFilesDir(null), "inbox");
            if (!dir.exists()) {
                dir.mkdirs();
                toast("\u6536\u4ef6\u7bb1\u5df2\u5efa\uff1a" + dir.getAbsolutePath());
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

    /** 按 歌名+歌手 去重，保留靠前的一条。 */
    private void dedupe() {
        if (tracks.size() < 2) return;
        java.util.HashSet<String> seen = new java.util.HashSet<>();
        List<Track> out = new ArrayList<>();
        Track keep = (cur >= 0 && cur < tracks.size()) ? tracks.get(cur) : null;
        for (int i = 0; i < tracks.size(); i++) {
            Track t = tracks.get(i);
            String k = (t.title == null ? "" : t.title.trim().toLowerCase()) + "|"
                    + (t.artist == null ? "" : t.artist.trim().toLowerCase());
            if (seen.contains(k)) continue;
            seen.add(k);
            out.add(t);
        }
        if (out.size() != tracks.size()) {
            tracks.clear();
            tracks.addAll(out);
            cur = keep == null ? -1 : out.indexOf(keep);
        }
    }

    private void refresh() {
        dedupe();
        List<String> s = new ArrayList<>();
        for (Track t : tracks) {
            String tag = t.online ? "[" + (t.source == null || t.source.length() == 0 ? "\u5728\u7ebf" : t.source) + "] " : "[\u672c\u5730] ";
            s.add(tag + t.display());
        }
        adapter.clear();
        adapter.addAll(s);
        adapter.notifyDataSetChanged();
    }

    private void updateStatus() {
        String now = cur >= 0 && cur < tracks.size() ? tracks.get(cur).display() : "\u672a\u9009\u6b4c";
        statusView.setText("\u97f3\u6e90\uff1a" + engineName + "   \u00b7   \u5217\u8868 " + tracks.size()
                + " \u9996   \u00b7   " + now);
    }

    /** 列表点击：开始播放并进入二级页。 */
    private void playFromList(int i) {
        play(i);
        try {
            startActivity(new Intent(this, NowPlayingActivity.class));
        } catch (Exception ignored) {
        }
    }

    /** 干掉进程里所有残留播放器，保证同一时刻只有一首在唱。 */
    private static void killAll() {
        List<MediaPlayer> all;
        synchronized (liveMps) {
            all = new ArrayList<>(liveMps);
            liveMps.clear();
        }
        if (mp != null && !all.contains(mp)) all.add(mp);
        mp = null;
        for (int i = 0; i < all.size(); i++) {
            MediaPlayer p = all.get(i);
            try { p.stop(); } catch (Throwable ignored) {}
            try { p.release(); } catch (Throwable ignored) {}
        }
    }

    private void play(int i) {
        if (i < 0 || i >= tracks.size()) return;
        killAll();
        cur = i;
        final int gen = ++playGen;
        Track t = tracks.get(i);
        updateStatus();
        saveLast();
        if (t.online) {
            playOnline(t, gen);
        } else {
            startUri(Uri.parse(t.songmid), t);
        }
    }

    private void startUri(Uri uri, Track t) {
        stopPlayer();
        try {
            mp = new MediaPlayer();
            synchronized (liveMps) { liveMps.add(mp); }
            mp.setDataSource(this, uri);
            mp.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                public void onPrepared(MediaPlayer m) {
                    if (m != mp) return;
                    attachEq();
                    AudioFocus.request();
                    m.start();
                    applyPendingSeek(m);
                    CarControl.setPlaying(true, t);
                    playBtn.setText("\u23f8  \u6682\u505c");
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
            loadLocalLrcOrMatch(t);
        } catch (Exception e) {
            toast("\u6253\u4e0d\u5f00\uff1a" + e.getMessage());
        }
    }

    private void startUrl(String url, final Track t) {
        stopPlayer();
        try {
            mp = new MediaPlayer();
            synchronized (liveMps) { liveMps.add(mp); }
            mp.setDataSource(url);
            mp.setOnPreparedListener(new MediaPlayer.OnPreparedListener() {
                public void onPrepared(MediaPlayer m) {
                    if (m != mp) return;
                    attachEq();
                    AudioFocus.request();
                    m.start();
                    applyPendingSeek(m);
                    CarControl.setPlaying(true, t);
                    playBtn.setText("\u23f8  \u6682\u505c");
                    toast("\u5f00\u64ad\uff1a" + t.title);
                    saveLast();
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
        } catch (Exception e) {
            toast("\u94fe\u63a5\u65e0\u6cd5\u64ad\u653e\uff1a" + e.getMessage());
        }
    }

    private void playOnline(final Track t, final int gen) {
        toast("解析中：" + t.title);
        loadOnlineLrc(t);
        new Thread(new Runnable() {
            public void run() {
                try {
                    final String url = resolve(t);
                    ui.post(new Runnable() {
                        public void run() {
                            if (gen != playGen) return;
                            startUrl(url, t);
                        }
                    });
                } catch (final Exception e) {
                    ui.post(new Runnable() {
                        public void run() {
                            if (gen != playGen) return;
                            toast("解析失败：" + e.getMessage());
                        }
                    });
                }
            }
        }).start();
    }

    private String wyFree(String mid) {
        try {
            HttpURLConnection c = (HttpURLConnection)
                    new URL("https://music.163.com/song/media/outer/url?id=" + mid + ".mp3").openConnection();
            c.setInstanceFollowRedirects(false);
            c.setRequestProperty("User-Agent", "Mozilla/5.0");
            c.setConnectTimeout(8000);
            c.setReadTimeout(8000);
            int code = c.getResponseCode();
            String loc = c.getHeaderField("Location");
            c.disconnect();
            if (code >= 300 && code < 400 && loc != null && loc.length() > 10) return loc;
        } catch (Throwable ignored) {
        }
        return null;
    }

    private synchronized String resolve(Track t) throws Exception {
        if ("wy".equals(t.source)) {
            String wu = wyFree(t.songmid);
            if (wu != null) return wu;
        }
        String sp = getSharedPreferences(PREFS, MODE_PRIVATE).getString("src", null);
        if (sp == null || !new File(sp).exists()) {
            if (directOn()) {
                String d = LxEngine.direct(t.source, t.songmid, quality);
                if (d != null) {
                    return d;
                }
            }
            throw new Exception("\u8fd8\u6ca1\u5bfc\u5165\u97f3\u6e90\uff1a\u5148\u5728\u201c\u97f3\u6e90\u7ba1\u7406\u201d\u91cc\u5bfc\u5165\u4e00\u4e2a .js");
        }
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
        AudioFocus.abandon();
        killAll();
        if (eq != null) {
            try { eq.release(); } catch (Exception ignored) {}
            eq = null;
        }
        if (playBtn != null) playBtn.setText("▶  播放");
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
                AudioFocus.abandon();
                mp.pause();
                CarControl.setPlaying(false, nowTrack());
                playBtn.setText("\u25b6  \u7ee7\u7eed");
            } else {
                AudioFocus.request();
                mp.start();
                CarControl.setPlaying(true, nowTrack());
                playBtn.setText("\u23f8  \u6682\u505c");
            }
        } catch (Exception ignored) {
        }
    }

    private void focusPause() {
        try {
            if (mp != null && mp.isPlaying()) {
                duckResume = true;
                mp.pause();
                CarControl.setPlaying(false, null);
                playBtn.setText("\u25b6  \u7ee7\u7eed");
            }
        } catch (Throwable ignored) {}
    }

    private void focusResume() {
        if (!duckResume) return;
        duckResume = false;
        try {
            if (mp != null && !mp.isPlaying()) {
                AudioFocus.request();
                mp.start();
                CarControl.setPlaying(true, nowTrack());
                playBtn.setText("\u23f8  \u6682\u505c");
            }
        } catch (Throwable ignored) {}
    }

    public static void sFocusPause() {
        if (inst != null) inst.focusPause();
    }

    public static void sFocusResume() {
        if (inst != null) inst.focusResume();
    }

    /** 车机 / 方向盘回调：只有本 App 是当前媒体会话时才动手。 */
    public static void sCarPlay() {
        if (inst != null) inst.carPlay();
    }

    public static void sCarPause() {
        if (inst != null) inst.carPause();
    }

    public static void sCarNext() {
        if (inst != null) inst.carNext();
    }

    public static void sCarPrev() {
        if (inst != null) inst.carPrev();
    }

    /** 别的播放器抢走焦点：立刻退出方向盘的接管。 */
    public static void sCarYield() {
        CarControl.setActive(false);
    }

    private void next() {
        if (tracks.isEmpty()) return;
        play((cur + 1) % tracks.size());
    }

    private void prev() {
        if (tracks.isEmpty()) return;
        play((cur - 1 + tracks.size()) % tracks.size());
    }

    private void carPlay() {
        if (!CarControl.isActive()) return;
        try {
            if (mp != null && !mp.isPlaying()) {
                AudioFocus.request();
                mp.start();
                CarControl.setPlaying(true, nowTrack());
                playBtn.setText("\u23f8  \u6682\u505c");
            } else if (mp == null && !tracks.isEmpty()) {
                play(cur >= 0 ? cur : 0);
            }
        } catch (Throwable ignored) {
        }
    }

    private void carPause() {
        try {
            if (mp != null && mp.isPlaying()) {
                mp.pause();
                CarControl.setPlaying(false, null);
                playBtn.setText("\u25b6  \u7ee7\u7eed");
            }
        } catch (Throwable ignored) {
        }
    }

    private void carNext() {
        if (CarControl.isActive()) next();
    }

    private void carPrev() {
        if (CarControl.isActive()) prev();
    }

    @Override
    public boolean onKeyDown(int code, android.view.KeyEvent e) {
        if (CarControl.isActive()) {
            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE) {
                if (isPlayingNow()) carPause(); else carPlay();
                return true;
            }
            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY) { carPlay(); return true; }
            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PAUSE) { carPause(); return true; }
            if (code == android.view.KeyEvent.KEYCODE_MEDIA_NEXT) { carNext(); return true; }
            if (code == android.view.KeyEvent.KEYCODE_MEDIA_PREVIOUS) { carPrev(); return true; }
        }
        return super.onKeyDown(code, e);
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

    /** 在线歌拉歌词：酷我（多次重试，接口常返回空）/ QQ / 网易。 */
    private void loadOnlineLrc(final Track t) {
        lrcTs.clear();
        lrcTx.clear();
        lrcCur = -2;
        if (lyricView != null) lyricView.setText("");
        final List<Long> ts = new ArrayList<>();
        final List<String> tx = new ArrayList<>();
        new Thread(new Runnable() {
            public void run() {
                try {
                    if ("kw".equals(t.source)) {
                        JSONArray l = null;
                        for (int k = 0; k < 14 && l == null; k++) {
                            try {
                                String rid = Integer.toHexString((int) (System.nanoTime() & 0x7fffffff))
                                        + Integer.toHexString(k * 7919 + 13);
                                String body = httpGetText("https://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId="
                                        + t.songmid + "&httpsStatus=1&reqId=" + rid, "https://m.kuwo.cn/");
                                JSONObject d = new JSONObject(body).optJSONObject("data");
                                JSONArray r = d == null ? null : d.optJSONArray("lrclist");
                                if (r != null && r.length() > 0) l = r;
                            } catch (Exception ignored) {
                            }
                            if (l == null) Thread.sleep(300);
                        }
                        if (l != null) {
                            for (int i = 0; i < l.length(); i++) {
                                JSONObject s = l.getJSONObject(i);
                                double sec = s.optDouble("time", -1);
                                if (sec < 0) continue;
                                ts.add((long) (sec * 1000));
                                tx.add(s.optString("lineLyric", ""));
                            }
                        } else {
                            try {
                                String q = Uri.encode((t.title == null ? "" : t.title) + " "
                                        + (t.artist == null ? "" : t.artist));
                                String body2 = httpGetText("https://music.163.com/api/search/get/web?s=" + q
                                        + "&type=1&limit=1&offset=0", "https://music.163.com/");
                                JSONObject rs = new JSONObject(body2).optJSONObject("result");
                                JSONArray sg = rs == null ? null : rs.optJSONArray("songs");
                                if (sg != null && sg.length() > 0) {
                                    String sid = sg.getJSONObject(0).optString("id", "");
                                    if (sid.length() > 0) {
                                        String body3 = httpGetText("https://music.163.com/api/song/lyric?id="
                                                + sid + "&lv=1&kv=1&tv=-1", "https://music.163.com/");
                                        JSONObject l3 = new JSONObject(body3).optJSONObject("lrc");
                                        parseLrcText(l3 == null ? "" : l3.optString("lyric", ""), ts, tx);
                                    }
                                }
                            } catch (Exception ignored) {
                            }
                        }
                    } else if ("tx".equals(t.source)) {
                        String body = httpGetText("https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid="
                                + t.songmid + "&format=json&nobase64=1&g_tk=5381", "https://y.qq.com/");
                        parseLrcText(new JSONObject(body).optString("lyric", ""), ts, tx);
                    } else if ("wy".equals(t.source)) {
                        String body = httpGetText("https://music.163.com/api/song/lyric?id="
                                + t.songmid + "&lv=1&kv=1&tv=-1", "https://music.163.com/");
                        JSONObject l2 = new JSONObject(body).optJSONObject("lrc");
                        parseLrcText(l2 == null ? "" : l2.optString("lyric", ""), ts, tx);
                    }
                } catch (Exception ignored) {
                }
                ui.post(new Runnable() {
                    public void run() {
                        if (cur < 0 || cur >= tracks.size() || tracks.get(cur) != t) return;
                        lrcTs.clear();
                        lrcTs.addAll(ts);
                        lrcTx.clear();
                        lrcTx.addAll(tx);
                        lrcCur = -2;
                    }
                });
            }
        }).start();
    }

    private void parseLrcText(String text, List<Long> ts, List<String> tx) {
        if (text == null) return;
        String[] rows = text.split("\n");
        for (String row : rows) {
            String line = row.trim();
            int p = 0;
            List<Long> times = new ArrayList<>();
            while (p < line.length() && line.charAt(p) == '[') {
                int z = line.indexOf(']', p);
                if (z < 0) break;
                String tag = line.substring(p + 1, z);
                String[] parts = tag.split(":");
                if (parts.length >= 2) {
                    try {
                        long mm = Long.parseLong(parts[0].trim());
                        long ss = (long) (Double.parseDouble(parts[1].trim()) * 1000);
                        times.add(mm * 60000L + ss);
                    } catch (Exception ignored) {
                    }
                }
                p = z + 1;
            }
            if (times.isEmpty()) continue;
            String body = line.substring(p).trim();
            for (Long tm : times) {
                ts.add(tm);
                tx.add(body);
            }
        }
    }

    private String httpGetText(String u, String referer) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
        c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13; OPD2409) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36");
        if (referer != null) c.setRequestProperty("Referer", referer);
        c.setConnectTimeout(8000);
        c.setReadTimeout(10000);
        c.setInstanceFollowRedirects(true);
        InputStream in = c.getInputStream();
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] b = new byte[8192];
        int n;
        while ((n = in.read(b)) > 0) bos.write(b, 0, n);
        in.close();
        c.disconnect();
        return new String(bos.toByteArray(), "UTF-8");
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

    // ==== 供二级播放页调用 ====
    public Track nowTrack() {
        return cur >= 0 && cur < tracks.size() ? tracks.get(cur) : null;
    }

    public boolean isPlayingNow() {
        try {
            return mp != null && mp.isPlaying();
        } catch (Exception e) {
            return false;
        }
    }

    public int posNow() {
        try {
            return mp == null ? 0 : mp.getCurrentPosition();
        } catch (Exception e) {
            return 0;
        }
    }

    public int durNow() {
        try {
            return mp == null ? 0 : mp.getDuration();
        } catch (Exception e) {
            return 0;
        }
    }

    public void uiToggle() {
        toggle();
    }

    public void uiNext() {
        next();
    }

    public void uiPrev() {
        prev();
    }

    public void uiSeek(int ms) {
        try {
            if (mp != null) mp.seekTo(ms);
        } catch (Exception ignored) {
        }
    }

    public List<Long> lrcTimes() {
        if ((lrcTs == null || lrcTs.isEmpty()) && !lrcTx.isEmpty()) {
            List<Long> gen = new ArrayList<>();
            int dur = durNow();
            int n = lrcTx.size();
            long step = dur > 5000 ? (long) (dur / (n + 1)) : 3500L;
            for (int i = 0; i < n; i++) gen.add(i * step);
            return gen;
        }
        return lrcTs;
    }

    public List<String> lrcLines() {
        return lrcTx;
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

    // ==================== 设置 / 开机续播 ====================

    private int pendingSeek = 0;

    private void applyPendingSeek(MediaPlayer m) {
        if (m == null || pendingSeek <= 0) { pendingSeek = 0; return; }
        try { m.seekTo(pendingSeek); } catch (Throwable ignored) {}
        pendingSeek = 0;
    }

    private void saveLast() {
        Track t = nowTrack();
        if (t == null || t.title == null || t.title.length() == 0) return;
        try {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                    .putString("lastTitle", t.title)
                    .putString("lastArtist", t.artist == null ? "" : t.artist)
                    .putString("lastSource", t.source == null ? "" : t.source)
                    .putString("lastMid", t.songmid == null ? "" : t.songmid)
                    .putString("lastPic", t.pic == null ? "" : t.pic)
                    .putString("lastLrc", t.lrcPath == null ? "" : t.lrcPath)
                    .putBoolean("lastOnline", t.online)
                    .putInt("lastPos", posNow())
                    .apply();
        } catch (Throwable ignored) {}
    }

    /** 开机被拉起后：如果开了"续播"，接着放关机前那首。 */
    private void bootResume() {
        Intent it = getIntent();
        if (it == null || !it.getBooleanExtra("fromBoot", false)) return;
        SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
        if (!p.getBoolean("bootPlay", false)) return;
        String mid = p.getString("lastMid", "");
        String title = p.getString("lastTitle", "");
        if (mid == null || mid.length() == 0 || title == null || title.length() == 0) return;
        if (!tracks.isEmpty()) return;
        Track t = new Track();
        t.title = title;
        t.artist = p.getString("lastArtist", "");
        t.source = p.getString("lastSource", "");
        t.songmid = mid;
        t.pic = p.getString("lastPic", "");
        t.lrcPath = p.getString("lastLrc", "");
        t.online = p.getBoolean("lastOnline", true);
        tracks.add(t);
        refresh();
        pendingSeek = p.getInt("lastPos", 0);
        toast("续播：" + t.display());
        play(0);
    }

    private android.widget.CheckBox checkRow(String text, boolean on) {
        android.widget.CheckBox c = new android.widget.CheckBox(this);
        c.setText(text);
        c.setTextColor(Color.rgb(226, 232, 250));
        c.setTextSize(14);
        c.setChecked(on);
        c.setPadding(0, dp(8), 0, dp(8));
        return c;
    }

    private void showSettings() {
        final Dialog d = new Dialog(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(18, 20, 34));
        root.setPadding(dp(16), dp(14), dp(16), dp(14));

        TextView t = new TextView(this);
        t.setText("设置");
        t.setTextColor(Color.rgb(235, 240, 255));
        t.setTextSize(17);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(t);

        TextView tip = new TextView(this);
        tip.setText("开机相关功能还要在系统设置里给声屿开“自启动/后台运行”，否则会被拦。");
        tip.setTextColor(Color.rgb(150, 160, 190));
        tip.setTextSize(12);
        tip.setPadding(0, dp(6), 0, dp(8));
        root.addView(tip);

        final SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);

        final android.widget.CheckBox c1 = checkRow("开机自启（开机后自动打开声屿）", p.getBoolean("bootStart", false));
        c1.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("bootStart", v).apply();
                toast(v ? "开机自启已打开" : "开机自启已关闭");
            }
        });
        root.addView(c1);

        final android.widget.CheckBox c2 = checkRow("开机续播（接着放关机前的歌）", p.getBoolean("bootPlay", false));
        c2.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("bootPlay", v).apply();
                toast(v ? "开机续播已打开" : "开机续播已关闭");
            }
        });
        root.addView(c2);

        final android.widget.CheckBox c3 = checkRow("本地歌没歌词时自动联网匹配", p.getBoolean("onlineLrc", true));
        c3.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("onlineLrc", v).apply();
            }
        });
        root.addView(c3);

        final android.widget.CheckBox c4 = checkRow("车机 / 方向盘方控（播放、上一曲、下一曲）",
                p.getBoolean("bydKeys", true));
        c4.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            public void onCheckedChanged(android.widget.CompoundButton b, boolean v) {
                p.edit().putBoolean("bydKeys", v).apply();
                CarControl.setEnabled(v);
                toast(v ? "方向盘方控已打开" : "方向盘方控已关闭");
            }
        });
        root.addView(c4);

        LinearLayout rowB = row();
        rowB.addView(btn("音源转换", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                pickFile(REQ_CONVERT);
            }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        rowB.addView(btn("关闭", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        root.addView(rowB);

        d.setContentView(root);
        try {
            d.getWindow().setBackgroundDrawableResource(android.R.color.transparent);
            d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        } catch (Exception ignored) {
        }
        d.show();
    }

    // ==================== 本地歌：在线匹配歌词 ====================

    private void loadLocalLrcOrMatch(Track t) {
        loadLrc(t.lrcPath);
        if (!lrcTs.isEmpty()) return;
        File c = lrcCacheFile(t);
        if (c != null && c.exists() && c.length() > 8) {
            loadLrc(c.getAbsolutePath());
            if (!lrcTs.isEmpty()) return;
        }
        autoMatchLrc(t);
    }

    private File lrcCacheFile(Track t) {
        try {
            File dir = new File(getFilesDir(), "lrc");
            dir.mkdirs();
            String k = (t.title == null ? "" : t.title) + "_" + (t.artist == null ? "" : t.artist);
            k = safe(k);
            if (k.length() > 90) k = k.substring(0, 90);
            if (k.length() == 0) k = "untitled";
            return new File(dir, k + ".lrc");
        } catch (Throwable e) {
            return null;
        }
    }

    private static String cleanQuery(String s) {
        if (s == null) return "";
        String r = s;
        r = r.replaceAll("(?i)\\.(mp3|flac|m4a|wav|ape|ogg|aac)$", " ");
        r = r.replaceAll("[\\[（(【].{0,40}?[\\]）)】]", " ");
        r = r.replaceAll("(?i)(feat\\.?|ft\\.|live|remix|mv|hq|hires|ost|伴奏|纯音乐|完整版|高音质|无损|铃声|dj版|女声版|男声版)", " ");
        r = r.replaceAll("[-_/|~]+", " ");
        r = r.replaceAll("\\s+", " ").trim();
        return r;
    }

    private void autoMatchLrc(final Track t) {
        if (t == null || t.online) return;
        if (!getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("onlineLrc", true)) return;
        final String kw = (cleanQuery(t.title) + " " + cleanQuery(t.artist)).trim();
        if (kw.length() == 0) return;
        final int gen = playGen;
        new Thread(new Runnable() {
            public void run() {
                String text = null;
                String from = "";
                try {
                    text = matchWy(kw);
                    if (text != null && text.trim().length() > 20) from = "网易云";
                    else text = null;
                } catch (Throwable ignored) {
                }
                if (text == null) {
                    try {
                        text = matchTx(kw);
                        if (text != null && text.trim().length() > 20) from = "QQ音乐";
                        else text = null;
                    } catch (Throwable ignored) {
                    }
                }
                if (text == null) return;
                try {
                    File c = lrcCacheFile(t);
                    if (c != null) {
                        FileOutputStream os = new FileOutputStream(c);
                        os.write(text.getBytes("UTF-8"));
                        os.close();
                    }
                } catch (Throwable ignored) {
                }
                final List<Long> ts = new ArrayList<>();
                final List<String> tx = new ArrayList<>();
                parseLrcText(text, ts, tx);
                if (ts.isEmpty()) return;
                final String ffrom = from;
                ui.post(new Runnable() {
                    public void run() {
                        if (gen != playGen) return;
                        Track n = nowTrack();
                        if (n == null || !t.title.equals(n.title)) return;
                        lrcTs.clear();
                        lrcTs.addAll(ts);
                        lrcTx.clear();
                        lrcTx.addAll(tx);
                        lrcCur = -2;
                        toast("歌词已在线匹配（" + ffrom + "）");
                    }
                });
            }
        }).start();
    }

    private String matchWy(String kw) throws Exception {
        String u = "https://music.163.com/api/search/get/web?s=" + Uri.encode(kw) + "&type=1&limit=5&offset=0";
        String body = httpGetText(u, "https://music.163.com/");
        JSONObject r = new JSONObject(body).optJSONObject("result");
        JSONArray arr = r == null ? null : r.optJSONArray("songs");
        if (arr == null) return null;
        for (int i = 0; i < arr.length() && i < 5; i++) {
            JSONObject s = arr.optJSONObject(i);
            if (s == null) continue;
            String id = s.optString("id", "");
            if (id.length() == 0) continue;
            String b2 = httpGetText("https://music.163.com/api/song/lyric?id=" + id + "&lv=1&kv=1&tv=-1", "https://music.163.com/");
            JSONObject l = new JSONObject(b2).optJSONObject("lrc");
            String text = l == null ? "" : l.optString("lyric", "");
            if (text != null && text.trim().length() > 20) return text;
        }
        return null;
    }

    private String matchTx(String kw) throws Exception {
        String u = "https://c.y.qq.com/soso/fcgi-bin/client_search_cmp?w=" + Uri.encode(kw) + "&format=json&n=5&p=1&cr=1&t=0";
        String body = httpGetText(u, "https://y.qq.com/");
        JSONObject d0 = new JSONObject(body).optJSONObject("data");
        JSONObject so = d0 == null ? null : d0.optJSONObject("song");
        JSONArray arr = so == null ? null : so.optJSONArray("list");
        if (arr == null) return null;
        for (int i = 0; i < arr.length() && i < 5; i++) {
            JSONObject s = arr.optJSONObject(i);
            if (s == null) continue;
            String mid = s.optString("songmid", "");
            if (mid.length() == 0) continue;
            String b2 = httpGetText("https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?songmid=" + mid + "&format=json&nobase64=1&g_tk=5381", "https://y.qq.com/portal/player.html");
            String text = new JSONObject(b2).optString("lyric", "");
            if (text != null && text.trim().length() > 20) return text;
        }
        return null;
    }

    // ==================== 洛雪音源 → 本机音源 ====================

    private void convertSource(final Uri uri) {
        toast("正在转换音源…");
        new Thread(new Runnable() {
            public void run() {
                String raw = null;
                try {
                    raw = readStream(uri);
                } catch (Throwable e) {
                    final String m = e.getMessage();
                    ui.post(new Runnable() {
                        public void run() { toast("读不到文件：" + m); }
                    });
                    return;
                }
                if (raw == null || raw.trim().length() == 0) {
                    ui.post(new Runnable() {
                        public void run() { toast("文件是空的"); }
                    });
                    return;
                }
                String conv = SourceConverter.convert(raw);
                String name = uri.getLastPathSegment();
                if (name == null) name = "converted.js";
                name = safe(name);
                if (name.toLowerCase().endsWith(".js")) name = name.substring(0, name.length() - 3);
                File dir = new File(getFilesDir(), "sources");
                dir.mkdirs();
                final File f = new File(dir, name + "_conv.js");
                try {
                    FileOutputStream os = new FileOutputStream(f);
                    os.write(conv.getBytes("UTF-8"));
                    os.close();
                } catch (Throwable e) {
                    final String m = e.getMessage();
                    ui.post(new Runnable() {
                        public void run() { toast("写入失败：" + m); }
                    });
                    return;
                }
                String status;
                String srcName = name;
                String platforms = "未声明";
                LxEngine eng = null;
                try {
                    eng = new LxEngine(conv);
                    String info = eng.initedInfo();
                    if (info == null || info.length() < 3) {
                        status = "源没有上报初始化（可用性未知）";
                    } else {
                        status = "初始化成功";
                        try {
                            JSONObject o = new JSONObject(info);
                            if (o.optString("name", "").length() > 0) srcName = o.optString("name");
                            JSONObject sc = o.optJSONObject("sources");
                            if (sc != null && sc.length() > 0) {
                                StringBuilder pbd = new StringBuilder();
                                java.util.Iterator<String> kit = sc.keys();
                                while (kit.hasNext()) {
                                    if (pbd.length() > 0) pbd.append(", ");
                                    pbd.append(kit.next());
                                }
                                platforms = pbd.toString();
                            }
                        } catch (Throwable ignored) {
                        }
                    }
                } catch (Throwable e) {
                    status = "初始化失败：" + e;
                } finally {
                    try { if (eng != null) eng.close(); } catch (Throwable ignored) {}
                }
                final String fstatus = status;
                final String fname = srcName;
                final String fplat = platforms;
                ui.post(new Runnable() {
                    public void run() { showConvertResult(f, fname, fstatus, fplat); }
                });
            }
        }).start();
    }

    private void showConvertResult(final File f, String name, String status, String platforms) {
        final Dialog d = new Dialog(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(18, 20, 34));
        root.setPadding(dp(16), dp(14), dp(16), dp(14));

        TextView t = new TextView(this);
        t.setText("音源转换完成");
        t.setTextColor(Color.rgb(235, 240, 255));
        t.setTextSize(17);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        root.addView(t);

        TextView info = new TextView(this);
        info.setText("源名：" + name + "\n自检：" + status + "\n支持平台：" + platforms
                + "\n已保存：" + f.getName());
        info.setTextColor(Color.rgb(200, 208, 230));
        info.setTextSize(13);
        info.setPadding(0, dp(8), 0, dp(10));
        root.addView(info);

        LinearLayout rowC = row();
        rowC.addView(btn("用这个音源", new View.OnClickListener() {
            public void onClick(View v) {
                d.dismiss();
                useSource(f);
            }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        rowC.addView(btn("关闭", new View.OnClickListener() {
            public void onClick(View v) { d.dismiss(); }
        }), new LinearLayout.LayoutParams(0, dp(44), 1f));
        root.addView(rowC);

        d.setContentView(root);
        try {
            d.getWindow().setBackgroundDrawableResource(android.R.color.transparent);
            d.getWindow().setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        } catch (Exception ignored) {
        }
        d.show();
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
        if (req == REQ_WALL) {
            importWall(data.getData());
            return;
        }
        if (req == REQ_SRC) {
            importSource(data.getData());
        } else if (req == REQ_CONVERT) {
            convertSource(data.getData());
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

    private void askIsland() {
        if (Build.VERSION.SDK_INT < 23) return;
        if (getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("islandAsk", false)) return;
        try {
            if (Settings.canDrawOverlays(this)) return;
        } catch (Throwable t) {
            return;
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("islandAsk", true).apply();
        new AlertDialog.Builder(this)
                .setTitle("\u60ac\u6d6e\u6b4c\u8bcd")
                .setMessage("\u5207\u51fa\u754c\u9762\u540e\u4f1a\u5728\u5c4f\u5e55\u9876\u90e8\u663e\u793a\u6b4c\u8bcd\uff0c"
                        + "\u70b9\u4e00\u4e0b\u5c31\u80fd\u4e0a\u4e00\u9996 / \u64ad\u653e / \u4e0b\u4e00\u9996\u3002\n"
                        + "\u9700\u8981\u5f00\u542f\u300c\u663e\u793a\u5728\u5176\u4ed6\u5e94\u7528\u4e0a\u5c42\u300d\u6743\u9650\u3002")
                .setPositiveButton("\u53bb\u5f00\u542f", new DialogInterface.OnClickListener() {
                    public void onClick(DialogInterface d, int w) {
                        try {
                            startActivity(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                    Uri.parse("package:" + getPackageName())));
                        } catch (Exception ignored) {
                        }
                    }
                })
                .setNegativeButton("\u4ee5\u540e\u518d\u8bf4", null)
                .show();
    }

    // ==== 供悬浮歌词调用 ====
    public String lrcNow() {
        if (lrcCur >= 0 && lrcCur < lrcTx.size()) {
            String s = lrcTx.get(lrcCur);
            if (s != null && s.trim().length() > 0) return s.trim();
        }
        return "";
    }

    public static boolean hasTrack() {
        return inst != null && inst.nowTrack() != null;
    }

    public static String sLrc() {
        return inst == null ? "" : inst.lrcNow();
    }

    public static String sTitle() {
        if (inst == null) return "";
        Track t = inst.nowTrack();
        if (t == null) return "";
        String s = t.title == null ? "" : t.title;
        if (t.artist != null && t.artist.length() > 0) s = s + " - " + t.artist;
        return s;
    }

    public static boolean sPlaying() {
        return inst != null && inst.isPlayingNow();
    }

    public static void sToggle() {
        if (inst != null) inst.toggle();
    }

    public static void sNext() {
        if (inst != null) inst.next();
    }

    public static void sPrev() {
        if (inst != null) inst.prev();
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
        if (inst == this) inst = null;
        super.onDestroy();
    }
}
