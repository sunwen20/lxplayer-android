package com.local.lxplayer;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.List;

/** 自带搜索：直接调各平台公开搜索接口（多数音源脚本只实现 musicUrl，不实现 search）。 */
public class SearchApi {

    private static final String TAG = "LXSearch";

    private static String get(String url, String referer) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) LXPlayer/1.4");
        if (referer != null) c.setRequestProperty("Referer", referer);
        c.setConnectTimeout(8000);
        c.setReadTimeout(10000);
        int code = c.getResponseCode();
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        if (in != null) {
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) bos.write(b, 0, n);
            in.close();
        }
        c.disconnect();
        return new String(bos.toByteArray(), "UTF-8");
    }

    private static Track mk(String source, String mid, String name, String singer, String album) {
        Track t = new Track();
        t.online = true;
        t.source = source;
        t.songmid = mid;
        t.title = name;
        t.artist = singer;
        t.album = album == null ? "" : album;
        t.interval = "";
        return t;
    }

    /** 酷我返回的是 120/s4s51/16/xxx.jpg 这种短路径，换成 500 大图。 */
    private static String cover(String shortPath) {
        if (shortPath == null) return "";
        String p = shortPath.replace("&nbsp;", "").trim();
        if (p.length() == 0) return "";
        int i = p.indexOf('/');
        if (i > 0 && p.substring(0, i).matches("[0-9]+")) {
            p = "500/" + p.substring(i + 1);
        }
        if (p.startsWith("http")) return p;
        return "https://img1.kuwo.cn/star/albumcover/" + p;
    }

    public static List<Track> qq(String kw) {
        List<Track> out = new ArrayList<>();
        try {
            String u = "https://c.y.qq.com/splcloud/fcgi-bin/smartbox_new.fcg?key="
                    + URLEncoder.encode(kw, "UTF-8") + "&format=json&inCharset=utf8&outCharset=utf-8";
            JSONObject o = new JSONObject(get(u, "https://y.qq.com/"));
            JSONArray list = o.optJSONObject("data").optJSONObject("song").optJSONArray("itemlist");
            if (list == null) return out;
            for (int i = 0; i < list.length(); i++) {
                JSONObject s = list.getJSONObject(i);
                out.add(mk("tx", s.optString("mid"), s.optString("name"), s.optString("singer"), ""));
            }
        } catch (Exception e) {
            Log.w(TAG, "qq: " + e.getMessage());
        }
        return out;
    }

    public static List<Track> kw(String kw) {
        List<Track> out = new ArrayList<>();
        try {
            String u = "http://search.kuwo.cn/r.s?all=" + URLEncoder.encode(kw, "UTF-8")
                    + "&ft=music&client=kt&pn=0&rn=20&rformat=json&encoding=utf8";
            String body = get(u, "http://www.kuwo.cn/").replace("&nbsp;", " ");
            JSONObject o = new JSONObject(body);
            JSONArray list = o.optJSONArray("abslist");
            if (list == null) return out;
            for (int i = 0; i < list.length(); i++) {
                JSONObject s = list.getJSONObject(i);
                String rid = s.optString("MUSICRID", "").replace("MUSIC_", "");
                Track t = mk("kw", rid, unesc(s.optString("SONGNAME")), unesc(s.optString("ARTIST")), "");
                t.pic = cover(s.optString("web_albumpic_short", ""));
                out.add(t);
            }
        } catch (Exception e) {
            Log.w(TAG, "kw: " + e.getMessage());
        }
        return out;
    }

    public static List<Track> wy(String kw) {
        List<Track> out = new ArrayList<>();
        try {
            String u = "https://music.163.com/api/search/get/web?s=" + URLEncoder.encode(kw, "UTF-8")
                    + "&type=1&offset=0&limit=20";
            JSONObject o = new JSONObject(get(u, "https://music.163.com/"));
            JSONObject res = o.optJSONObject("result");
            JSONArray list = res == null ? null : res.optJSONArray("songs");
            if (list == null) return out;
            for (int i = 0; i < list.length(); i++) {
                JSONObject s = list.getJSONObject(i);
                StringBuilder ar = new StringBuilder();
                JSONArray artists = s.optJSONArray("artists");
                if (artists != null) {
                    for (int j = 0; j < artists.length(); j++) {
                        if (j > 0) ar.append("/");
                        ar.append(artists.getJSONObject(j).optString("name"));
                    }
                }
                JSONObject al = s.optJSONObject("album");
                Track t = mk("wy", s.optString("id"), s.optString("name"), ar.toString(), al == null ? "" : al.optString("name"));
                if (al != null) t.pic = al.optString("picUrl", "");
                out.add(t);
            }
        } catch (Exception e) {
            Log.w(TAG, "wy: " + e.getMessage());
        }
        return out;
    }

    public static List<Track> kg(String kw) {
        List<Track> out = new ArrayList<>();
        try {
            String u = "http://mobilecdn.kugou.com/api/v3/search/song?format=json&keyword="
                    + URLEncoder.encode(kw, "UTF-8") + "&page=1&pagesize=20";
            JSONObject o = new JSONObject(get(u, null));
            JSONObject d = o.optJSONObject("data");
            JSONArray list = d == null ? null : d.optJSONArray("info");
            if (list == null) return out;
            for (int i = 0; i < list.length(); i++) {
                JSONObject s = list.getJSONObject(i);
                out.add(mk("kg", s.optString("hash"), s.optString("songname"), s.optString("singername"), s.optString("album_name")));
            }
        } catch (Exception e) {
            Log.w(TAG, "kg: " + e.getMessage());
        }
        return out;
    }

    private static String unesc(String s) {
        if (s == null) return "";
        return s.replace("&nbsp;", " ").replace("&amp;", "&");
    }

    /** 四平台一起搜，顺序 酷我 → QQ → 网易 → 酷狗。 */
    public static List<Track> searchAll(String kw) {
        List<Track> all = new ArrayList<>();
        for (String src : new String[]{"kw", "tx", "wy", "kg"}) {
            try {
                List<Track> part = "kw".equals(src) ? kw(kw) : "tx".equals(src) ? qq(kw) : "wy".equals(src) ? wy(kw) : kg(kw);
                if (part != null && !part.isEmpty()) {
                    all.addAll(part);
                    Log.i(TAG, src + " hit " + part.size());
                }
            } catch (Exception ignored) {
            }
        }
        return all;
    }
}
