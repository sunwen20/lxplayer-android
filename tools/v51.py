# -*- coding: utf-8 -*-
# v51: today's songs are cached per platform (onlineCache_<src> / onlineDate_<src>),
#  refreshed once per platform per day. wy uses the NetEase playlist; other platforms
#  fall back to SearchApi. If a platform returns nothing, toast unavailable and keep
#  the current list. Persisted platform choice already survives reboot (pref_source).
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
NL = chr(10)
MARK = 'onlineCache_'

L_HINT = '"\u6b63\u5728\u62c9\u53d6\u4eca\u65e5\u65b0\u6b4c\u2026"'
L_CACHE = '"\u4eca\u65e5\u65b0\u6b4c\uff08\u8be5\u5e73\u53f0\u4eca\u65e5\u5df2\u7f13\u5b58\uff0c\u4e0d\u518d\u91cd\u590d\u8054\u7f51\uff09"'
L_NA = '"\u8be5\u5e73\u53f0\u4eca\u65e5\u65b0\u6b4c\u6682\u4e0d\u53ef\u7528\uff0c\u5217\u8868\u672a\u66f4\u65b0"'
L_OK = '"\u4eca\u65e5\u65b0\u6b4c "'
L_OK_TAIL = '"\u9996\uff0c\u70b9\u4e00\u9996\u5c31\u80fd\u542c"'
KW_HOT = '"\u70ed\u95e8"'


def find_line(lines, token):
    for i, l in enumerate(lines):
        if token in l:
            return i
    return -1


def main():
    src = io.open(MAIN, encoding='utf-8').read()
    if MARK in src:
        print('already patched')
        return
    lines = src.split(NL)

    start = find_line(lines, 'private void loadNewSongs() {')
    if start < 0:
        raise SystemExit('MISSING loadNewSongs')
    # brace-match to find method end
    depth = 0
    end = -1
    for i in range(start, len(lines)):
        for ch in lines[i]:
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
        if depth == 0 and i > start:
            end = i
            break
    if end < 0:
        raise SystemExit('MISSING loadNewSongs end')

    method = [
        '    private void loadNewSongs() {',
        '        final SharedPreferences pc = getSharedPreferences(PREFS, MODE_PRIVATE);',
        '        final String src = (prefSource == null || prefSource.length() == 0) ? "wy" : prefSource;',
        '        final String ck = "onlineCache_" + src;',
        '        final String dk = "onlineDate_" + src;',
        '        String cached = pc.getString(ck, "");',
        '        String date = pc.getString(dk, "");',
        '        if (todayStamp().equals(date) && cached != null && cached.length() > 2) {',
        '            List<Track> cachedList = parseOnlineCache(cached);',
        '            if (!cachedList.isEmpty()) {',
        '                viewMode = "online";',
        '                tracks.clear();',
        '                tracks.addAll(filterSource(cachedList));',
        '                cur = -1;',
        '                refresh();',
        '                updateStatus();',
        '                toast(' + L_CACHE + ');',
        '                return;',
        '            }',
        '        }',
        '        toast(' + L_HINT + ');',
        '        new Thread(new Runnable() {',
        '            public void run() {',
        '                final List<Track> got = new ArrayList<>();',
        '                try {',
        '                    if (src.equals("wy")) {',
        '                        String body = httpGetText("https://music.163.com/api/playlist/detail?id=3779629",',
        '                                "https://music.163.com/");',
        '                        JSONObject res = new JSONObject(body).optJSONObject("result");',
        '                        JSONArray arr = res == null ? null : res.optJSONArray("tracks");',
        '                        for (int i = 0; arr != null && i < arr.length() && i < 80; i++) {',
        '                            JSONObject o = arr.getJSONObject(i);',
        '                            Track t = new Track();',
        '                            t.online = true;',
        '                            t.source = "wy";',
        '                            t.songmid = o.optString("id", "");',
        '                            t.title = o.optString("name", "");',
        '                            JSONArray ar = o.optJSONArray("artists");',
        '                            if (ar != null && ar.length() > 0) t.artist = ar.getJSONObject(0).optString("name", "");',
        '                            JSONObject al = o.optJSONObject("album");',
        '                            if (al != null) {',
        '                                t.album = al.optString("name", "");',
        '                                t.pic = al.optString("picUrl", "");',
        '                            }',
        '                            long dt = o.optLong("duration", 0L);',
        '                            if (dt > 0L) {',
        '                                int sec = (int) (dt / 1000L);',
        '                                t.interval = String.format("%02d:%02d", sec / 60, sec % 60);',
        '                            }',
        '                            if (o.optInt("fee", 0) == 1) continue;',
        '                            if (t.title.length() > 0 && t.songmid.length() > 0) got.add(t);',
        '                        }',
        '                    } else {',
        '                        List<Track> part = "kw".equals(src) ? SearchApi.kw(' + KW_HOT + ')',
        '                                : "tx".equals(src) ? SearchApi.qq(' + KW_HOT + ')',
        '                                : "kg".equals(src) ? SearchApi.kg(' + KW_HOT + ')',
        '                                : new ArrayList<Track>();',
        '                        if (part != null) got.addAll(part);',
        '                    }',
        '                } catch (Throwable ignored) {',
        '                }',
        '                ui.post(new Runnable() {',
        '                    public void run() {',
        '                        if (got.isEmpty()) {',
        '                            toast(' + L_NA + ');',
        '                            return;',
        '                        }',
        '                        pc.edit().putString(ck, onlineCacheJson(got)).putString(dk, todayStamp()).apply();',
        '                        viewMode = "online";',
        '                        cur = -1;',
        '                        tracks.clear();',
        '                        tracks.addAll(filterSource(got));',
        '                        refresh();',
        '                        updateStatus();',
        '                        toast(' + L_OK + ' + got.size() + ' + L_OK_TAIL + ');',
        '                    }',
        '                });',
        '            }',
        '        }).start();',
        '    }',
        '',
    ]
    lines[start:end + 1] = method

    io.open(MAIN, 'w', encoding='utf-8', newline='\n').write(NL.join(lines))
    print('patched v51 per-platform today songs')


if __name__ == '__main__':
    main()
