# -*- coding: utf-8 -*-
# v54: overlay lyric text itself waves letter-by-letter and flows in color;
#  the pill frame stays still. Whole-file replacement of IslandService.java,
#  payload carried in v54.java.b64 (gzip+base64) to avoid escaping issues.
import io
import gzip
import base64
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ISL = ROOT / 'app/src/main/java/com/local/lxplayer/IslandService.java'
B64 = ROOT / 'tools/v54.java.b64'


def main():
    s = io.open(ISL, encoding='utf-8').read()
    if 'WaveLrcView' in s:
        print('v54 already applied')
        return
    raw = gzip.decompress(base64.b64decode(
        io.open(B64, encoding='ascii').read())).decode('utf-8')
    io.open(ISL, 'w', encoding='utf-8', newline='\n').write(raw)
    print('patched v54 wave lyric')


if __name__ == '__main__':
    main()
