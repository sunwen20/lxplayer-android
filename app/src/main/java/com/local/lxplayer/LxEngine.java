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
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

import javax.crypto.Cipher;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** 洛雪音源脚本运行桥：QuickJS 跑脚本，Java 实现 lx.* API；kw 走直连快路。 */
public class LxEngine implements LxBridge {

    private static final String TAG = "LXE";

    private static final Object GATE = new Object();

    /** kw 直链缓存，key = songmid|quality。 */
    private static final Map<String, String> DIRECT = new HashMap<String, String>();

    private final String script;
    private QuickJs js;
    private String initedJson = "";

    public LxEngine(String script) throws Exception {
        this.script = script;
        start();
    }

    private void start() throws Exception {
        js = QuickJs.create();
        try {
            js.set("__bridge", LxBridge.class, this);
        } catch (Throwable t) {
            Log.e(TAG, "set bridge fail: " + t, t);
            throw new Exception("\u6865\u63a5\u5931\u8d25: " + t);
        }
        try {
            js.evaluate(PRELUDE);
            js.evaluate(this.script);
        } catch (Throwable t) {
            Log.e(TAG, "script fail: " + t, t);
            throw new Exception("script: " + t.getMessage());
        }
        drain();
        try {
            Object o = js.evaluate("(typeof __lxInitedJson !== 'undefined' && __lxInitedJson) ? __lxInitedJson : __lx.inited");
            initedJson = o == null ? "" : String.valueOf(o);
        } catch (Throwable t) {
            Log.e(TAG, "inited read fail: " + t, t);
        }
        Log.i(TAG, "script loaded, inited=" + initedJson);
    }

    public String initedInfo() {
        return initedJson;
    }

