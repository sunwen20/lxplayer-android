# -*- coding: utf-8 -*-
"""v5: 酷我歌词带随机 reqId 重试 + 失败兜底走网易同名歌歌词。"""
import io
import os

MAIN = os.path.join("app", "src", "main", "java", "com", "local", "lxplayer", "MainActivity.java")


def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def rep(text, old, new, tag):
    n = text.count(old)
    if n != 1:
        raise SystemExit("marker %s hit %d times" % (tag, n))
    return text.replace(old, new)


m = read(MAIN)

m = rep(m, '''                    if ("kw".equals(t.source)) {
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
                    } else if ("tx".equals(t.source)) {''',
        '''                    if ("kw".equals(t.source)) {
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
                    } else if ("tx".equals(t.source)) {''', "kwlrc")

write(MAIN, m)
print("patch v5 ok")
