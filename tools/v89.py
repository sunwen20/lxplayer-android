import io, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MA = os.path.join(ROOT, 'app/src/main/java/com/local/lxplayer/MainActivity.java')
IS = os.path.join(ROOT, 'app/src/main/java/com/local/lxplayer/IslandService.java')
VC = os.path.join(ROOT, 'app/src/main/java/com/local/lxplayer/VoiceCtl.java')
GR = os.path.join(ROOT, 'app/build.gradle')


def rd(p):
    with io.open(p, encoding='utf-8') as f:
        return f.read()


def wr(p, s):
    with io.open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def sub(text, old, new, name):
    if old not in text:
        print('MISS ' + name)
        sys.exit(1)
    if text.count(old) != 1:
        print('DUP %s x%d' % (name, text.count(old)))
        sys.exit(1)
    return text.replace(old, new, 1)


# ---------------- MainActivity ----------------
ma = rd(MA)

ma = sub(ma,
         "    private static final float[] VZ_B = new float[VZ_N];\n"
         "    private static volatile boolean vzLive;\n"
         "    private static volatile boolean vzAttached;",
         "    private static final float[] VZ_B = new float[VZ_N];\n"
         "    private static volatile boolean vzLive;\n"
         "    private static volatile boolean vzAttached;\n"
         "    private static volatile long vzLast;\n"
         "    private static int vzTries;\n"
         "    private final Handler vizH = new Handler(Looper.getMainLooper());",
         'vz-fields')

ma = sub(ma,
         "    private void pushFft(byte[] fft, int rate) {\n"
         "        if (fft == null || fft.length < 64) return;",
         "    private void pushFft(byte[] fft, int rate) {\n"
         "        if (fft == null || fft.length < 64) return;\n"
         "        vzLast = android.os.SystemClock.elapsedRealtime();",
         'vz-stamp')

ma = sub(ma,
         "    private void startViz() {\n"
         "        stopViz();",
         "    private void startViz() {\n"
         "        stopViz();\n"
         "        vzLast = 0L;",
         'vz-start-reset')

ma = sub(ma,
         "            vizV = null;\n"
         "            vzLive = false;\n"
         "            vzAttached = false;\n"
         "        }\n"
         "    }\n"
         "\n"
         "    private void stopViz() {\n"
         "        vzLive = false;\n"
         "        vzAttached = false;",
         "            vizV = null;\n"
         "            vzLive = false;\n"
         "            vzAttached = false;\n"
         "        }\n"
         "        vizWatch();\n"
         "    }\n"
         "\n"
         "    private void stopViz() {\n"
         "        if (vizH != null) vizH.removeCallbacksAndMessages(null);\n"
         "        vzLive = false;\n"
         "        vzAttached = false;",
         'vz-stop')

ma = sub(ma,
         "    /** 给 IslandService 取频谱：能取到就代表这次律动走播放会话，不用开麦。 */\n"
         "    public static float[] vizBands() {\n"
         "        return vzLive ? VZ_B : null;\n"
         "    }\n"
         "\n"
         "    public static boolean vizHave() {\n"
         "        return vzAttached;\n"
         "    }",
         "    /** v89: Visualizer 挂上了但一直没回调（部分 ROM 会话不开采）也算不可用。 */\n"
         "    public static boolean vizFresh() {\n"
         "        return vzLive && vzLast > 0L\n"
         "                && android.os.SystemClock.elapsedRealtime() - vzLast < 1600L;\n"
         "    }\n"
         "\n"
         "    /** 给 IslandService 取频谱：能取到就代表这次律动走播放会话，不用开麦。 */\n"
         "    public static float[] vizBands() {\n"
         "        return vizFresh() ? VZ_B : null;\n"
         "    }\n"
         "\n"
         "    public static boolean vizHave() {\n"
         "        return vzAttached && vizFresh();\n"
         "    }\n"
         "\n"
         "    /** v89: 频谱看门狗——挂上却 6 秒无数据就重建，连试两次还不行就交给麦克风兜底。 */\n"
         "    private void vizWatch() {\n"
         "        if (vizH == null) return;\n"
         "        vizH.removeCallbacks(vizTick);\n"
         "        vizH.postDelayed(vizTick, 6000);\n"
         "    }\n"
         "\n"
         "    private final Runnable vizTick = new Runnable() {\n"
         "        public void run() {\n"
         "            try {\n"
         "                if (!getSharedPreferences(PREFS, MODE_PRIVATE)\n"
         "                        .getBoolean(\"screen_light\", false)) return;\n"
         "                boolean playing = false;\n"
         "                try { playing = mp != null && mp.isPlaying(); } catch (Throwable ignored) {}\n"
         "                if (!playing) { vizH.postDelayed(this, 3000); return; }\n"
         "                if (vizFresh()) { vzTries = 0; vizH.postDelayed(this, 6000); return; }\n"
         "                if (vzTries < 2) { vzTries++; startViz(); return; }\n"
         "                vzTries = 0;\n"
         "                stopViz();\n"
         "            } catch (Throwable ignored) {\n"
         "            }\n"
         "        }\n"
         "    };",
         'vz-bands')