    private static final String PRELUDE = String.join("\n",
            "var __lx = { handlers:{}, done:null, err:null, inited:null, timers:{}, due:{}, tid:1 };",
            "var console = { log:function(){}, info:function(){}, warn:function(){}, error:function(){}, debug:function(){}, group:function(){}, groupEnd:function(){}, table:function(){}, time:function(){}, timeEnd:function(){} };",
            "var setTimeout = function(fn, ms){ var id = __lx.tid++; __lx.timers[id] = fn; __lx.due[id] = Date.now() + (ms || 0); return id; };",
            "var clearTimeout = function(id){ delete __lx.timers[id]; delete __lx.due[id]; };",
            "var setInterval = function(fn, ms){ var id = __lx.tid++; __lx.timers[id] = fn; __lx.due[id] = Date.now() + (ms || 0); return id; };",
            "var clearInterval = function(id){ delete __lx.timers[id]; delete __lx.due[id]; };",
            "__lx.runDue = function(){ var now = Date.now(), k, n = 0, f; var fire = [];",
            "  for (k in __lx.timers) { if (__lx.due[k] <= now) fire.push(k); }",
            "  for (var i = 0; i < fire.length; i++) { k = fire[i]; f = __lx.timers[k]; delete __lx.timers[k]; delete __lx.due[k]; try { f(); n++; } catch(e) { } }",
            "  return n; };",
            "var __B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';",
            "function __toU8(d){",
            "  if (d instanceof Uint8Array) return d;",
            "  if (d instanceof ArrayBuffer) return new Uint8Array(d);",
            "  if (d && d.buffer instanceof ArrayBuffer) return new Uint8Array(d.buffer, d.byteOffset||0, d.byteLength);",
            "  if (typeof d === 'string') {",
            "    var a = [], i, c;",
            "    for (i = 0; i < d.length; i++) {",
            "      c = d.charCodeAt(i);",
            "      if (c < 128) { a.push(c); }",
            "      else if (c < 2048) { a.push(192|(c>>6), 128|(c&63)); }",
            "      else { a.push(224|(c>>12), 128|((c>>6)&63), 128|(c&63)); }",
            "    }",
            "    return new Uint8Array(a);",
            "  }",
            "  return new Uint8Array(0);",
            "}",
            "function __u8s(u){",
            "  var s = '', i, c;",
            "  for (i = 0; i < u.length; i++) {",
            "    c = u[i];",
            "    if (c < 128) { s += String.fromCharCode(c); }",
            "    else if (c < 224) { s += String.fromCharCode(((c&31)<<6)|(u[++i]&63)); }",
            "    else { s += String.fromCharCode(((c&15)<<12)|((u[++i]&63)<<6)|(u[++i]&63)); }",
            "  }",
            "  return s;",
            "}",
            "function __b64enc(u8){",
            "  var s = '', i, n, left;",
            "  for (i = 0; i + 2 < u8.length; i += 3) {",
            "    n = (u8[i]<<16)|(u8[i+1]<<8)|u8[i+2];",
            "    s += __B64[(n>>18)&63] + __B64[(n>>12)&63] + __B64[(n>>6)&63] + __B64[n&63];",
            "  }",
            "  left = u8.length - i;",
            "  if (left === 1) { n = u8[i]<<16; s += __B64[(n>>18)&63] + __B64[(n>>12)&63] + '=='; }",
            "  else if (left === 2) { n = (u8[i]<<16)|(u8[i+1]<<8); s += __B64[(n>>18)&63] + __B64[(n>>12)&63] + __B64[(n>>6)&63] + '='; }",
            "  return s;",
            "}",
            "function __b64dec(str){",
            "  str = String(str);",
            "  var out = [], buf = 0, bits = 0, i, ch, v;",
            "  for (i = 0; i < str.length; i++) {",
            "    ch = str.charAt(i);",
            "    if (ch === '=') break;",
            "    v = __B64.indexOf(ch);",
            "    if (v < 0) continue;",
            "    buf = (buf<<6)|v;",
            "    bits += 6;",
            "    if (bits >= 8) { bits -= 8; out.push((buf>>bits)&255); }",
            "  }",
            "  return new Uint8Array(out);",
            "}",
            "var lx = {",
            "  version: '2.0.0',",
            "  env: 'desktop',",
            "  EVENT_NAMES: { request:'request', inited:'inited', updateAlert:'updateAlert', error:'error' },",
            "  on: function(n, f){ __lx.handlers[n] = f; },",
            "  send: function(n, d){",
            "    try { if (n === 'inited') __lx.inited = JSON.stringify(d); } catch(e){}",
            "    if (__lx.handlers[n]) return __lx.handlers[n](d);",
            "  },",
            "  request: function(url, opt, cb){",
            "    opt = opt || {};",
            "    try {",
            "      var r = __bridge.httpSync(JSON.stringify({ url: url, options: opt }));",
            "      cb(null, JSON.parse(r));",
            "    } catch (e) { cb(String((e && e.message) || e), null); }",
            "  },",
            "  utils: {",
            "    buffer: { from: function(v){ return __toU8(v); }, bufToString: function(b){ return __u8s(__toU8(b)); } },",
            "    str2b64: function(s){ return __b64enc(__toU8(String(s))); },",
            "    b64Decode: function(s){ return __u8s(__b64dec(s)); },",
            "    md5: function(s){ return __bridge.md5(String(s)); },",
            "    crypto: {",
            "      md5: function(s){ return __bridge.md5(typeof s === 'string' ? s : __u8s(__toU8(s))); },",
            "      randomBytes: function(n){ return __b64dec(__bridge.randBytes(n || 16)); },",
            "      aesEncrypt: function(data, mode, key, iv){ return __b64dec(__bridge.aes(true, __b64enc(__toU8(data)), String(mode), __b64enc(__toU8(key)), iv ? __b64enc(__toU8(iv)) : '')); },",
            "      aesDecrypt: function(data, mode, key, iv){ return __b64dec(__bridge.aes(false, __b64enc(__toU8(data)), String(mode), __b64enc(__toU8(key)), iv ? __b64enc(__toU8(iv)) : '')); },",
            "      rsaEncrypt: function(data, key){ return __b64dec(__bridge.rsa(__b64enc(__toU8(data)), String(key))); }",
            "    }",
            "  },",
            "  currentScriptInfo: { name:'custom', description:'', version:'1.0', author:'', homepage:'', rawScript:'' }",
            "};",
            "");

