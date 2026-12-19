# -*- coding: utf-8 -*-
# v57: 桥接层把 HTTP 响应体留成原始字符串，而念心/wwwweb 等解析器直接读 body.code /
# body.url，期望响应体已是对象；导致这些 JSON 源拿不到 code、竞速全失败、表现为解析超时。
# 在 httpSync 返回前容错把响应体解析成对象（对象/数组），解析失败再保留原始字符串。
import io
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENG = ROOT / 'app/src/main/java/com/local/lxplayer/LxEngine.java'
NL = chr(10)

OLD = ('        String text = new String(bos.toByteArray(), "UTF-8");' + NL +
       '        Log.i(TAG, "http " + code + " len=" + text.length());' + NL +
       '        JSONObject resp = new JSONObject();' + NL +
       '        resp.put("statusCode", code);' + NL +
       '        resp.put("body", text);')

NEW = ('        String text = new String(bos.toByteArray(), "UTF-8");' + NL +
       '        Log.i(TAG, "http " + code + " len=" + text.length());' + NL +
       '        // 桥接层约定：响应体若是 JSON 对象/数组，解析成对象交给脚本；' + NL +
       '        // 纯文本或加密串解析失败时保留原始字符串，向后兼容。' + NL +
       '        Object bodyVal = text;' + NL +
       '        try {' + NL +
       '            bodyVal = new JSONObject(text);' + NL +
       '        } catch (Exception e1) {' + NL +
       '            try {' + NL +
       '                bodyVal = new org.json.JSONArray(text);' + NL +
       '            } catch (Exception e2) {' + NL +
       '                bodyVal = text;' + NL +
       '            }' + NL +
       '        }' + NL +
       '        JSONObject resp = new JSONObject();' + NL +
       '        resp.put("statusCode", code);' + NL +
       '        resp.put("body", bodyVal);')


def main():
    m = io.open(ENG, encoding='utf-8').read()
    if 'Object bodyVal = text' in m:
        print('v57 already applied')
        return
    if OLD not in m:
        raise SystemExit('MISSING httpSync body anchor')
    m = m.replace(OLD, NEW)
    io.open(ENG, 'w', encoding='utf-8', newline='\n').write(m)
    print('patched v57 json body parse')


if __name__ == '__main__':
    main()
