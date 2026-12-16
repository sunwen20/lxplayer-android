package com.local.lxplayer;

import android.util.Log;

import app.cash.quickjs.QuickJs;

import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

/** 跑洛雪音乐(lx-music) 音源脚本的桥：把 lx.* API 用 Java 实现。 */
public class LxEngine {

    private static final String TAG = "LXE";

    private static LxEngine cached;
    private static int cachedHash;

    private final QuickJs js;
    private final String initedJson;

    public static synchronized LxEngine obtain(String script) throws Exception {
        int h = script.hashCode();
        if (cached != null && cachedHash == h) {
            return cached;
        }
        LxEngine e = new LxEngine(script);
        cached = e;
        cachedHash = h;
        return e;
    }

    public LxEngine(String script) throws Exception {
        js = QuickJs.create();
        js.set("__bridge", LxEngine.class, this);
        js.evaluate(PRELUDE);
        js.evaluate(script);
        drain();
        initedJson = str(js.evaluate("__lx.inited"));
        Log.i(TAG, "script loaded, inited=" + initedJson);
    }

    public String initedInfo() {
        return initedJson;
    }

    private static final String PRELUDE =
            "var __lx = { handlers:{}, done:null, err:null, inited:null };\n"
          + "var console = { log:function(){}, info:function(){}, warn:function(){}, error:function(){} };\n"
          + "var setTimeout = function(fn, ms){ return 0; };\n"
          + "var clearTimeout = function(id){};\n"
          + "var setInterval = function(fn, ms){ return 0; };\n"
          + "var clearInterval = function(id){};\n"
          + "var lx = {\n"
          + "  version: '2.0.0',\n"
          + "  env: 'desktop',\n"
          + "  EVENT_NAMES: { request:'request', inited:'inited', updateAlert:'updateAlert', error:'error' },\n"
          + "  on: function(n, f){ __lx.handlers[n] = f; },\n"
          + "  send: function(n, d){ try { if (n === 'inited') __lx.inited = JSON.stringify(d); } catch(e){};\n"
          + "    if (__lx.handlers[n]) return __lx.handlers[n](d); },\n"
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
        Log.i(TAG, "resolve source=" + source + " quality=" + quality + " info=" + musicInfoJson);
        js.evaluate("__lx.done = null; __lx.err = null;");
        String code = "(function(){ var h = __lx.handlers['request'];\n"
                + " if (!h) throw new Error('\u97f3\u6e90\u6ca1\u6709\u6ce8\u518c request\u4e8b\u4ef6');\n"
                + " var p = h({ source: " + JSONObject.quote(source) + ", action: 'musicUrl', info: { musicInfo: "
                + musicInfoJson + ", type: " + JSONObject.quote(quality) + " } });\n"
                + " if (p && p.then) { p.then(function(v){ __lx.done = v; }, function(e){ __lx.err = String((e && e.message) || e); }); }\n"
                + " else { __lx.done = p; }\n"
                + "})();";
        js.evaluate(code);
        for (int i = 0; i < 400; i++) {
            drain();
            String err = str(js.evaluate("__lx.err"));
            if (err != null && err.length() > 0) {
                Log.w(TAG, "resolve error: " + err);
                throw new Exception(err);
            }
            String done = str(js.evaluate("__lx.done"));
            if (done != null && done.length() > 0) {
                Log.i(TAG, "resolve ok: " + done);
                return done;
            }
            Thread.sleep(50);
        }
        Log.w(TAG, "resolve timeout");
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
            JSONObject form = opt.optJSONObject("form");
            if (form != null && form.length() > 0) {
                body = encode(form);
                if (!"POST".equalsIgnoreCase(method)) {
                    method = "POST";
                }
            }
            JSONObject formData = opt.optJSONObject("formData");
            if (formData != null && formData.length() > 0) {
                body = encode(formData);
                if (!"POST".equalsIgnoreCase(method)) {
                    method = "POST";
                }
            }
        }
        if (timeout < 1000) {
            timeout = 1000;
        }
        if (timeout > 20000) {
            timeout = 20000;
        }
        Log.i(TAG, "http " + method + " " + url);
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
            conn.setRequestProperty("Content-Type", "application/x-www-form-urlencoded");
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
        String text = new String(bos.toByteArray(), "UTF-8");
        Log.i(TAG, "http " + code + " len=" + text.length());
        JSONObject resp = new JSONObject();
        resp.put("statusCode", code);
        resp.put("body", text);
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

    private static String encode(JSONObject obj) throws Exception {
        StringBuilder sb = new StringBuilder();
        Iterator<String> it = obj.keys();
        while (it.hasNext()) {
            String k = it.next();
            if (sb.length() > 0) {
                sb.append('&');
            }
            sb.append(URLEncoder.encode(k, "UTF-8")).append('=')
              .append(URLEncoder.encode(obj.optString(k), "UTF-8"));
        }
        return sb.toString();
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