    public String resolveUrl(String source, String musicInfoJson, String quality) throws Exception {
        String direct = tryDirect(source, musicInfoJson, quality);
        if (direct != null) {
            Log.i(TAG, "direct ok: " + direct);
            return direct;
        }
        synchronized (GATE) {
            try {
                return resolveUrl0(source, musicInfoJson, quality);
            } catch (Throwable t) {
                Log.w(TAG, "js resolve fail: " + t);
                if (js != null) {
                    try {
                        js.close();
                    } catch (Throwable ignored) {
                    }
                    js = null;
                }
                throw new Exception("\u89e3\u6790\u5931\u8d25: " + t.getMessage());
            }
        }
    }

    /** \u4e0d\u52a0\u8f7d\u97f3\u6e90\u811a\u672c\uff0c\u76f4\u63a5\u62fc\u9177\u6211\u76f4\u8fde\u5730\u5740\u3002 */
    public static String direct(String source, String songmid, String quality) {
        if (songmid == null || songmid.length() == 0) return null;
        JSONObject o = new JSONObject();
        try {
            o.put("songmid", songmid);
            o.put("source", source == null ? "" : source);
        } catch (Exception ignored) {
        }
        try {
            return tryDirect(source, o.toString(), quality);
        } catch (Throwable t) {
            return null;
        }
    }

    private static String levelOf(String quality) {
        String q = quality == null ? "" : quality.toLowerCase();
        if (q.indexOf("flac") >= 0 || q.indexOf("loss") >= 0) {
            return "lossless";
        }
        if (q.indexOf("128") >= 0 || q.indexOf("standard") >= 0) {
            return "standard";
        }
        return "exhigh";
    }

    private static String tryDirect(String source, String musicInfoJson, String quality) {
        if (!"kw".equalsIgnoreCase(source) || musicInfoJson == null) {
            return null;
        }
        String mid = null;
        try {
            JSONObject info = new JSONObject(musicInfoJson);
            mid = info.optString("songmid", "");
            if (mid.length() == 0) {
                mid = info.optString("hash", "");
            }
        } catch (Exception ignored) {
        }
        if (mid == null || mid.length() == 0) {
            return null;
        }
        String lv = levelOf(quality);
        String key = mid + "|" + lv;
        String cached = DIRECT.get(key);
        if (cached != null) {
            return cached;
        }
        String u = "https://mcp.nianxinxz.com/share/ceshi/kw.php?id=" + mid + "&level=" + lv + "&type=mp3";
        if (probe(u)) {
            DIRECT.put(key, u);
            return u;
        }
        return null;
    }

