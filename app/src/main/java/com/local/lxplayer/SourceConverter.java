package com.local.lxplayer;

/**
 * 洛雪音源转换：把第三方「洛雪音乐」源脚本包一层兼容壳，变成本播放器可直接跑的源。
 *
 * 做三件事：
 * 1. 补齐 globalThis / window / module / exports / Buffer / process 这类宿主对象，
 *    避免源脚本在 QuickJS 里因为环境缺失直接报错；
 * 2. 保证 lx 挂在 globalThis 上（洛雪源的通用写法是 globalThis.lx）；
 * 3. 如果源脚本没有自己上报 inited（初始化完成），补一条兜底上报，
 *    否则引擎读不到"源是否可用"就没法播。
 */
public class SourceConverter {

    public static String convert(String src) {
        StringBuilder sb = new StringBuilder();
        sb.append("/* === converted by 声屿 source converter === */\n");
        sb.append(";(function(){\n");
        sb.append("  var g = (typeof globalThis !== 'undefined') ? globalThis : this;\n");
        sb.append("  if (typeof g.window === 'undefined') g.window = g;\n");
        sb.append("  if (typeof g.self === 'undefined') g.self = g;\n");
        sb.append("  if (typeof g.process === 'undefined') g.process = { env: {}, platform: 'linux', version: 'v18.0.0' };\n");
        sb.append("  if (typeof g.module === 'undefined') g.module = { exports: {} };\n");
        sb.append("  if (typeof g.exports === 'undefined') g.exports = g.module.exports;\n");
        sb.append("  if (typeof g.Buffer === 'undefined') {\n");
        sb.append("    g.Buffer = {\n");
        sb.append("      from: function(v, enc){ return g.lx.utils.buffer.from(v); },\n");
        sb.append("      isBuffer: function(){ return false; },\n");
        sb.append("      alloc: function(n){ var a = new Uint8Array(n || 0); return a; }\n");
        sb.append("    };\n");
        sb.append("  }\n");
        sb.append("})();\n");
        sb.append(";(function(){\n");
        sb.append("  var g = (typeof globalThis !== 'undefined') ? globalThis : this;\n");
        sb.append("  if (!g.lx && typeof lx !== 'undefined') g.lx = lx;\n");
        sb.append("  if (g.lx && !g.lx.storage) g.lx.storage = { getItem: function(){ return null; }, setItem: function(){}, removeItem: function(){} };\n");
        sb.append("})();\n");
        // 抓一份 inited 的 JSON，方便转换时把"源名/平台"读出来给用户看
        sb.append(";(function(){\n");
        sb.append("  var g = (typeof globalThis !== 'undefined') ? globalThis : this;\n");
        sb.append("  if (!g.lx || typeof g.lx.send !== 'function') return;\n");
        sb.append("  var raw = g.lx.send, N = g.lx.EVENT_NAMES || {};\n");
        sb.append("  g.lx.send = function(ev, data){\n");
        sb.append("    try { if (N.inited && ev === N.inited) g.__lxInitedJson = JSON.stringify(data); } catch (e) { }\n");
        sb.append("    return raw.apply(g.lx, [ev, data]);\n");
        sb.append("  };\n");
        sb.append("})();\n\n");
        sb.append(src == null ? "" : src);
        sb.append("\n\n/* === fallback init, only when the source never reports inited === */\n");
        sb.append(";(function(){\n");
        sb.append("  try {\n");
        sb.append("    if (typeof __lx === 'undefined') return;\n");
        sb.append("    if (__lx.inited) return;\n");
        sb.append("    var info = (lx && lx.currentScriptInfo) ? lx.currentScriptInfo : {};\n");
        sb.append("    lx.send(lx.EVENT_NAMES.inited, {\n");
        sb.append("      status: true,\n");
        sb.append("      name: info.name || 'converted',\n");
        sb.append("      version: info.version || '1.0',\n");
        sb.append("      sources: {}\n");
        sb.append("    });\n");
        sb.append("  } catch (e) { }\n");
        sb.append("})();\n");
        return sb.toString();
    }
}
