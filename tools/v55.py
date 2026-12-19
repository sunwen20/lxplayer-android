# -*- coding: utf-8 -*-
# v55:
#  A. WY wyFree fallback: validate the redirect Location really points to a
#     126.net audio host and is not the /404 page; otherwise return null and let
#     the JS engine (nianxin) resolve the real direct link. Fixes online -38
#     where a 404 HTML page was handed to MediaPlayer.
#  B. startUrl: guard against null/non-http links before setDataSource.
#  C. IslandService: stronger letter wave (6dp) + keep a floor saturation so a
#     light/white base color still flows in color. Payload in v55.island.b64.
import io
import gzip
import base64
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = ROOT / 'app/src/main/java/com/local/lxplayer/MainActivity.java'
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
B64 = ROOT / 'tools/v55.island.b64'
NL = chr(10)

NO_LINK = "\u6682\u65f6\u6ca1\u6709\u53ef\u7528\u64ad\u653e\u94fe\u63a5"


def patch_main():
    m = io.open(MAIN, encoding='utf-8').read()

    # A. wyFree redirect validation
    if 'music.126.net' not in m:
        old_wy = ('            if (code >= 300 && code < 400 && loc != null && loc.length() > 10) return loc;')
        new_wy = ('            if (code >= 300 && code < 400 && loc != null && loc.length() > 10) {' + NL +
                  '                String low = loc.toLowerCase();' + NL +
                  '                boolean audio = (low.contains("music.126.net") || low.contains("m7.music") || low.contains("m8.music"))' + NL +
                  '                        && !low.contains("/404") && !low.endsWith("404");' + NL +
                  '                if (audio) return loc;' + NL +
                  '            }')
        if old_wy not in m:
            raise SystemExit('MISSING wyFree anchor')
        m = m.replace(old_wy, new_wy)

    # B. startUrl null/non-http guard
    if 'url == null || url.length() < 8' not in m:
        old_st = ('    private void startUrl(String url, final Track t) {' + NL +
                  '        stopPlayer();' + NL +
                  '        try {')
        new_st = ('    private void startUrl(String url, final Track t) {' + NL +
                  '        stopPlayer();' + NL +
                  '        if (url == null || url.length() < 8 || !(url.startsWith("http://") || url.startsWith("https://"))) {' + NL +
                  '            toast("' + NO_LINK + '");' + NL +
                  '            return;' + NL +
                  '        }' + NL +
                  '        try {')
        if old_st not in m:
            raise SystemExit('MISSING startUrl anchor')
        m = m.replace(old_st, new_st)

    io.open(MAIN, 'w', encoding='utf-8', newline='\n').write(m)


def patch_island():
    s = io.open(ISL, encoding='utf-8').read()
    if 'ampPx = 6 * density' in s:
        print('v55 island already applied')
        return
    raw = gzip.decompress(base64.b64decode(
        io.open(B64, encoding='ascii').read())).decode('utf-8')
    io.open(ISL, 'w', encoding='utf-8', newline='\n').write(raw)
    print('patched v55 island wave/color')


def main():
    patch_main()
    patch_island()
    print('patched v55')


if __name__ == '__main__':
    main()