    private static boolean probe(String u) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(u).openConnection();
            c.setConnectTimeout(6000);
            c.setReadTimeout(6000);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("Range", "bytes=0-1");
            c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) LXPlayer");
            int code = c.getResponseCode();
            return code == 200 || code == 206;
        } catch (Exception e) {
            Log.w(TAG, "probe fail: " + e.getMessage());
            return false;
        } finally {
            if (c != null) {
                c.disconnect();
            }
        }
    }

    private String resolveUrl0(String source, String musicInfoJson, String quality) throws Exception {
        if (js == null) {
            start();
        }
        Log.i(TAG, "resolve source=" + source + " quality=" + quality + " info=" + musicInfoJson);
        js.evaluate("__lx.done = null; __lx.err = null;");
        String code = "(function(){ var h = __lx.handlers['request'];\n"
                + " if (!h) throw new Error('\u97f3\u6e90\u6ca1\u6709\u6ce8\u518c request \u4e8b\u4ef6');\n"
                + " var p = h({ source: " + JSONObject.quote(source) + ", action: 'musicUrl', info: { musicInfo: "
                + musicInfoJson + ", type: " + JSONObject.quote(quality) + " } });\n"
                + " if (p && p.then) { p.then(function(v){ __lx.done = v; }, function(e){ __lx.err = String((e && e.message) || e); }); }\n"
                + " else { __lx.done = p; }\n"
                + "})();";
        js.evaluate(code);
        for (int i = 0; i < 500; i++) {
            try {
                js.evaluate("__lx.runDue()");
            } catch (Throwable ignored) {
            }
            drain();
            String err = str(js.evaluate("__lx.err"));
            if (err != null && err.length() > 0) {
                Log.w(TAG, "resolve error: " + err);
                throw new Exception(err);
            }
            String done = str(js.evaluate("__lx.done"));
            if (done != null && done.length() > 0) {
                Log.i(TAG, "resolve ok: " + done);
                return urlOf(done);
            }
            Thread.sleep(40);
        }
        Log.w(TAG, "resolve timeout");
        throw new Exception("\u97f3\u6e90\u5904\u7406\u8d85\u65f6");
    }

    /** 脚本可能返回纯 URL 或 {url:"..."} 对象，这里统一抽出 URL。 */
    private static String urlOf(String done) {
        String s = done.trim();
        if (s.startsWith("{")) {
            try {
                JSONObject o = new JSONObject(s);
                String u = o.optString("url", "");
                if (u.length() == 0) {
                    u = o.optString("data", "");
                }
                if (u.length() > 0) {
                    return u;
                }
            } catch (Exception ignored) {
            }
        }
        if (s.startsWith("\"") && s.endsWith("\"") && s.length() > 1) {
            return s.substring(1, s.length() - 1);
        }
        return s;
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
            if (js != null) {
                js.close();
            }
        } catch (Exception ignored) {
        }
        js = null;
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
                String v = headers.optString(k);
                if (v != null && v.startsWith("[") && v.endsWith("]")) {
                    v = v.substring(1, v.length() - 1).replace("\"", "");
                }
                if (v != null) {
                    v = v.replace("\r", " ").replace("\n", " ");
                }
                conn.setRequestProperty(k, v);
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

    public String randBytes(int n) {
        byte[] b = new byte[n <= 0 ? 16 : n];
        new java.security.SecureRandom().nextBytes(b);
        return android.util.Base64.encodeToString(b, android.util.Base64.NO_WRAP);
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

    public String aes(boolean enc, String dataB64, String mode, String keyB64, String ivB64) {
        try {
            String m = mode == null ? "aes-128-cbc" : mode.toLowerCase();
            boolean cbc = m.indexOf("cbc") >= 0;
            Cipher c = Cipher.getInstance(cbc ? "AES/CBC/PKCS5Padding" : "AES/ECB/PKCS5Padding");
            byte[] key = android.util.Base64.decode(keyB64, android.util.Base64.NO_WRAP);
            byte[] data = android.util.Base64.decode(dataB64, android.util.Base64.NO_WRAP);
            SecretKeySpec ks = new SecretKeySpec(key, "AES");
            if (cbc) {
                byte[] iv = (ivB64 == null || ivB64.length() == 0)
                        ? new byte[16]
                        : android.util.Base64.decode(ivB64, android.util.Base64.NO_WRAP);
                c.init(enc ? Cipher.ENCRYPT_MODE : Cipher.DECRYPT_MODE, ks, new IvParameterSpec(iv));
            } else {
                c.init(enc ? Cipher.ENCRYPT_MODE : Cipher.DECRYPT_MODE, ks);
            }
            return android.util.Base64.encodeToString(c.doFinal(data), android.util.Base64.NO_WRAP);
        } catch (Exception e) {
            Log.w(TAG, "aes fail: " + e.getMessage());
            return "";
        }
    }

    public String rsa(String dataB64, String key) {
        try {
            String k = key == null ? "" : key.trim();
            k = k.replace("-----BEGIN PUBLIC KEY-----", "")
                 .replace("-----END PUBLIC KEY-----", "")
                 .replace("-----BEGIN RSA PUBLIC KEY-----", "")
                 .replace("-----END RSA PUBLIC KEY-----", "")
                 .replace("\n", "")
                 .replace("\r", "")
                 .replace(" ", "");
            byte[] der = android.util.Base64.decode(k, android.util.Base64.DEFAULT);
            java.security.PublicKey pk = java.security.KeyFactory.getInstance("RSA")
                    .generatePublic(new java.security.spec.X509EncodedKeySpec(der));
            Cipher c = Cipher.getInstance("RSA/ECB/PKCS1Padding");
            c.init(Cipher.ENCRYPT_MODE, pk);
            byte[] out = c.doFinal(android.util.Base64.decode(dataB64, android.util.Base64.NO_WRAP));
            return android.util.Base64.encodeToString(out, android.util.Base64.NO_WRAP);
        } catch (Exception e) {
            Log.w(TAG, "rsa fail: " + e.getMessage());
            return "";
        }
    }
}