ma = sub(ma,
         "                    startViz();\n"
         "                    toast(\"屏幕律动已打开\"",
         "                    vzTries = 0;\n"
         "                    startViz();\n"
         "                    toast(\"屏幕律动已打开\"",
         'vz-toggle')

wr(MA, ma)

# ---------------- VoiceCtl ----------------
vc = rd(VC)

vc = sub(vc,
         "import android.content.Intent;",
         "import android.content.Intent;\nimport android.content.pm.ResolveInfo;\nimport android.content.pm.ServiceInfo;",
         'vc-import')

start = vc.index('    static void describe(Context c, final TextView out) {')
end = vc.index('    /** 讯飞语音下载入口', start)
new_describe = (
    '    /** v89: 改同步枚举 TTS 引擎 + 3 秒超时，避免卡在「正在枚举…」。 */\n'
    '    static void describe(Context c, final TextView out) {\n'
    '        final String rec = SpeechRecognizer.isRecognitionAvailable(c)\n'
    '                ? "可用" : "不可用（需装讯飞语音+ 等识别服务）";\n'
    '        StringBuilder b = new StringBuilder();\n'
    '        b.append("语音识别服务：").append(rec);\n'
    '        b.append("\\n\\nTTS 引擎：");\n'
    '        boolean any = false;\n'
    '        try {\n'
    '            List<ResolveInfo> rs = c.getPackageManager().queryIntentServices(\n'
    '                    new Intent("android.intent.action.TTS_SERVICE"), 0);\n'
    '            if (rs != null) {\n'
    '                for (ResolveInfo ri : rs) {\n'
    '                    ServiceInfo si = ri.serviceInfo;\n'
    '                    if (si == null) continue;\n'
    '                    CharSequence lab = null;\n'
    '                    try { lab = si.loadLabel(c.getPackageManager()); } catch (Throwable ignored) {}\n'
    '                    b.append("\\n· ").append(lab == null || lab.length() == 0 ? si.packageName : lab.toString())\n'
    '                            .append("  ").append(si.packageName);\n'
    '                    any = true;\n'
    '                }\n'
    '            }\n'
    '        } catch (Throwable x) {\n'
    '            b.append("枚举失败 ").append(x.getMessage());\n'
    '        }\n'
    '        if (!any) b.append("没有可用引擎（建议装讯飞语音+ 或 Google TTS）");\n'
    '        final String head = b.toString();\n'
    '        final String tail = "\\n初始化：检测中…（最多等 3 秒）";\n'
    '        out.setText(head + tail);\n'
    '        final Handler h = new Handler(Looper.getMainLooper());\n'
    '        final boolean[] done = new boolean[1];\n'
    '        final Runnable to = new Runnable() {\n'
    '            public void run() {\n'
    '                if (done[0]) return;\n'
    '                done[0] = true;\n'
    '                try {\n'
    '                    out.setText(head + "\\n初始化：无响应（系统 TTS 服务没回调，常见于精简 ROM；装了讯飞语音+ 后再试）");\n'
    '                } catch (Throwable ignored) {\n'
    '                }\n'
    '            }\n'
    '        };\n'
    '        h.postDelayed(to, 3000);\n'
    '        try {\n'
    '            ttsProbe = new TextToSpeech(c, new TextToSpeech.OnInitListener() {\n'
    '                public void onInit(int st) {\n'
    '                    if (done[0]) return;\n'
    '                    done[0] = true;\n'
    '                    try {\n'
    '                        out.setText(head + "\\n初始化："\n'
    '                                + (st == TextToSpeech.SUCCESS ? "成功" : "失败(" + st + ")"));\n'
    '                    } catch (Throwable ignored) {\n'
    '                    }\n'
    '                    try {\n'
    '                        if (ttsProbe != null) ttsProbe.shutdown();\n'
    '                    } catch (Throwable ignored) {\n'
    '                    }\n'
    '                }\n'
    '            });\n'
    '        } catch (Throwable x) {\n'
    '            done[0] = true;\n'
    '            out.setText(head + "\\n初始化：检测失败 " + x.getMessage());\n'
    '        }\n'
    '    }\n'
    '\n'
)
vc = vc[:start] + new_describe + vc[end:]
wr(VC, vc)

# ---------------- version ----------------
gr = rd(GR)
gr = sub(gr, 'versionCode 61', 'versionCode 62', 'code')
gr = re.sub(r'versionName "7\.1"', 'versionName "7.2"', gr, count=1)
wr(GR, gr)

print('v89 ok')
