package com.local.lxplayer;

import app.cash.quickjs.QuickJs;

import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

/** 跑洛雪音乐(lx-music) 音源脚本的桥：把 lx.* API 用 Java 实现。 */
public class LxEngine {

    private final QuickJs js;

    public LxEngine(String script) throws Exception {
        js = QuickJs.create();
        js.set("__bridge", LxEngine.class, this);
        js.evaluate(PRELUDE);
        js.evaluate(script);
    }

    private static final String PRELUDE =
            "var __lx = { handlers:{}, done:null, err:null };\n"
          + "var lx = {\n"
          + "  version: '2.0.0',\n"
          + "  env: 'desktop',\n"
          + "  EVENT_NAMES: { request:'request', inited:'inited', updateAlert:'updateAlert', error:'error' },\n"
          + "  on: function(n, f){ __lx.handlers[n] = f; },\n"
          + "  send: function(n, d){ if (__lx.handlers[n]) return __lx.handlers[n](d); },\n"
          + "  request: function(url, opt, cb){ opt = opt || {};\n"
          + "    try { var r = __bridge.httpSync(JSON.stringify({ url: url, options: opt })); cb(null, JSON.parse(r)); }\n"
          + "    catch (e) { cb(String((e && e.message) || e), null); } },\n"
          + "  utils: {\n"
          + "    buffer: { from: function(v, enc){ return String(v); }, bufToString: function(b, enc){ return String(b); } },\n"
          + "    str2b64: function(s){ return __bridge.b64enc(String(s)); },\n"
          + "    b64Decode: function(s){ return __bridge.b64dec(String(s)); },\n"
          + "    md5: function(s){ return __bridge.md5(String(s)); }\n"
          + "  },\n"
          + "  currentScriptInfo: { name:'custom', description:'', version:'1.0', author:'', homepage:'', rawScript:'' }\n"
          + "};\n";

    public String resolveUrl(String source, String musicInfoJson, String quality) throws Exception {
        js.evaluate("__lx.done = null; __lx.err = null;");
        String code = "(function(){ var h = __lx.handlers['request'];\n"
                + " if (!h) throw new Error('\u97f3\u6e90\u6ca1\u6709\u6ce8\u518c request\u4e8b\u4ef6');\n"
                + " var p = h({ source: " + JSONObject.quote(source) + ", action: 'musicUrl', info: { musicInfo: "
                + musicInfoJson + ", type: " + JSONObject.quote(quality) + " } });\n"
                + " if (p && p.then) { p.then(function(v){ __lx.done = v; }, function(e){ __lx.err = String((e && e.message) || e); }); }\n"
                + " else { __lx.done = p; }\n"
                + "})();";
        js.evaluate(code);
        for (int i = 0; i < 300; i++) {
            drain();
            String err = str(js.evaluate("__lx.err"));
            if (err != null && err.length() > 0) {
                throw new Exception(err);
            }
            String done = str(js.evaluate("__lx.done"));
            if (done != null && done.length() > 0) {
                return done;
            }
            Thread.sleep(50);
        }
        throw new Exception("\u97f3\u6e90\u5904\u7406\u8d85\u65f6");
    }

    private static String str(Object o) {
        if (o == null) {
            return null;
        }
        String s = o.toString();
        if ("null".equals(s) || "undefined".equals(s)) {
            return null;
        }
        return s;
    }

    private void drain() {
        try {
            java.lang.reflect.Method m = js.getClass().getMethod("executePendingJob");
            m.invoke(js);
        } catch (Throwable t) {
            try {
                js.evaluate("0");
            } catch (Throwable ignored) {
            }
        }
    }

    public void close() {
        try {
            js.close();
        } catch (Exception ignored) {
        }
    }

    // ---- 供 JS 调用 ----

    public String httpSync(String json) throws Exception {
        JSONObject req = new JSONObject(json);
        String url = req.getString("url");
        JSONObject opt = req.optJSONObject("options");
        String method = "GET";
        String body = null;
        int timeout = 15000;
        JSONObject headers = null;
        if (opt != null) {
            method = opt.optString("method", "GET");
            body = opt.has("body") ? opt.optString("body") : null;
            timeout = opt.optInt("timeout", 15000);
            headers = opt.optJSONObject("headers");
        }
        HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
        conn.setRequestMethod(method.toUpperCase());
        conn.setConnectTimeout(timeout);
        conn.setReadTimeout(timeout);
        conn.setInstanceFollowRedirects(true);
        conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) LXPlayer");
        if (headers != null) {
            Iterator<String> it = headers.keys();
            while (it.hasNext()) {
                String k = it.next();
                conn.setRequestProperty(k, headers.optString(k));
            }
        }
        if (body != null && body.length() > 0) {
            conn.setDoOutput(true);
            OutputStream os = conn.getOutputStream();
            os.write(body.getBytes("UTF-8"));
            os.close();
        }
        int code = conn.getResponseCode();
        InputStream in = code >= 400 ? conn.getErrorStream() : conn.getInputStream();
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        if (in != null) {
            BufferedInputStream bis = new BufferedInputStream(in);
            byte[] buf = new byte[8192];
            int n;
            while ((n = bis.read(buf)) > 0) {
                bos.write(buf, 0, n);
            }
            bis.close();
        }
        JSONObject resp = new JSONObject();
        resp.put("statusCode", code);
        resp.put("body", new String(bos.toByteArray(), "UTF-8"));
        JSONObject hs = new JSONObject();
        Map<String, List<String>> hm = conn.getHeaderFields();
        for (Map.Entry<String, List<String>> e : hm.entrySet()) {
            if (e.getKey() != null && e.getValue() != null && !e.getValue().isEmpty()) {
                hs.put(e.getKey(), e.getValue().get(0));
            }
        }
        resp.put("headers", hs);
        conn.disconnect();
        return resp.toString();
    }

    public String b64enc(String s) {
        return android.util.Base64.encodeToString(s.getBytes(), android.util.Base64.NO_WRAP);
    }

    public String b64dec(String s) {
        try {
            return new String(android.util.Base64.decode(s, android.util.Base64.DEFAULT));
        } catch (Exception e) {
            return "";
        }
    }

    public String md5(String s) {
        try {
            java.security.MessageDigest md = java.security.MessageDigest.getInstance("MD5");
            byte[] d = md.digest(s.getBytes("UTF-8"));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) {
                sb.append(String.format("%02x", b));
            }
            return sb.toString();
        } catch (Exception e) {
            return "";
        }
    }
}
