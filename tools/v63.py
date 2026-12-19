# -*- coding: utf-8 -*-
"""v63: 修复 KW/TX/KG 今日新歌为空。

1) SearchApi 里酷我、酷狗搜索走 http 明文，Android 9+ 默认拦截 -> 换 https 域名。
2) 今日新歌改用各平台真实榜单（酷我飙升榜 / QQ热歌榜 / 酷狗TOP500），
   拿不到再退回关键词搜索。
3) 缓存 key 加后缀，避免继续复用旧的空/搜索缓存。
版本 4.6。
"""
import os

SRC = "app/src/main/java/com/local/lxplayer/SearchApi.java"
MAIN = "app/src/main/java/com/local/lxplayer/MainActivity.java"
GRADLE = "app/build.gradle"

s = open(SRC, encoding="utf-8").read()

# ---------- 1. 明文 http -> https ----------
a1 = 'String u = "http://search.kuwo.cn/r.s?all="'
if a1 not in s:
    raise SystemExit("anchor fail [kuwo url]")
s = s.replace(a1, 'String u = "https://search.kuwo.cn/r.s?all="')

a2 = 'String body = get(u, "http://www.kuwo.cn/");'
if a2 not in s:
    raise SystemExit("anchor fail [kuwo referer]")
s = s.replace(a2, 'String body = get(u, "https://www.kuwo.cn/");')

a3 = '"http://mobilecdn.kugou.com/api/v3/search/song?format=json&keyword="'
if a3 not in s:
    raise SystemExit("anchor fail [kugou url]")
s = s.replace(a3, '"https://mobileservice.kugou.com/api/v3/search/song?format=json&keyword="')

# ---------- 2. 新增 chart() ----------
CHART = '''    /** 各平台榜单：今日新歌的真数据源。酷我飙升榜 / QQ热歌榜 / 酷狗TOP500。 */
    public static List<Track> chart(String src) {
        List<Track> out = new ArrayList<>();
        try {
            if ("kw".equals(src)) {
                String u = "https://kbangserver.kuwo.cn/ksong.s?from=pc&fmt=json&pn=0&rn=60"
                        + "&type=bang&data=content&id=93&show_copyright_off=0&pcmp4=1&isbang=1";
                JSONObject o = new JSONObject(get(u, "https://www.kuwo.cn/"));
                JSONArray list = o.optJSONArray("musiclist");
                for (int i = 0; list != null && i < list.length(); i++) {
                    JSONObject s = list.getJSONObject(i);
                    String id = s.optString("id", "");
                    if (id.length() == 0) continue;
                    out.add(mk("kw", id, s.optString("name"), s.optString("artist"), s.optString("album")));
                }
            } else if ("tx".equals(src)) {
                String u = "https://c.y.qq.com/v8/fcg-bin/fcg_v8_toplist_cp.fcg"
                        + "?topid=26&format=json&page=detail&tpl=3&type=top";
                JSONObject o = new JSONObject(get(u, "https://y.qq.com/"));
                JSONArray list = o.optJSONArray("songlist");
                for (int i = 0; list != null && i < list.length(); i++) {
                    JSONObject d = list.getJSONObject(i).optJSONObject("data");
                    if (d == null) continue;
                    String mid = d.optString("songmid", "");
                    if (mid.length() == 0) continue;
                    String singer = "";
                    JSONArray ar = d.optJSONArray("singer");
                    if (ar != null && ar.length() > 0) singer = ar.getJSONObject(0).optString("name", "");
                    Track t = mk("tx", mid, d.optString("songname"), singer, d.optString("albumname"));
                    String am = d.optString("albummid", "");
                    if (am.length() > 0) t.pic = "https://y.gtimg.cn/music/photo_new/T002R300x300M000" + am + ".jpg";
                    out.add(t);
                }
            } else if ("kg".equals(src)) {
                String u = "https://mobileservice.kugou.com/api/v3/rank/song"
                        + "?rankid=8888&page=1&pagesize=60&format=json";
                JSONObject o = new JSONObject(get(u, "https://www.kugou.com/"));
                JSONObject d = o.optJSONObject("data");
                JSONArray list = d == null ? null : d.optJSONArray("info");
                for (int i = 0; list != null && i < list.length(); i++) {
                    JSONObject s = list.getJSONObject(i);
                    String hash = s.optString("hash", "");
                    if (hash.length() == 0) continue;
                    String singer = "";
                    JSONArray au = s.optJSONArray("authors");
                    if (au != null && au.length() > 0) singer = au.getJSONObject(0).optString("author_name", "");
                    out.add(mk("kg", hash, s.optString("songname"), singer, ""));
                }
            }
        } catch (Exception e) {
            Log.w(TAG, "chart " + src + ": " + e.getMessage());
        }
        return out;
    }

'''
anchor = "    public static List<Track> kw(String kw) {"
if anchor not in s:
    raise SystemExit("anchor fail [kw method]")
s = s.replace(anchor, CHART + anchor, 1)
open(SRC, "w", encoding="utf-8").write(s)

# ---------- 3. 今日新歌优先榜单 ----------
m = open(MAIN, encoding="utf-8").read()
old = '''                        List<Track> part = "kw".equals(src) ? SearchApi.kw("热门")
                                : "tx".equals(src) ? SearchApi.qq("热门")
                                : "kg".equals(src) ? SearchApi.kg("热门")
                                : new ArrayList<Track>();'''
if old not in m:
    raise SystemExit("anchor fail [newsongs]")
new = '''                        List<Track> part = SearchApi.chart(src);
                        if (part == null || part.isEmpty()) {
                            part = "kw".equals(src) ? SearchApi.kw("热门")
                                    : "tx".equals(src) ? SearchApi.qq("热门")
                                    : "kg".equals(src) ? SearchApi.kg("热门")
                                    : new ArrayList<Track>();
                        }'''
m = m.replace(old, new)

for a, b in (('"onlineCache_"', '"onlineCache3_"'), ('"onlineDate_"', '"onlineDate3_"')):
    if a not in m:
        raise SystemExit("anchor fail [cache " + a + "]")
    m = m.replace(a, b)
open(MAIN, "w", encoding="utf-8").write(m)

# ---------- 4. 版本号 ----------
g = open(GRADLE, encoding="utf-8").read()
if "versionCode 35" not in g or "// v62" not in g:
    raise SystemExit("anchor fail [version]")
g = g.replace("        versionCode 35", "        versionCode 36")
g = g.replace('        versionName "4.5" // v62', '        versionName "4.6" // v63')
open(GRADLE, "w", encoding="utf-8").write(g)

print("v63 patched ok")
