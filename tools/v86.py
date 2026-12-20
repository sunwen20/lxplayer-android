import io, os, re
ROOT = os.environ.get("LXROOT") or "."

# ---- SearchApi: visible errors + protocol/UA retry ----
p = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/SearchApi.java")
s = io.open(p, encoding="utf-8").read()

tag = '    private static final String TAG = "LXSearch";\n'
if tag not in s:
    raise SystemExit("v86 anchor missing: TAG")
if "lastErr" not in s:
    s = s.replace(tag, tag + '\n    /** v86: last chart/network failure, shown in the toast so the car screen tells us why. */\n    public static volatile String lastErr = "";\n', 1)

old_get = '''    private static String get(String url, String referer) throws Exception {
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
    }'''
new_get = '''    private static String get(String url, String referer) throws Exception {
        String[] uas = {"Mozilla/5.0 (Linux; Android 13) LXPlayer/1.4",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"};
        String why = "empty";
        for (int k = 0; k < 4; k++) {
            String u = url;
            if ((k == 1 || k == 3) && url.startsWith("https://")) u = "http://" + url.substring(8);
            if (k >= 2 && !url.startsWith("https://")) break;
            try {
                String body = fetch(u, referer, uas[k < 2 ? 0 : 1]);
                if (body != null && body.trim().length() > 2) {
                    lastErr = "";
                    return body;
                }
                why = "blank-body";
            } catch (Throwable t) {
                Throwable c = t.getCause() == null ? t : t.getCause();
                why = c.getClass().getSimpleName() + " " + c.getMessage();
            }
        }
        lastErr = why;
        throw new Exception("net " + why);
    }

    private static String fetch(String url, String referer, String ua) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setRequestProperty("User-Agent", ua);
        c.setRequestProperty("Accept", "*/*");
        if (referer != null) c.setRequestProperty("Referer", referer);
        c.setConnectTimeout(6000);
        c.setReadTimeout(9000);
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
        if (code >= 400) throw new Exception("HTTP " + code);
        return new String(bos.toByteArray(), "UTF-8");
    }'''
if old_get not in s:
    raise SystemExit("v86 anchor missing: get()")
s = s.replace(old_get, new_get, 1)

old_catch = '            Log.w(TAG, "chart " + src + ": " + e.getMessage());'
if old_catch in s:
    s = s.replace(old_catch,
                  '            lastErr = src + " " + e.getClass().getSimpleName() + " " + e.getMessage();\n' + old_catch, 1)
io.open(p, "w", encoding="utf-8").write(s)

# ---- MainActivity: cross-platform fallback + real error text ----
a = os.path.join(ROOT, "app/src/main/java/com/local/lxplayer/MainActivity.java")
t = io.open(a, encoding="utf-8").read()

a1 = "                        if (part != null) got.addAll(part);\n"
if a1 not in t:
    raise SystemExit("v86 anchor missing: part add")
fallback = a1 + '''                        if (got.isEmpty()) {
                            String[] alt = {"kw", "tx", "kg"};
                            for (int i = 0; i < alt.length; i++) {
                                if (got.size() > 0) break;
                                if (alt[i].equals(src)) continue;
                                got.addAll(SearchApi.chart(alt[i]));
                            }
                        }
'''
t = t.replace(a1, fallback, 1)

a2 = '''                        tracks.addAll(filterSource(got));
                        refresh();
                        updateStatus();
                        toast("\u4eca\u65e5\u65b0\u6b4c " + got.size() + "\u9996\uff0c\u70b9\u4e00\u9996\u5c31\u80fd\u542c");'''
n2 = '''                        List<Track> shown = filterSource(got);
                        if (shown.isEmpty()) shown = got;
                        tracks.addAll(shown);
                        refresh();
                        updateStatus();
                        toast("\u4eca\u65e5\u65b0\u6b4c " + shown.size() + "\u9996\uff0c\u70b9\u4e00\u9996\u5c31\u80fd\u542c");'''
if a2 not in t:
    raise SystemExit("v86 anchor missing: fill list")
t = t.replace(a2, n2, 1)

a3 = "                            toast('\u8be5\u5e73\u53f0\u4eca\u65e5\u65b0\u6b4c\u6682\u4e0d\u53ef\u7528\uff0c\u5217\u8868\u672a\u66f4\u65b0');"
a3 = a3.replace("'", '"')
if a3 not in t:
    raise SystemExit("v86 anchor missing: empty toast")
n3 = '''                            String em = SearchApi.lastErr == null ? "" : SearchApi.lastErr;
                            if (em.length() > 70) em = em.substring(0, 70);
                            toast("\u4eca\u65e5\u65b0\u6b4c\u62c9\u53d6\u5931\u8d25" + (em.length() > 0 ? "\uff1a" + em : "\uff08\u54cd\u5e94\u4e3a\u7a7a\uff09"));'''
t = t.replace(a3, n3, 1)
io.open(a, "w", encoding="utf-8").write(t)

g = os.path.join(ROOT, "app/build.gradle")
b = io.open(g, encoding="utf-8").read()
b2 = re.sub(r"versionCode\s+58", "versionCode 59", b, count=1)
b2 = re.sub(r'versionName\s+"6\.8"', 'versionName "6.9"', b2, count=1)
if b2 == b:
    raise SystemExit("v86 anchor missing: gradle version")
io.open(g, "w", encoding="utf-8").write(b2)
print("v86 -> 59 / 6.9 (new-song retry, fallback and visible errors)")
