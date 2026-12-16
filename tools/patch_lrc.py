# -*- coding: utf-8 -*-
# 把 MainActivity.loadOnlineLrc 换成带重试的版本（酷我歌词接口经常返回 data:null）
import io
import sys

P = 'app/src/main/java/com/local/lxplayer/MainActivity.java'
s = io.open(P, encoding='utf-8').read()

if 'for (int k = 0; k < 8 && l == null; k++)' in s:
    print('already patched')
    sys.exit(0)

mark = s.index('/** \u5728\u7ebf\u6b4c\u62c9\u6b4c\u8bcd')
a = s.rindex('\n', 0, mark) + 1
b = s.index('    private void parseLrcText')

NEW = u'''    /** \u5728\u7ebf\u6b4c\u62c9\u6b4c\u8bcd\uff1a\u9177\u6211\uff08\u591a\u6b21\u91cd\u8bd5\uff0c\u63a5\u53e3\u5e38\u8fd4\u56de\u7a7a\uff09/ QQ / \u7f51\u6613\u3002 */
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
                        for (int k = 0; k < 8 && l == null; k++) {
                            try {
                                String body = httpGetText("https://m.kuwo.cn/newh5/singles/songinfoandlrc?musicId="
                                        + t.songmid + "&httpsStatus=1", "https://m.kuwo.cn/");
                                JSONObject d = new JSONObject(body).optJSONObject("data");
                                JSONArray r = d == null ? null : d.optJSONArray("lrclist");
                                if (r != null && r.length() > 0) l = r;
                            } catch (Exception ignored) {
                            }
                            if (l == null) Thread.sleep(250);
                        }
                        if (l != null) {
                            for (int i = 0; i < l.length(); i++) {
                                JSONObject s = l.getJSONObject(i);
                                double sec = s.optDouble("time", -1);
                                if (sec < 0) continue;
                                ts.add((long) (sec * 1000));
                                tx.add(s.optString("lineLyric", ""));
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

'''

io.open(P, 'w', encoding='utf-8').write(s[:a] + NEW + s[b:])
print('patched at', a, b)
